"""
Transfert des données de l'organisation d'avant le lot 1 vers les six
applications de la conception.

Le lot 1 change le modèle utilisateur du projet (accounts.User →
comptes.Utilisateur) et déplace dix-sept modèles d'une application à l'autre :
Django ne sait pas exprimer cela par une migration automatique sans détruire
les tables. Cette commande joue donc le rôle de la migration de données : elle
lit l'export JSON pris avant la restructuration et recrée chaque ligne sous son
nouveau modèle, en préservant les clés primaires, les mots de passe hachés et
les dates d'origine.

    python manage.py transferer_donnees sauvegardes/donnees_avant_lot1.json

Les données des applications mises de côté (`agents`) ou supprimées
(`workflows`) ne sont pas réinjectées : elles restent disponibles dans l'export
JSON et dans la base `asecna_dev`, laissée intacte.

⚠️ COMMANDE HISTORIQUE — elle visait l'état du schéma **à la fin du lot 1**,
seul état où l'export JSON d'avant restructuration est chargeable : elle y
désigne les modèles sous leurs noms de l'époque (`Training`, `ProbationPeriod`,
`Exam`, `ExamSession`, `Course`, `Report`, `ARCEPBook`…). Les lots 2 à 7 les ont
renommés par des migrations de données, qui ont repris les lignes déjà
transférées ; relancer cette commande sur le schéma actuel échouerait donc à
l'import des modèles. Elle est conservée parce qu'elle documente la reprise des
données — et parce qu'elle redeviendrait utile s'il fallait rejouer le lot 1
depuis l'export.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

# Correspondance des libellés de rôle : valeurs de l'ancienne énumération
# FunctionalRole vers les 7 rôles concrets de la section 3 du dossier.
# « APPROVER » était stocké comme rôle concret ; la conception en fait un rôle
# abstrait dont héritent le chef d'unité et le responsable : on le convertit
# donc en « responsable ».
CORRESPONDANCE_ROLES = {
    'ADMIN': 'administrateur',
    'AGENT': 'agent',
    'MENTOR': 'mentor',
    'EVALUATOR': 'evaluateur',
    'INSTRUCTOR': 'instructeur',
    'UNIT_CHIEF': 'chefUnite',
    'APPROVER': 'responsable',
}

CORRESPONDANCE_RESULTAT_CONNEXION = {'SUCCESS': 'succes', 'FAILURE': 'echec'}

#: Modèles volontairement non réinjectés (voir docstring).
MODELES_IGNORES = {
    'agents.agentskill',
    'agents.agentcertification',
    'agents.performanceindicator',
    'workflows.approvalworkflow',
}


class Command(BaseCommand):
    help = "Réinjecte l'export JSON d'avant le lot 1 dans les six applications cibles."

    def add_arguments(self, parseur):
        parseur.add_argument(
            'fichier',
            nargs='?',
            default='sauvegardes/donnees_avant_lot1.json',
            help="Chemin de l'export JSON produit par dumpdata avant le lot 1.",
        )

    def handle(self, *args, **options):
        chemin = Path(options['fichier'])
        if not chemin.exists():
            raise CommandError(f"Fichier introuvable : {chemin}")

        objets = json.loads(chemin.read_text(encoding='utf-8'))
        self.par_modele: dict[str, list] = {}
        for objet in objets:
            self.par_modele.setdefault(objet['model'], []).append(objet)

        self.avertissements: list[str] = []

        with transaction.atomic():
            self._transferer_unites()
            self._transferer_roles()
            self._transferer_utilisateurs()
            self._transferer_attributions()
            self._transferer_profils()
            self._transferer_parcours()
            self._transferer_cours()
            self._transferer_evaluations()
            self._transferer_documents()
            self._transferer_carnet()
            self._transferer_journaux()
            self._reajuster_sequences()

        self.stdout.write('')
        if self.avertissements:
            self.stdout.write(self.style.WARNING('Points à vérifier :'))
            for message in self.avertissements:
                self.stdout.write(self.style.WARNING(f'  - {message}'))
        ignores = sum(len(self.par_modele.get(m, [])) for m in MODELES_IGNORES)
        if ignores:
            self.stdout.write(self.style.WARNING(
                f"  - {ignores} ligne(s) des applications mises de côté ou supprimées "
                f"(agents, workflows) n'ont pas été réinjectées ; elles restent dans "
                f"l'export JSON et dans la base asecna_dev."
            ))
        self.stdout.write(self.style.SUCCESS('Transfert terminé.'))

    # ── Utilitaires ─────────────────────────────────────────────────────────

    def _lignes(self, modele: str) -> list:
        return self.par_modele.get(modele, [])

    def _creer(self, classe, instances, libelle: str):
        """Insertion en masse (contourne save() et full_clean())."""
        if not instances:
            self.stdout.write(f'  {libelle} : 0')
            return
        classe.objects.bulk_create(instances)
        self.stdout.write(self.style.SUCCESS(f'  {libelle} : {len(instances)}'))

    def _identifiant(self, prenom: str, nom: str) -> str:
        """Construit « prenom.nom », en numérotant les homonymes."""
        from apps.comptes.utils import normaliser

        base = f'{normaliser(prenom)}.{normaliser(nom)}'.strip('.')
        candidat, compteur = base, 1
        while candidat in self._identifiants_pris:
            compteur += 1
            candidat = f'{base}{compteur}'
        self._identifiants_pris.add(candidat)
        return candidat

    @staticmethod
    def _forcer_dates(classe, valeurs: dict[int, dict]):
        """
        Réécrit les champs auto_now_add / auto_now, que bulk_create a écrasés.

        `update()` n'appelle pas pre_save() : les dates d'origine sont donc
        conservées telles quelles.
        """
        for pk, champs in valeurs.items():
            champs_utiles = {c: v for c, v in champs.items() if v is not None}
            if champs_utiles:
                classe.objects.filter(pk=pk).update(**champs_utiles)

    # ── comptes ─────────────────────────────────────────────────────────────

    def _transferer_unites(self):
        from apps.comptes.models import Unite

        self.stdout.write('Unités')
        instances = [
            Unite(
                pk=ligne['pk'],
                code=ligne['fields']['code'],
                libelle=ligne['fields']['name'],
                localisation=ligne['fields'].get('location', '') or '',
                pays=ligne['fields'].get('country', '') or '',
                description=ligne['fields'].get('description', '') or '',
                active=ligne['fields'].get('is_active', True),
            )
            for ligne in self._lignes('units.unit')
        ]
        self._creer(Unite, instances, 'Unite')

    def _transferer_roles(self):
        from apps.comptes.models import LibelleRole, Role

        self.stdout.write('Rôles')
        # Les 7 rôles concrets de la section 3 sont toujours créés en entier,
        # même si l'existant n'en utilisait qu'une partie.
        for libelle in LibelleRole.values:
            Role.objects.get_or_create(libelle=libelle)
        self.stdout.write(self.style.SUCCESS(f'  Role : {Role.objects.count()}'))

    def _transferer_utilisateurs(self):
        from apps.comptes.models import Unite, Utilisateur

        self.stdout.write('Utilisateurs')
        # L'unité et la date de recrutement vivaient sur AgentProfile :
        # la conception les porte sur Utilisateur.
        profils = {
            ligne['fields']['user']: ligne['fields']
            for ligne in self._lignes('accounts.agentprofile')
        }
        unite_defaut = Unite.objects.order_by('pk').first()
        self._identifiants_pris = set()

        instances, dates = [], {}
        for ligne in self._lignes('accounts.user'):
            champs = ligne['fields']
            profil = profils.get(ligne['pk'], {})

            unite_id = profil.get('unit')
            if unite_id is None:
                if unite_defaut is None:
                    raise CommandError(
                        "Aucune unité en base : impossible de rattacher les utilisateurs (RG13)."
                    )
                unite_id = unite_defaut.pk
                self.avertissements.append(
                    f"L'agent {champs['matricule']} n'avait pas d'unité : rattaché d'office "
                    f"à « {unite_defaut.code} » pour satisfaire RG13. À corriger."
                )

            instances.append(Utilisateur(
                pk=ligne['pk'],
                matricule=champs['matricule'],
                # Convention retenue (Question 1 de l'audit) : « prenom.nom ».
                identifiant=self._identifiant(champs['first_name'], champs['last_name']),
                nom=champs['last_name'],
                prenom=champs['first_name'],
                email=champs['email'],
                telephone=champs.get('phone', '') or '',
                photo=champs.get('photo') or None,
                dateRecrutement=profil.get('hire_date'),
                actif=champs.get('is_active', True),
                unite_id=unite_id,
                # Le mot de passe est déjà haché : on le recopie tel quel.
                password=champs['password'],
                last_login=champs.get('last_login'),
                is_staff=champs.get('is_staff', False),
                is_superuser=champs.get('is_superuser', False),
            ))
            dates[ligne['pk']] = {'dateCreation': champs.get('date_joined')}

        self._creer(Utilisateur, instances, 'Utilisateur')
        self._forcer_dates(Utilisateur, dates)

    def _transferer_attributions(self):
        from apps.comptes.models import AttributionRole, Role

        self.stdout.write('Attributions de rôle')
        roles = {role.libelle: role.pk for role in Role.objects.all()}
        instances, dates = [], {}
        for ligne in self._lignes('accounts.userrole'):
            champs = ligne['fields']
            ancien = champs['role']
            nouveau = CORRESPONDANCE_ROLES.get(ancien)
            if nouveau is None:
                self.avertissements.append(f"Rôle inconnu ignoré : {ancien}")
                continue
            if ancien == 'APPROVER':
                self.avertissements.append(
                    "Le rôle « APPROVER » a été converti en « responsable » : "
                    "« Approbateur » est abstrait dans la conception (section 3)."
                )
            instances.append(AttributionRole(
                pk=ligne['pk'],
                utilisateur_id=champs['user'],
                role_id=roles[nouveau],
                attribuePar_id=champs.get('assigned_by'),
                dateRevocation=champs.get('revoked_at'),
                active=champs.get('is_active', True),
            ))
            dates[ligne['pk']] = {'dateAttribution': champs.get('assigned_at')}

        # Une même paire (utilisateur, rôle) pouvait exister en double si un rôle
        # avait été révoqué puis réattribué : on ne garde que la plus récente.
        vues, retenues = set(), []
        for instance in sorted(instances, key=lambda i: i.pk, reverse=True):
            cle = (instance.utilisateur_id, instance.role_id)
            if cle in vues:
                self.avertissements.append(
                    f"Attribution en double ignorée (utilisateur {instance.utilisateur_id}, "
                    f"rôle {instance.role_id})."
                )
                continue
            vues.add(cle)
            retenues.append(instance)

        self._creer(AttributionRole, retenues, 'AttributionRole')
        self._forcer_dates(AttributionRole, dates)

    def _transferer_profils(self):
        from apps.parcours.models import ProfilAgent

        self.stdout.write('Profils de parcours (transitoires)')
        instances, dates = [], {}
        for ligne in self._lignes('accounts.agentprofile'):
            champs = ligne['fields']
            instances.append(ProfilAgent(
                pk=ligne['pk'],
                utilisateur_id=champs['user'],
                statut=champs.get('status', 'NEW'),
                dateQualification=champs.get('qualification_date'),
                specialite_id=champs.get('specialty'),
                notes=champs.get('notes', '') or '',
            ))
            dates[ligne['pk']] = {
                'dateCreation': champs.get('created_at'),
                'dateModification': champs.get('updated_at'),
            }
        self._creer(ProfilAgent, instances, 'ProfilAgent')
        self._forcer_dates(ProfilAgent, dates)

    # ── parcours ────────────────────────────────────────────────────────────

    def _transferer_parcours(self):
        from apps.parcours.models import (
            Internship,
            MentoringRecord,
            ProbationPeriod,
            QualificationMaintenance,
            Specialty,
            Training,
        )

        self.stdout.write('Parcours')
        self._copier(Specialty, 'training.specialty', 'Specialty')
        self._copier(Training, 'training.training', 'Training',
                     relations={'specialty': 'specialty'})
        self._copier(Internship, 'training.internship', 'Internship',
                     relations={'agent': 'agent', 'training': 'training'})
        self._copier(ProbationPeriod, 'probation.probationperiod', 'ProbationPeriod',
                     relations={'agent': 'agent', 'evaluated_by': 'evaluated_by'})
        self._copier(MentoringRecord, 'mentoring.mentoringrecord', 'MentoringRecord',
                     relations={'agent': 'agent', 'mentor': 'mentor',
                                'unit_chief': 'unit_chief'})
        self._copier(QualificationMaintenance, 'training.qualificationmaintenance',
                     'QualificationMaintenance',
                     relations={'agent': 'agent', 'training': 'training',
                                'evaluated_by': 'evaluated_by'})

    def _transferer_cours(self):
        from apps.cours.models import Course

        self.stdout.write('Cours')
        self._copier(Course, 'training.course', 'Course',
                     relations={'training': 'training', 'instructor': 'instructor'})

    def _transferer_evaluations(self):
        from apps.evaluations.models import Answer, Exam, ExamSession, Question

        self.stdout.write('Évaluations')
        self._copier(Question, 'evaluations.question', 'Question',
                     relations={'training': 'training', 'created_by': 'created_by'})
        self._copier(Exam, 'evaluations.exam', 'Exam',
                     relations={'training': 'training', 'created_by': 'created_by'},
                     m2m={'questions': 'questions'})
        self._copier(ExamSession, 'evaluations.examsession', 'ExamSession',
                     relations={'exam': 'exam', 'agent': 'agent',
                                'graded_by': 'graded_by', 'approved_by': 'approved_by'})
        self._copier(Answer, 'evaluations.answer', 'Answer',
                     relations={'session': 'session', 'question': 'question',
                                'corrected_by': 'corrected_by'})

    def _transferer_documents(self):
        from apps.documents.models import Report

        self.stdout.write('Documents')
        self._copier(Report, 'reports.report', 'Report',
                     relations={'agent': 'agent', 'created_by': 'created_by',
                                'approver': 'approver', 'unit_chief': 'unit_chief'})

    def _transferer_carnet(self):
        from apps.carnet.models import ARCEPBook, ARCEPEntry, ARCEPSignature

        self.stdout.write('Carnet ARCEP')
        self._copier(ARCEPBook, 'arcep.arcepbook', 'ARCEPBook', relations={'agent': 'agent'})
        self._copier(ARCEPEntry, 'arcep.arcepentry', 'ARCEPEntry', relations={'book': 'book'})
        self._copier(ARCEPSignature, 'arcep.arcepsignature', 'ARCEPSignature',
                     relations={'book': 'book', 'unit_chief': 'unit_chief'})

    def _transferer_journaux(self):
        from apps.comptes.models import JournalAction, JournalConnexion

        self.stdout.write('Journaux')
        connexions, dates = [], {}
        for ligne in self._lignes('audit.loginhistory'):
            champs = ligne['fields']
            connexions.append(JournalConnexion(
                pk=ligne['pk'],
                utilisateur_id=champs.get('user'),
                identifiantSaisi=champs.get('matricule_attempted', '') or '',
                resultat=CORRESPONDANCE_RESULTAT_CONNEXION.get(champs.get('result'), 'succes'),
                adresseIP=champs.get('ip_address'),
                navigateur=champs.get('user_agent', '') or '',
            ))
            dates[ligne['pk']] = {'dateHeure': champs.get('timestamp')}
        self._creer(JournalConnexion, connexions, 'JournalConnexion')
        self._forcer_dates(JournalConnexion, dates)

        actions, dates = [], {}
        for ligne in self._lignes('audit.auditlog'):
            champs = ligne['fields']
            actions.append(JournalAction(
                pk=ligne['pk'],
                utilisateur_id=champs.get('user'),
                methode=champs.get('action', '') or '',
                chemin=champs.get('endpoint', '') or '',
                codeReponse=champs.get('status_code') or 0,
                adresseIP=champs.get('ip_address'),
                navigateur=champs.get('user_agent', '') or '',
                donnees=champs.get('request_data'),
            ))
            dates[ligne['pk']] = {'dateHeure': champs.get('timestamp')}
        self._creer(JournalAction, actions, 'JournalAction')
        self._forcer_dates(JournalAction, dates)

    # ── Copie générique (modèles déplacés sans changement de champs) ────────

    #: Champs posés automatiquement par Django, à réécrire après insertion.
    CHAMPS_AUTOMATIQUES = (
        'created_at', 'updated_at', 'answered_at', 'started_at', 'signed_at', 'opened_at',
    )

    def _copier(self, classe, modele_source: str, libelle: str,
                relations: dict | None = None, m2m: dict | None = None):
        """
        Copie un modèle déplacé d'une application à l'autre sans renommage.

        :param relations: {champ_cible: champ_source} pour les clés étrangères
        :param m2m: {champ_cible: champ_source} pour les relations multiples
        """
        relations = relations or {}
        m2m = m2m or {}
        champs_modele = {
            champ.name for champ in classe._meta.get_fields()
            if getattr(champ, 'concrete', False)
        }

        instances, dates, liens = [], {}, {}
        for ligne in self._lignes(modele_source):
            source = ligne['fields']
            valeurs, auto = {}, {}
            for nom, valeur in source.items():
                if nom in m2m:
                    continue
                if nom in relations:
                    valeurs[f'{relations[nom]}_id'] = valeur
                elif nom in self.CHAMPS_AUTOMATIQUES:
                    auto[nom] = valeur
                elif nom in champs_modele:
                    valeurs[nom] = valeur
            instances.append(classe(pk=ligne['pk'], **valeurs))
            if auto:
                dates[ligne['pk']] = auto
            for cible, origine in m2m.items():
                liens.setdefault(ligne['pk'], {})[cible] = source.get(origine, [])

        self._creer(classe, instances, libelle)
        self._forcer_dates(classe, dates)

        for pk, relations_multiples in liens.items():
            objet = classe.objects.get(pk=pk)
            for champ, identifiants in relations_multiples.items():
                getattr(objet, champ).set(identifiants)

    # ── Séquences PostgreSQL ────────────────────────────────────────────────

    def _reajuster_sequences(self):
        """
        Réaligne les séquences d'auto-incrément.

        Les clés primaires ont été imposées à l'insertion : sans ce réajustement,
        la prochaine création provoquerait une violation d'unicité.
        """
        from django.core.management.color import no_style
        from django.db import connection

        from apps.carnet import models as carnet
        from apps.comptes import models as comptes
        from apps.cours import models as cours
        from apps.documents import models as documents
        from apps.evaluations import models as evaluations
        from apps.parcours import models as parcours

        classes = []
        for module in (comptes, parcours, evaluations, cours, documents, carnet):
            for attribut in vars(module).values():
                if (isinstance(attribut, type)
                        and hasattr(attribut, '_meta')
                        and not attribut._meta.abstract
                        and attribut._meta.app_label in {
                            'comptes', 'parcours', 'evaluations',
                            'cours', 'documents', 'carnet'}):
                    classes.append(attribut)

        instructions = connection.ops.sequence_reset_sql(no_style(), list(set(classes)))
        if instructions:
            with connection.cursor() as curseur:
                for instruction in instructions:
                    curseur.execute(instruction)
            self.stdout.write(self.style.SUCCESS(
                f'  Séquences réalignées : {len(instructions)}'
            ))
