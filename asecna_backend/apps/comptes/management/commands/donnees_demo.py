"""
Jeu de données de démonstration.

Conformément au lot 1 : une unité, un utilisateur par rôle, et un utilisateur
cumulant deux rôles (RG22). Toutes les données sont fictives — les captures
d'écran du chapitre 3 ne doivent jamais montrer de vrais dossiers d'agents.

    python manage.py donnees_demo
    python manage.py donnees_demo --reinitialiser   # recrée les comptes de démonstration

Les comptes créés utilisent tous le même mot de passe, affiché en fin
d'exécution.

Ce que le jeu couvre, écran par écran :

  comptes      un compte par rôle, un cumul (RG22), une unité
  parcours     essai à J-14 (RG3), essai renouvelé puis concluant (RG2, RG5),
               mentorat en cours (RG8, RG19), mentorat terminé et évalué,
               qualification dont le maintien approche (RG20), stage en
               attente de résultat (UC11), pièces du dossier (UC26)
  évaluations  banque sur les trois parties (RG4), évaluation ouverte (RG23),
               copie **validée** donc téléchargeable (UC18), copie corrigée
               en attente de validation (UC16), avis de correction (UC17)
  cours        supports **avec fichier**, donc téléchargeables (UC20), dont
               un brouillon qu'un agent ne doit pas pouvoir télécharger
  documents    rapport de période d'essai et rapport de mentorat **validés**,
               donc téléchargeables (RG17, UC25), un bordereau en attente de
               décision (UC22) et un bordereau rejeté avec motif
  carnet       carnet validé donc téléchargeable (UC24), carnet dont le visa
               a été relancé par un ajout postérieur (RG10)

Chaque étape est **idempotente** : la commande peut être relancée pour
compléter un jeu partiel, sans rien recréer de ce qui existe déjà.
"""

from __future__ import annotations

import datetime

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.comptes.utils import construire_identifiant

# Mot de passe commun au jeu de demonstration, choisi par l'unite.
# Il est volontairement simple : l'application tourne en reseau local et ces
# comptes ne portent que des donnees fictives.
# Note : `create_user()` n'applique pas AUTH_PASSWORD_VALIDATORS ; un
# administrateur qui saisirait ce mot de passe depuis l'ecran UC2 le verrait
# refuse (validateur « mot de passe trop courant »).
MOT_DE_PASSE_DEMO = 'password'

#: Préfixe des matricules de démonstration, pour pouvoir les distinguer.
PREFIXE_DEMO = 'QIP-DEMO-'

#: Un utilisateur par rôle, plus un cumul (RG22).
#: L'identifiant de connexion n'est pas donné : il est construit
#: automatiquement sous la forme « prenom.nom » (par exemple alassane.zongo).
COMPTES_DEMO = [
    # (suffixe, nom, prenom, [rôles])
    ('0001', 'ZONGO', 'Alassane', ['administrateur']),
    ('0002', 'KABORÉ', 'Fatoumata', ['agent']),
    ('0003', 'SAWADOGO', 'Issa', ['mentor']),
    ('0004', 'OUÉDRAOGO', 'Mariam', ['evaluateur']),
    ('0005', 'TRAORÉ', 'Boukary', ['instructeur']),
    ('0006', 'COMPAORÉ', 'Salimata', ['chefUnite']),
    ('0007', 'NIKIEMA', 'Rasmané', ['responsable']),
    # RG22 — cumul de rôles : cet agent est aussi mentor.
    ('0008', 'SANKARA', 'Aminata', ['agent', 'mentor']),
    # Agent dont le mentorat est **terminé et évalué** : c'est lui qui rend
    # le rapport de fin de mentorat démontrable (UC21, UC22, UC25).
    ('0009', 'DIALLO', 'Hamadou', ['agent']),

    # ── Un agent par étape du parcours (RG14) ──────────────────────────
    #
    # `services.etape_parcours()` déduit huit étapes des données. Quatre
    # n'étaient portées par aucun agent : on ne pouvait donc ni les voir à
    # l'écran, ni essayer ce qu'elles autorisent. Chacune a désormais son
    # agent, et un seul — pour qu'une capture d'écran se lise sans ambiguïté.
    #
    # Les étapes déjà couvertes gardent leur titulaire : Hamadou DIALLO est
    # « En mentorat », Fatoumata KABORÉ « En formation », Aminata SANKARA
    # « Qualifiée ». Voir `_creer_parcours_par_etape()`.
    ('0010', 'SOMÉ', 'Adama', ['agent']),          # Recruté
    ('0011', 'ZERBO', 'Bintou', ['agent']),         # En période d'essai
    ('0012', 'OUATTARA', 'Karim', ['agent']),       # Essai non concluant
    ('0013', 'BAMBARA', 'Nafissatou', ['agent']),   # Contrat rompu
    ('0014', 'KONATÉ', 'Souleymane', ['agent']),    # Maintien échu
]


class Command(BaseCommand):
    help = "Crée un jeu de données de démonstration (une unité, un compte par rôle)."

    def add_arguments(self, parseur):
        parseur.add_argument(
            '--reinitialiser',
            action='store_true',
            help="Supprime les comptes de démonstration existants avant de les recréer.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        from apps.comptes.models import LibelleRole, Role, Unite, Utilisateur

        # Les 7 rôles concrets de la section 3 doivent exister.
        for libelle in LibelleRole.values:
            Role.objects.get_or_create(libelle=libelle)

        if options['reinitialiser']:
            supprimes = self._supprimer_jeu_demo()
            self.stdout.write(self.style.WARNING(
                f"{supprimes} enregistrement(s) de démonstration supprimé(s)."
            ))

        # ── L'unité de démonstration ────────────────────────────────────────
        # ENF9 : aucune unité n'est écrite en dur dans le code applicatif ;
        # celle-ci n'existe que pour la démonstration.
        unite, creee = Unite.objects.get_or_create(
            code='QIP',
            defaults={
                'libelle': "Unité QIP — service MIRE-I",
                'localisation': 'Ouagadougou',
                'pays': 'Burkina Faso',
                'description': "Unité de qualification et d'instruction du personnel.",
            },
        )
        self.stdout.write(
            self.style.SUCCESS(f"Unité {'créée' if creee else 'déjà présente'} : {unite}")
        )

        # ── Les comptes ─────────────────────────────────────────────────────
        aujourdhui = datetime.date.today()
        crees = 0
        for index, (suffixe, nom, prenom, roles) in enumerate(COMPTES_DEMO):
            matricule = f'{PREFIXE_DEMO}{suffixe}'
            if Utilisateur.objects.filter(matricule=matricule).exists():
                continue

            identifiant = construire_identifiant(prenom, nom)
            utilisateur = Utilisateur.objects.create_user(
                identifiant=identifiant,
                email=f'{identifiant}@demo.qip.local',
                password=MOT_DE_PASSE_DEMO,
                matricule=matricule,
                nom=nom,
                prenom=prenom,
                unite=unite,
                # Des dates de recrutement échelonnées, pour que les écrans de
                # suivi aient des données variées.
                dateRecrutement=aujourdhui - datetime.timedelta(days=120 + index * 95),
            )
            utilisateur.attribuerRoles(roles)
            # L'administrateur de démonstration accède aussi à l'admin Django.
            if 'administrateur' in roles:
                utilisateur.is_staff = True
                utilisateur.is_superuser = True
                utilisateur.save(update_fields=['is_staff', 'is_superuser'])
            crees += 1
            self.stdout.write(
                f"  {matricule}  {identifiant:<22} {prenom} {nom:<12} → {', '.join(roles)}"
            )

        # Les étapes qui suivent sont toutes idempotentes : elles ne
        # dépendent pas de la création des comptes, de sorte qu'une seconde
        # exécution complète un jeu partiel au lieu de ne rien faire.
        evaluateur = self._compte('0004')
        self._creer_parcours(unite)
        self._creer_parcours_par_etape()
        self._creer_pieces_dossier()
        if evaluateur is not None:
            self._creer_banque_questions(evaluateur)
            self._creer_copies(evaluateur)
            self._ouvrir_evaluation_maintien(evaluateur)
            self._ouvrir_evaluation_composable(evaluateur)
        self._creer_carnets()
        self._creer_cours()
        self._creer_documents()
        self._reparer_documents_valides()
        self._creer_unite_rsi()

        self.stdout.write('')
        if crees:
            self.stdout.write(self.style.SUCCESS(f"{crees} compte(s) de démonstration créé(s)."))
        else:
            self.stdout.write(
                "Aucun compte à créer : les comptes de démonstration étaient "
                "déjà en place (utilisez --reinitialiser pour les recréer)."
            )
        self.stdout.write(self.style.SUCCESS(
            f"Mot de passe commun : {MOT_DE_PASSE_DEMO}"
        ))

    # =========================================================================
    # Une seconde unité, autonome (31 décembre 2026)
    # =========================================================================

    #: Préfixe des matricules de la seconde unité de démonstration.
    PREFIXE_RSI = 'RSI-DEMO-'

    #: Le même casting que dans l'unité QIP, mais ailleurs. C'est ce qui rend
    #: le cantonnement visible : le chef de QIP ne voit rien de ceci, et
    #: réciproquement. Noms fictifs, comme tout le jeu de démonstration.
    COMPTES_RSI = [
        # (suffixe, nom, prénom, [rôles])
        ('0001', 'SAWADOGO', 'Abdoulaye', ['chefUnite']),
        ('0002', 'OUÉDRAOGO', 'Clarisse', ['evaluateur']),
        ('0003', 'KABORÉ', 'Seydou', ['instructeur']),
        ('0004', 'TAPSOBA', 'Céline', ['mentor']),
        ('0005', 'ILBOUDO', 'Moussa', ['responsable']),
        ('0006', 'YAMEOGO', 'Léonie', ['agent']),       # essai à évaluer (RG3)
        ('0007', 'NANA', 'Boubacar', ['agent']),        # en mentorat
        ('0008', 'ZOUNGRANA', 'Habibata', ['agent']),   # qualifiée, maintien proche
        ('0009', 'SORÉ', 'Idrissa', ['agent']),         # recruté, aucun parcours
        # RG22 — cumul de rôles, comme Aminata SANKARA côté QIP.
        ('0010', 'KIÉMDÉ', 'Fatimata', ['agent', 'mentor']),
        # Ajoutés le 31 décembre 2026, pour que trois démonstrations ne
        # dépendent plus de l'unité QIP : voir `_creer_unite_rsi()`.
        ('0011', 'SANOU', 'Issouf', ['agent']),      # maintien déjà échu
        ('0012', 'DERMÉ', 'Rasmata', ['agent']),     # essai non concluant
        ('0013', 'BANCÉ', 'Alizeta', ['agent']),     # contrat rompu (RG7)
    ]

    def _creer_unite_rsi(self):
        """
        Une **seconde unité** pourvue, pour deux raisons.

        D'abord le cantonnement : « Périodes d'essai », « Mentorats »,
        « Formations », « Pièces du dossier » et « Corrections » ne montrent
        plus que les agents de l'unité de celui qui regarde. Sans une seconde
        unité pourvue, la règle ne se voit pas — elle se devine.

        Ensuite la démonstration elle-même. L'unité RSI/MTO existait déjà,
        reprise de l'ancienne base, mais ses six comptes sont **désactivés** et
        leurs mots de passe inconnus : on ne pouvait pas s'y connecter. Les
        comptes créés ici sont fictifs, portent le préfixe `RSI-DEMO-` et le
        mot de passe commun du jeu ; ceux de l'ancienne base ne sont pas
        touchés.
        """
        import datetime
        from decimal import Decimal

        from django.utils import timezone

        from apps.carnet.models import CarnetARCEP
        from apps.comptes.models import Unite, Utilisateur
        from apps.evaluations.models import Copie, Evaluation, TypeEvaluation
        from apps.parcours.models import (
            Formation, Mentorat, PeriodeEssai, PieceDossier, Qualification,
            TypeFormation,
        )
        from core.validators import ajouter_annees, ajouter_mois

        unite, _ = Unite.objects.get_or_create(
            code='MIRE-RSI-MTO',
            defaults={
                'libelle': "RSI/MTO (Réseaux et Systèmes d'Information "
                           "/ Météorologie)",
                'localisation': 'Ouagadougou',
                'pays': 'Burkina Faso',
                'description': "Réseaux, systèmes d'information et "
                               "météorologie aéronautique.",
            },
        )

        aujourdhui = datetime.date.today()
        crees = 0
        for index, (suffixe, nom, prenom, roles) in enumerate(self.COMPTES_RSI):
            matricule = f'{self.PREFIXE_RSI}{suffixe}'
            if Utilisateur.objects.filter(matricule=matricule).exists():
                continue
            identifiant = construire_identifiant(prenom, nom)
            utilisateur = Utilisateur.objects.create_user(
                identifiant=identifiant,
                email=f'{identifiant}@demo.qip.local',
                password=MOT_DE_PASSE_DEMO,
                matricule=matricule,
                nom=nom,
                prenom=prenom,
                unite=unite,
                dateRecrutement=aujourdhui - datetime.timedelta(
                    days=150 + index * 80,
                ),
            )
            utilisateur.attribuerRoles(roles)
            crees += 1

        def compte(suffixe):
            return Utilisateur.objects.filter(
                matricule=f'{self.PREFIXE_RSI}{suffixe}',
            ).first()

        chef = compte('0001')
        evaluateur = compte('0002')
        mentor = compte('0004')
        enEssai = compte('0006')
        enMentorat = compte('0007')
        qualifiee = compte('0008')
        cumul = compte('0010')
        responsable = compte('0005')
        instructeur = compte('0003')
        maintienEchu = compte('0011')
        aRenouveler = compte('0012')
        contratRompu = compte('0013')
        if not all([chef, evaluateur, mentor, enEssai, enMentorat,
                    qualifiee, cumul]):
            return

        self.stdout.write('')
        self.stdout.write(f'Seconde unité de démonstration — {unite.code} :')
        lignes = []
        if crees:
            lignes.append(
                f'  {crees} compte(s) fictif(s) créé(s), mot de passe '
                f'« {MOT_DE_PASSE_DEMO} »'
            )

        # ── RG3 — une évaluation d'essai réellement due, à J-5 ──────────────
        # Aucune période de l'unité QIP ne tombe dans la fenêtre d'alerte :
        # la tuile « Évaluations d'essai à lancer » y affiche zéro. Celle-ci
        # la remplit, et rend l'alerte de RG3 visible à l'écran.
        if not PeriodeEssai.objects.filter(agent=enEssai).exists():
            PeriodeEssai.objects.create(
                agent=enEssai,
                dateDebut=ajouter_mois(
                    aujourdhui + datetime.timedelta(days=5), -3,
                ),
            )
            lignes.append(
                "  période d'essai dont l'évaluation est due dans 5 jours (RG3)"
            )

        # ── RG8, RG19 — essai concluant, puis mentorat en cours ─────────────
        if not PeriodeEssai.objects.filter(agent=enMentorat).exists():
            periode = PeriodeEssai.objects.create(
                agent=enMentorat, dateDebut=ajouter_mois(aujourdhui, -7),
            )
            periode.enregistrerResultat(note=80, evaluateur=evaluateur)
            Mentorat.objects.create(
                mentore=enMentorat, mentor=mentor, chefUnite=chef,
                dateDebut=ajouter_mois(aujourdhui, -2),
                objectifs="Prise en main des chaînes de transmission RSI/MTO.",
            )
            lignes.append('  essai concluant puis mentorat en cours (RG8, RG19)')

        # ── UC9 — un mentorat clos qui attend encore sa note ────────────────
        #
        # RG8 impose un essai concluant avant toute affectation de mentor :
        # il est posé ici, sans quoi `Mentorat.save()` refuse la ligne.
        if not Mentorat.objects.filter(mentore=cumul).exists():
            if not PeriodeEssai.objects.filter(agent=cumul).exists():
                periode = PeriodeEssai.objects.create(
                    agent=cumul, dateDebut=ajouter_mois(aujourdhui, -13),
                )
                periode.enregistrerResultat(
                    note=76, evaluateur=evaluateur,
                    avisChefUnite="Agent rigoureux, confirmé dans ses fonctions.",
                )
            Mentorat.objects.create(
                mentore=cumul, mentor=mentor, chefUnite=chef,
                dateDebut=ajouter_mois(aujourdhui, -9),
                dateFin=ajouter_mois(aujourdhui, -1),
                objectifs="Autonomie sur la station météorologique automatique.",
            )
            lignes.append('  mentorat terminé, note à enregistrer (UC9)')

        # ── RG20 — une qualification dont le maintien approche ──────────────
        if not Formation.objects.filter(agent=qualifiee).exists():
            obtention = ajouter_annees(ajouter_mois(aujourdhui, 1), -2)
            qualifiante = Formation.objects.create(
                agent=qualifiee, type=TypeFormation.STAGE_QUALIFIANT,
                intitule='Qualification initiale MTO (EAMAC)',
                dateDebut=ajouter_mois(obtention, -3),
                dateFin=obtention,
                resultat=True,
            )
            Qualification.objects.create(
                formation=qualifiante, dateObtention=obtention,
            )
            lignes.append(
                "  qualification dont le maintien échoit dans 1 mois (RG20)"
            )

        # ── UC11 — un stage qualifiant en attente de résultat ───────────────
        if not Formation.objects.filter(
            agent=cumul, type=TypeFormation.STAGE_QUALIFIANT,
        ).exists():
            Formation.objects.create(
                agent=cumul, type=TypeFormation.STAGE_QUALIFIANT,
                intitule='Qualification initiale RSI (EAMAC)',
                dateDebut=ajouter_mois(aujourdhui, -4),
                dateFin=aujourdhui - datetime.timedelta(days=3),
            )
            lignes.append('  stage qualifiant en attente de résultat (UC11)')

        # ── RG20 — une qualification dont le maintien est DÉJÀ échu ─────────
        #
        # Les échéances proches (RG20, alerte à trois mois) étaient couvertes ;
        # l'échéance **dépassée** ne l'était qu'à l'unité QIP, par Souleymane
        # KONATÉ. L'étape « maintien échu » de RG14 était donc hors d'atteinte
        # depuis RSI/MTO.
        if maintienEchu is not None and not Formation.objects.filter(
            agent=maintienEchu,
        ).exists():
            obtention = ajouter_annees(ajouter_mois(aujourdhui, -6), -2)
            stage = Formation.objects.create(
                agent=maintienEchu, type=TypeFormation.STAGE_QUALIFIANT,
                intitule='Qualification initiale MTO (EAMAC)',
                dateDebut=ajouter_mois(obtention, -3),
                dateFin=obtention,
                resultat=True,
            )
            Qualification.objects.create(
                formation=stage, dateObtention=obtention,
            )
            lignes.append(
                '  qualification dont le maintien est échu depuis 6 mois '
                '(RG20, étape « maintien échu »)'
            )

        # ── RG2 — un essai non concluant, renouvelable une fois (UC7) ───────
        #
        # Le renouvellement n'était démontrable nulle part : l'unité QIP n'a
        # que Karim OUATTARA, dont le renouvellement est déjà consommé — il
        # montre le **refus** d'un second, pas le geste lui-même.
        if aRenouveler is not None and not PeriodeEssai.objects.filter(
            agent=aRenouveler,
        ).exists():
            periode = PeriodeEssai.objects.create(
                agent=aRenouveler, dateDebut=ajouter_mois(aujourdhui, -3),
            )
            periode.enregistrerResultat(
                note=55, evaluateur=evaluateur,
                avisChefUnite="Acquis techniques encore incomplets : "
                              "l'essai mérite d'être renouvelé.",
            )
            lignes.append(
                '  essai non concluant 55/100, renouvelable une fois (RG2, UC7)'
            )

        # ── RG7 — un contrat rompu pendant la période d'essai ───────────────
        #
        # Rompre l'essai de Rasmata DERMÉ aurait consommé le renouvellement
        # ci-dessus : les deux gestes portent sur la même période. Alizeta
        # BANCÉ porte donc la rupture, et l'unité couvre les huit étapes de
        # RG14. Une rupture n'est jamais renouvelable : l'écran doit refuser.
        if contratRompu is not None and not PeriodeEssai.objects.filter(
            agent=contratRompu,
        ).exists():
            periode = PeriodeEssai.objects.create(
                agent=contratRompu, dateDebut=ajouter_mois(aujourdhui, -4),
            )
            periode.rompre()
            lignes.append(
                '  contrat rompu pendant la période d\'essai : ni évaluable, '
                'ni renouvelable (RG7)'
            )

        # ── UC26 — des pièces réellement ouvrables ──────────────────────────
        pieces = [
            (enEssai, 'acteNaissance', "Acte de naissance",
             ["Extrait du registre des actes de naissance.",
              "Pièce de démonstration : aucune donnée réelle n'y figure."]),
            (enMentorat, 'diplome', "Diplôme",
             ["Diplôme d'ingénieur des travaux de la météorologie.",
              "Établissement fictif, pour la démonstration."]),
        ]
        deposees = 0
        for agent, typePiece, titre, paragraphes in pieces:
            if PieceDossier.objects.filter(
                agent=agent, typePiece=typePiece,
            ).exists():
                continue
            piece = PieceDossier(agent=agent, typePiece=typePiece)
            piece.fichier.save(
                f'{typePiece}-{agent.identifiant}.pdf',
                self._fichier_pdf(titre, paragraphes),
                save=True,
            )
            deposees += 1
        if deposees:
            lignes.append(
                f'  {deposees} pièce(s) du dossier, avec un PDF ouvrable (UC26)'
            )

        # ── UC22 — un bordereau d'envoi en attente de décision ──────────────
        #
        # Celui de l'unité QIP a été **validé** au cours d'une démonstration :
        # la garde de `_creer_documents()` porte sur l'existence du document,
        # pas sur son statut, et rien ne le rearme — remettre « en attente » un
        # document validé reviendrait à effacer une décision enregistrée
        # (ENF3). La seconde unité porte donc le sien, sur le stage qualifiant
        # d'Habibata ZOUNGRANA, produit par son instructeur.
        from apps.documents.models import Document, TypeDocument

        stage = Formation.objects.filter(
            agent=qualifiee, type=TypeFormation.STAGE_QUALIFIANT,
        ).order_by('-dateDebut').first()
        if (
            stage is not None and instructeur is not None
            and not Document.objects.filter(
                type=TypeDocument.BORDEREAU_ENVOI, formation=stage,
            ).exists()
        ):
            self._produire(
                TypeDocument.BORDEREAU_ENVOI, instructeur, formation=stage,
            )
            lignes.append(
                "  bordereau d'envoi en attente : à valider ou à rejeter "
                "(UC22) — son téléchargement est refusé (RG17)"
            )

        # ── UC25, RG17 — un document déjà validé, donc téléchargeable ───────
        #
        # Le seul document de l'unité était celui ci-dessus, « en attente » :
        # le téléchargement ne s'y démontrait qu'après l'avoir validé, ce qui
        # consommait du même coup la démonstration de UC22. Celui-ci est
        # validé dès le semis, sur le stage de l'agent au maintien échu.
        stageEchu = Formation.objects.filter(
            agent=maintienEchu, type=TypeFormation.STAGE_QUALIFIANT,
        ).first() if maintienEchu is not None else None
        if (
            stageEchu is not None and instructeur is not None
            and responsable is not None
            and not Document.objects.filter(
                type=TypeDocument.BORDEREAU_ENVOI, formation=stageEchu,
            ).exists()
        ):
            document = self._produire(
                TypeDocument.BORDEREAU_ENVOI, instructeur, formation=stageEchu,
            )
            document.valider(approbateur=responsable)
            lignes.append(
                "  bordereau d'envoi validé : téléchargeable (UC25, RG17)"
            )

        # ── UC23, UC24 — un carnet visé et un carnet à viser ────────────────
        activites = [
            (11, 'Relève des paramètres de la station MTO', 3.0,
             'Relevés horaires consignés, aucun écart constaté.'),
            (6, 'Maintenance du serveur de messagerie AFTN', 4.0,
             'Mise à jour appliquée, bascule vérifiée.'),
        ]

        def remplir(carnet, nombre):
            for jours, nature, heures, description in activites[:nombre]:
                element = carnet.ajouterElement(
                    date=aujourdhui - datetime.timedelta(days=jours),
                    nature=nature, description=description,
                )
                element.dureeHeures = heures
                element.save(update_fields=['dureeHeures'])
            carnet.refresh_from_db()

        carnet = CarnetARCEP.pourAgent(qualifiee)
        if carnet.nombreElements == 0:
            remplir(carnet, 2)
            carnet.valider(chefUnite=chef)
            lignes.append('  carnet visé par le chef, téléchargeable (UC24)')

        carnet = CarnetARCEP.pourAgent(enMentorat)
        if carnet.nombreElements == 0:
            remplir(carnet, 1)
            carnet.valider(chefUnite=chef)
            carnet.ajouterElement(
                date=aujourdhui,
                nature='Supervision de la liaison satellitaire',
                description="Consigné après le visa : la validation est à refaire.",
            )
            carnet.refresh_from_db()
            lignes.append('  carnet à viser de nouveau après un ajout (RG10)')
        elif carnet.valide:
            # Même consommation que côté QIP : viser épuise la démonstration.
            element = carnet.ajouterElement(
                date=aujourdhui,
                nature='Contrôle de la chaîne de collecte MTO',
                description="Consigné après le visa : la validation est à refaire.",
            )
            element.dureeHeures = 2.5
            element.save(update_fields=['dureeHeures'])
            carnet.refresh_from_db()
            lignes.append('  carnet déjà visé — un ajout relance le visa (RG10)')

        # ── UC16, UC18 — de quoi corriger et de quoi valider ────────────────
        #
        # Le choix de la session se fait en deux temps.
        #
        # Elle doit d'abord être **pourvue de questions** : la plus ancienne
        # session d'essai de la base est une coquille vide reprise de
        # l'ancienne base, sur laquelle `enregistrerReponses()` n'aurait rien
        # à écrire — c'est le défaut qu'avait ma première version.
        #
        # Elle est ensuite **close de préférence** : composer y étant
        # impossible, ces copies ne consomment aucun accès au titre de RG18.
        # Mais au tout premier semis, aucune session n'est encore close ; on
        # prend alors la plus ancienne pourvue, exactement comme
        # `_creer_copies()` le fait pour l'unité QIP. Deux des cinq agents de
        # l'unité y laissent leur accès, trois le gardent.
        sessions = [
            candidate
            for candidate in Evaluation.objects.filter(
                type=TypeEvaluation.ESSAI,
            ).order_by('pk')
            if candidate.questions.exists()
        ]
        maintenant = timezone.now()
        evaluation = next(
            (session for session in sessions if session.dateHeureFin < maintenant),
            sessions[0] if sessions else None,
        )
        if evaluation is not None:
            if not Copie.objects.filter(
                evaluation=evaluation, agent=qualifiee,
            ).exists():
                copie = Copie.objects.create(
                    evaluation=evaluation, agent=qualifiee,
                )
                copie.enregistrerReponses(self._reponses(
                    evaluation, justes=round(evaluation.nombreQuestions * 0.88),
                ))
                copie.soumettre()
                copie.valider(note=Decimal('88'), evaluateur=evaluateur)
                lignes.append(
                    '  copie validée 88/100, corrigé téléchargeable (UC18, RG16)'
                )
            if not Copie.objects.filter(
                evaluation=evaluation, agent=enMentorat,
            ).exists():
                copie = Copie.objects.create(
                    evaluation=evaluation, agent=enMentorat,
                )
                copie.enregistrerReponses(self._reponses(
                    evaluation, justes=round(evaluation.nombreQuestions * 0.71),
                ))
                copie.soumettre()
                copie.refresh_from_db()
                lignes.append(
                    f'  copie « {copie.get_statut_display()} » '
                    f'{copie.noteProvisoire.normalize():f}/100, en attente de '
                    f'validation (UC16)'
                )

        for ligne in lignes:
            self.stdout.write(ligne)

    # =========================================================================
    # Remise à zéro
    # =========================================================================

    def _supprimer_jeu_demo(self) -> int:
        """
        Supprime le jeu de démonstration, en commençant par ce qui référence
        les comptes par une clé protégée (Mentorat.mentor, Question.concepteur,
        Evaluation.concepteur, Cours.instructeur et AvisCorrection.approbateur
        sont en PROTECT).
        """
        from django.db.models import Q

        from apps.comptes.models import Utilisateur
        from apps.cours.models import Cours
        from apps.documents.models import Document
        from apps.evaluations.models import AvisCorrection, Copie, Evaluation, Question
        from apps.parcours.models import Formation, Mentorat, PeriodeEssai, PieceDossier

        # Les deux unités de démonstration, sans quoi `--reinitialiser`
        # laisserait la seconde derrière lui.
        comptes = Utilisateur.objects.filter(
            Q(matricule__startswith=PREFIXE_DEMO)
            | Q(matricule__startswith=self.PREFIXE_RSI)
        )
        total = 0

        for ensemble in (
            # Les avis d'abord : leur approbateur est en PROTECT.
            AvisCorrection.objects.filter(
                Q(copie__agent__in=comptes) | Q(approbateur__in=comptes)
            ),
            Copie.objects.filter(Q(agent__in=comptes) | Q(correcteur__in=comptes)),
            Document.objects.filter(
                Q(producteur__in=comptes) | Q(approbateur__in=comptes)
            ),
            Cours.objects.filter(instructeur__in=comptes),
            PieceDossier.objects.filter(agent__in=comptes),
            Evaluation.objects.filter(concepteur__in=comptes),
            Question.objects.filter(concepteur__in=comptes),
            Mentorat.objects.filter(mentore__in=comptes) | Mentorat.objects.filter(mentor__in=comptes),
            Formation.objects.filter(agent__in=comptes),
            PeriodeEssai.objects.filter(agent__in=comptes),
        ):
            nombre, _detail = ensemble.delete()
            total += nombre

        nombre, _detail = comptes.delete()
        return total + nombre

    # =========================================================================
    # Petits utilitaires partagés par les étapes
    # =========================================================================

    @staticmethod
    def _compte(suffixe: str):
        """Le compte de démonstration dont le matricule finit par `suffixe`."""
        from apps.comptes.models import Utilisateur

        return Utilisateur.objects.filter(
            matricule=f'{PREFIXE_DEMO}{suffixe}',
        ).first()

    @staticmethod
    def _fichier_pdf(titre: str, paragraphes):
        """
        Fabrique un vrai PDF lisible, pour les pièces et les supports de cours.

        Le dépôt ne porte aucun fichier binaire de démonstration : les PDF
        sont engendrés par `core/pdf.py`, le même module que celui des
        rapports (lot 6) et du carnet (lot 7). Le fichier est donc réellement
        ouvrable après téléchargement — c'est ce qui rend RG17 et UC20
        vérifiables.
        """
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, Spacer

        from core import pdf as mise_en_page

        feuille = mise_en_page.styles()
        elements = mise_en_page.en_tete(
            feuille, titre, 'Document de démonstration — contenu fictif',
        )
        for texte in paragraphes:
            elements.append(Paragraph(texte, feuille['Normal']))
            elements.append(Spacer(1, 3 * mm))
        return mise_en_page.construire(
            elements, titre, mention_provisoire=False, feuille=feuille,
        )

    # =========================================================================
    # Parcours de démonstration (lot 2)
    # =========================================================================

    def _creer_parcours(self, unite):
        """
        Donne du contenu aux écrans UC6 à UC12 et UC26.

        Les situations couvrent les règles du lot 2 : une période en cours
        proche de son évaluation (RG3), une période renouvelée (RG2), une
        période concluante suivie d'un mentorat (RG8), et une qualification
        dont l'échéance de maintien approche (RG20).
        """
        import datetime

        from apps.comptes.models import Utilisateur
        from apps.parcours.models import (
            Formation, Mentorat, PeriodeEssai, Qualification, TypeFormation,
        )
        from core.validators import ajouter_annees, ajouter_mois

        aujourdhui = datetime.date.today()

        def compte(suffixe):
            return Utilisateur.objects.filter(matricule=f'{PREFIXE_DEMO}{suffixe}').first()

        agent = compte('0002')          # Fatoumata KABORÉ
        agentMentor = compte('0008')    # Aminata SANKARA
        mentor = compte('0003')         # Issa SAWADOGO
        chef = compte('0006')           # Salimata COMPAORÉ
        evaluateur = compte('0004')     # Mariam OUÉDRAOGO

        if not all([agent, agentMentor, mentor, chef, evaluateur]):
            return

        self.stdout.write('')
        self.stdout.write('Parcours de démonstration :')

        # ── RG3 — période d'essai dont l'évaluation est due dans 7 jours ────
        if not PeriodeEssai.objects.filter(agent=agent).exists():
            debut = ajouter_mois(aujourdhui + datetime.timedelta(days=7), -3)
            PeriodeEssai.objects.create(agent=agent, dateDebut=debut)
            self.stdout.write(
                "  période d'essai en cours, évaluation due dans 7 jours (RG3)"
            )

        # ── RG2 et RG8 — période renouvelée puis concluante, et mentorat ────
        if not PeriodeEssai.objects.filter(agent=agentMentor).exists():
            periode = PeriodeEssai.objects.create(
                agent=agentMentor, dateDebut=ajouter_mois(aujourdhui, -8),
            )
            periode.enregistrerResultat(note=55, evaluateur=evaluateur)   # non concluante
            periode.renouveler()                                          # RG2
            periode.enregistrerResultat(note=82, evaluateur=evaluateur)   # concluante
            self.stdout.write(
                "  période d'essai renouvelée puis concluante (RG2, RG5)"
            )

            if not Mentorat.objects.filter(mentore=agentMentor).exists():
                Mentorat.objects.create(
                    mentore=agentMentor, mentor=mentor, chefUnite=chef,
                    dateDebut=ajouter_mois(aujourdhui, -2),
                    objectifs="Prise en main des procédures de l'unité QIP.",
                )
                self.stdout.write('  mentorat en cours (RG8, RG19)')

        # ── RG20 — qualification dont le maintien approche ──────────────────
        if not Formation.objects.filter(agent=agentMentor).exists():
            # Échéance dans deux mois : le maintien est en alerte (RG20). Tout
            # le reste se place **avant** cette date d'obtention : le stage s'y
            # achève, la pré-qualification le précède. La chronologie était
            # jusqu'ici incohérente — le stage se terminait dix mois avant de
            # commencer, et le bordereau d'envoi affichait la plage à l'envers.
            obtention = ajouter_annees(ajouter_mois(aujourdhui, 2), -2)
            Formation.objects.create(
                agent=agentMentor, type=TypeFormation.PREQUALIFICATION,
                intitule='Pré-qualification CNS',
                dateDebut=ajouter_mois(obtention, -5),
                dateFin=ajouter_mois(obtention, -3),
                resultat=True,
            )
            qualifiante = Formation.objects.create(
                agent=agentMentor, type=TypeFormation.STAGE_QUALIFIANT,
                intitule='Qualification initiale CNS (EAMAC)',
                dateDebut=ajouter_mois(obtention, -2),
                dateFin=obtention,
                resultat=True,
            )
            Qualification.objects.create(
                formation=qualifiante, dateObtention=obtention,
            )
            self.stdout.write(
                "  qualification dont l'échéance de maintien est dans 2 mois (RG20)"
            )

        # ── RG9 — la formation de maintien, en attente de son résultat ─────
        #
        # RG9 adosse le maintien à deux pièces : une formation de type
        # « maintien » et une évaluation du même type. La formation est ici
        # **terminée mais non notée** : l'instructeur a encore quelque chose
        # à faire, et surtout l'échéance d'Aminata reste en alerte à l'écran
        # « Échéances de maintien ». L'enregistrer comme admise la
        # repousserait de deux ans et viderait la seule alerte du jeu.
        if not Formation.objects.filter(
            agent=agentMentor, type=TypeFormation.MAINTIEN,
        ).exists():
            Formation.objects.create(
                agent=agentMentor, type=TypeFormation.MAINTIEN,
                intitule='Maintien de compétences CNS',
                dateDebut=ajouter_mois(aujourdhui, -1),
                dateFin=aujourdhui - datetime.timedelta(days=10),
                lieu='Ouagadougou',
            )
            self.stdout.write(
                '  formation de maintien terminée, résultat à enregistrer (RG9, UC11)'
            )

        # ── Stage qualifiant en attente de résultat (UC11) ──────────────────
        if not Formation.objects.filter(agent=agent, type=TypeFormation.STAGE_QUALIFIANT).exists():
            Formation.objects.create(
                agent=agent, type=TypeFormation.STAGE_QUALIFIANT,
                intitule='Qualification initiale RSI (EAMAC)',
                dateDebut=ajouter_mois(aujourdhui, -4),
                dateFin=aujourdhui,
            )
            self.stdout.write('  stage qualifiant en attente de résultat (UC11)')

        # ── Mentorat terminé et évalué, source du rapport de mentorat ───────
        # Le mentorat d'Aminata reste « en cours » pour l'écran UC12 : il ne
        # peut donc pas servir de source à un rapport de fin de mentorat.
        # Celui de Hamadou est clos et noté (RG5), ce qui rend le rapport, sa
        # validation (UC22) et son téléchargement (RG17) démontrables.
        agentMentore = self._compte('0009')
        if agentMentore is not None and not PeriodeEssai.objects.filter(
            agent=agentMentore,
        ).exists():
            periode = PeriodeEssai.objects.create(
                agent=agentMentore, dateDebut=ajouter_mois(aujourdhui, -11),
            )
            periode.enregistrerResultat(
                note=78, evaluateur=evaluateur,
                avisChefUnite="Agent assidu, à confirmer dans ses fonctions.",
            )
            mentorat = Mentorat.objects.create(
                mentore=agentMentore, mentor=mentor, chefUnite=chef,
                dateDebut=ajouter_mois(aujourdhui, -8),
                dateFin=ajouter_mois(aujourdhui, -1),
                objectifs="Autonomie sur la maintenance des aides radio.",
            )
            mentorat.enregistrerEvaluation(
                note=84,
                appreciation="Objectifs atteints : l'agent intervient seul sur "
                             "les aides radio et consigne correctement ses "
                             "interventions.",
            )
            self.stdout.write(
                '  mentorat terminé et évalué 84/100 (RG5), prêt pour son rapport'
            )

    # =========================================================================
    # Pièces du dossier (lot 2, UC26)
    # =========================================================================

    #: Pièces déposées par l'agent, avec le texte de leur PDF de démonstration.
    PIECES_DEMO = [
        ('0002', 'acteNaissance', "Acte de naissance",
         ["Extrait du registre des actes de naissance.",
          "Pièce de démonstration : aucune donnée réelle n'y figure."]),
        ('0002', 'diplome', "Diplôme",
         ["Diplôme de technicien supérieur en électronique.",
          "Mention : bien. Établissement fictif, pour la démonstration."]),
        ('0002', 'cv', "Curriculum vitæ",
         ["Parcours professionnel résumé de l'agent.",
          "Pièce de démonstration."]),
        ('0009', 'certificatMedical', "Certificat médical",
         ["Aptitude médicale constatée pour l'exercice des fonctions.",
          "Pièce de démonstration."]),
    ]

    def _creer_parcours_par_etape(self):
        """
        RG14 — un agent par étape du parcours, pour pouvoir toutes les essayer.

        **Pourquoi.** L'étape ne se stocke pas : `services.etape_parcours()`
        la déduit des données, en partant de la plus avancée. Quatre des huit
        étapes n'étaient atteintes par aucun agent du jeu — elles existaient
        dans le code sans jamais apparaître à l'écran, donc sans qu'on puisse
        vérifier ce qu'elles autorisent ni ce qu'elles interdisent.

        **L'ordre compte.** La déduction s'arrête à la première étape
        trouvée en partant du haut : une qualification masque une formation,
        qui masque un mentorat, qui masque la période d'essai. Chaque agent
        ne reçoit donc **que** les données de son étape ; lui en ajouter
        d'autres le ferait glisser ailleurs.

        **Adama SOMÉ ne reçoit rien**, et c'est voulu : « Recruté » est
        précisément l'étape de celui dont le parcours n'a pas commencé. C'est
        par lui qu'on essaie l'ouverture d'une période d'essai (UC6).
        """
        from decimal import Decimal

        from apps.parcours.models import (
            Formation,
            PeriodeEssai,
            Qualification,
            TypeFormation,
        )
        from core.validators import ajouter_mois

        aujourdhui = datetime.date.today()

        # ── 0011 — en période d'essai ────────────────────────────────
        # Une période ouverte, ni jugée ni rompue : `concluante` reste à None.
        # Elle finit dans deux mois, donc hors de la fenêtre d'alerte de RG3
        # — l'alerte à J-14 reste la démonstration de Fatoumata KABORÉ.
        agent = self._compte('0011')
        if agent is not None and not PeriodeEssai.objects.filter(agent=agent).exists():
            PeriodeEssai.objects.create(
                agent=agent,
                dateDebut=ajouter_mois(aujourdhui, -1),
                dateFin=ajouter_mois(aujourdhui, 2),
            )
            self.stdout.write("  Bintou ZERBO : période d'essai en cours")

        # ── 0012 — essai non concluant ─────────────────────────────
        # Déjà renouvelée une fois (RG2 n'en permet pas deux) et jugée non
        # concluante : l'écran doit donc refuser un second renouvellement.
        # C'est là tout l'intérêt de cet agent — il rend le refus visible.
        agent = self._compte('0012')
        if agent is not None and not PeriodeEssai.objects.filter(agent=agent).exists():
            PeriodeEssai.objects.create(
                agent=agent,
                dateDebut=ajouter_mois(aujourdhui, -6),
                dateFin=aujourdhui - datetime.timedelta(days=5),
                nombreRenouvellements=1,
                concluante=False,
                note=Decimal('48'),
                dateFinReelle=aujourdhui - datetime.timedelta(days=5),
                avisChefUnite="Acquis techniques insuffisants à l'issue du "
                              'renouvellement.',
            )
            self.stdout.write('  Karim OUATTARA : essai non concluant, '
                              'renouvellement déjà consommé (RG2)')

        # ── 0013 — contrat rompu ─────────────────────────────────
        # RG7 — une période rompue n'est plus renouvelable, et la rupture
        # l'emporte sur toute autre lecture de l'état.
        agent = self._compte('0013')
        if agent is not None and not PeriodeEssai.objects.filter(agent=agent).exists():
            PeriodeEssai.objects.create(
                agent=agent,
                dateDebut=ajouter_mois(aujourdhui, -4),
                dateFin=ajouter_mois(aujourdhui, -1),
                contratRompu=True,
                dateFinReelle=ajouter_mois(aujourdhui, -2),
                avisChefUnite='Rupture à la demande de l\'agent.',
            )
            self.stdout.write('  Nafissatou BAMBARA : contrat rompu (RG7)')

        # ── 0014 — maintien échu ────────────────────────────────
        # RG20 — le maintien est dû deux ans après l'obtention. Une
        # qualification obtenue il y a deux ans et demi est donc échue, et
        # l'écran des échéances doit la signaler autrement qu'une alerte :
        # Aminata SANKARA est « en alerte », Souleymane KONATÉ est « échu ».
        agent = self._compte('0014')
        if agent is not None and not Formation.objects.filter(agent=agent).exists():
            obtention = ajouter_mois(aujourdhui, -30)
            qualifiante = Formation.objects.create(
                agent=agent, type=TypeFormation.STAGE_QUALIFIANT,
                intitule='Qualification initiale CNS (EAMAC)',
                dateDebut=ajouter_mois(obtention, -2),
                dateFin=obtention,
                resultat=True,
            )
            Qualification.objects.create(
                formation=qualifiante, dateObtention=obtention,
            )
            self.stdout.write('  Souleymane KONATÉ : maintien échu (RG20)')

        # ── 0010 — recruté ───────────────────────────────────
        # Rien à créer : c'est l'absence de données qui fait l'étape. On le
        # dit tout de même, pour qu'un jeu incomplet se repère à la lecture.
        agent = self._compte('0010')
        if agent is not None:
            self.stdout.write('  Adama SOMÉ : recruté, aucun parcours — '
                              "c'est par lui qu'on ouvre une période d'essai")

    def _creer_pieces_dossier(self):
        """
        UC26 — le dossier de l'agent doit porter des pièces réellement
        ouvrables, sans quoi l'écran « Mes pièces » ne démontre rien.

        RG24 — ces PDF pèsent quelques kilo-octets : ils passent largement
        sous la limite de 5 Mo.
        """
        from apps.parcours.models import PieceDossier

        crees = 0
        for suffixe, typePiece, titre, paragraphes in self.PIECES_DEMO:
            agent = self._compte(suffixe)
            if agent is None:
                continue
            if PieceDossier.objects.filter(agent=agent, typePiece=typePiece).exists():
                continue
            piece = PieceDossier(agent=agent, typePiece=typePiece)
            piece.fichier.save(
                f'{typePiece}-{agent.identifiant}.pdf',
                self._fichier_pdf(titre, paragraphes),
                save=True,
            )
            crees += 1

        if crees:
            self.stdout.write('')
            self.stdout.write('Pièces du dossier de démonstration :')
            self.stdout.write(f'  {crees} pièce(s) déposée(s), avec un PDF ouvrable (UC26, RG24)')

    # =========================================================================
    # Une évaluation que l'on peut composer maintenant (lot 4, UC15)
    # =========================================================================

    #: Durée du créneau ouvert par le semis. Assez longue pour qu'une
    #: démonstration reste possible les jours suivants, assez courte pour que
    #: le compte à rebours de l'écran reste lisible — il s'affiche en jours et
    #: heures au-delà de vingt-quatre heures.
    CRENEAU_COMPOSABLE = datetime.timedelta(days=14)

    def _ouvrir_evaluation_composable(self, evaluateur):
        """
        Garantit une évaluation **ouverte à l'instant du semis**.

        Les évaluations semées portaient toutes des créneaux datés, et RG23
        ferme la composition à `dateHeureFin`. Quelques semaines plus tard
        aucune n'était plus ouverte : un agent qui se connectait pour passer
        une épreuve ne trouvait rien, et l'écran de composition (UC15, DS09)
        n'était plus atteignable sans engendrer d'abord une évaluation à la
        main. Mesuré le 30 décembre 2026 : six évaluations, zéro ouverte, la
        dernière close depuis le 21.

        Le créneau part donc de l'heure du semis. Et il faut un agent qui n'a
        pas encore rendu : RG18 interdit de recomposer une évaluation déjà
        remise, de sorte qu'une évaluation ouverte mais déjà composée par tout
        le monde ne démontrerait rien.
        """
        from django.utils import timezone

        from apps.evaluations.models import (
            Copie, Evaluation, Question, TypeEvaluation,
        )

        # Agents laissés sans copie par `_creer_copies` : l'un d'eux au moins
        # doit pouvoir composer.
        candidats = [c for c in (self._compte(s) for s in ('0011', '0010', '0012'))
                     if c is not None]
        if not candidats:
            return

        maintenant = timezone.now()
        deja_ouvertes = Evaluation.objects.filter(
            dateHeureDebut__lte=maintenant, dateHeureFin__gte=maintenant,
        )
        for evaluation in deja_ouvertes:
            if evaluation.questions.count() == 0:
                continue
            libres = [agent for agent in candidats if not Copie.objects.filter(
                evaluation=evaluation, agent=agent,
            ).exists()]
            if libres:
                self.stdout.write('')
                self.stdout.write(
                    'Évaluation composable : déjà ouverte, créneau jusqu\'au '
                    f'{timezone.localtime(evaluation.dateHeureFin):%d/%m/%Y %H:%M}'
                )
                return

        attendu = self.QUESTIONS_PAR_EVALUATION
        if Question.objects.filter(active=True).count() < attendu:
            return

        ouverture = maintenant - datetime.timedelta(minutes=10)
        fermeture = maintenant + self.CRENEAU_COMPOSABLE

        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION,
            intitule='Évaluation de qualification — session de démonstration',
            dateHeureDebut=ouverture,
            dateHeureFin=fermeture,
            # RG23 — la durée de l'épreuve est celle du créneau.
            dureeMinutes=max(1, int((fermeture - ouverture).total_seconds() // 60)),
            concepteur=evaluateur,
        )
        evaluation.ajouterQuestions(
            Question.selectionner(TypeEvaluation.QUALIFICATION, attendu)
        )

        self.stdout.write('')
        self.stdout.write('Évaluation composable (UC15) :')
        self.stdout.write(
            f'  {evaluation.nombreQuestions} questions, ouverte jusqu\'au '
            f'{timezone.localtime(fermeture):%d/%m/%Y a %H:%M}'
        )
        self.stdout.write(
            '  a composer avec : '
            + ', '.join(agent.identifiant for agent in candidats)
        )

    # =========================================================================
    # Copies de démonstration (lot 4, UC15 à UC18)
    # =========================================================================

    def _creer_copies(self, evaluateur):
        """
        Rend les écrans de correction et de notes démontrables :

          - une copie **validée** : la note est définitive, la copie corrigée
            est donc téléchargeable (UC18) ;
          - une copie **corrigée** mais non validée : l'évaluateur a de quoi
            exercer UC16, et l'agent voit « non communiquée » (RG16) ;
          - Aminata SANKARA (0008) est laissée **sans copie** : c'est par elle
            que l'écran de composition (UC15, DS09) reste atteignable, car
            RG18 interdit de recomposer une évaluation déjà rendue.
        """
        from decimal import Decimal

        from apps.evaluations.models import (
            AvisCorrection, Copie, Evaluation, TypeEvaluation,
        )

        evaluation = Evaluation.objects.filter(
            concepteur=evaluateur, type=TypeEvaluation.ESSAI,
        ).order_by('pk').first()
        if evaluation is None or evaluation.questions.count() == 0:
            return

        # Qui porte quelle copie, et surtout qui n'en porte aucune :
        # composer consomme définitivement l'accès à l'évaluation (RG18), donc
        # un agent au moins doit rester vierge pour que l'écran de composition
        # soit encore atteignable après le semis.
        agentNote = self._compte('0009')      # Hamadou DIALLO — copie validée
        agentCorrigee = self._compte('0002')  # Fatoumata KABORÉ — copie corrigée
        responsable = self._compte('0007')    # Rasmané NIKIEMA — avis (UC17)
        if agentNote is None or agentCorrigee is None:
            return

        lignes = []

        # ── Copie validée : note définitive, donc téléchargeable (UC18) ─────
        if not Copie.objects.filter(evaluation=evaluation, agent=agentNote).exists():
            copie = Copie.objects.create(evaluation=evaluation, agent=agentNote)
            copie.enregistrerReponses(self._reponses(
                evaluation, justes=round(evaluation.nombreQuestions * 0.85),
            ))
            copie.soumettre()
            # UC16 — l'évaluateur **ajuste** la note provisoire avant de la
            # rendre définitive : c'est tout l'objet de l'écran.
            copie.valider(note=Decimal('85'), evaluateur=evaluateur)
            lignes.append(
                f"  {agentNote.matricule} : copie validée 85/100, copie corrigée "
                f"téléchargeable (UC18, RG16)"
            )
            if responsable is not None:
                AvisCorrection.objects.create(
                    copie=copie, approbateur=responsable,
                    commentaire="Correction conforme au barème ; la note "
                                "provisoire a été relevée au vu de la "
                                "justification apportée en question 4.",
                )
                lignes.append('  un avis porté sur cette correction (UC17)')

        # ── Copie corrigée en attente de validation (UC16) ──────────────────
        if not Copie.objects.filter(evaluation=evaluation, agent=agentCorrigee).exists():
            copie = Copie.objects.create(evaluation=evaluation, agent=agentCorrigee)
            copie.enregistrerReponses(self._reponses(
                evaluation, justes=round(evaluation.nombreQuestions * 0.67),
            ))
            copie.soumettre()
            copie.refresh_from_db()
            lignes.append(
                f"  {agentCorrigee.matricule} : copie « {copie.get_statut_display()} » "
                f"{copie.noteProvisoire.normalize():f}/100, en attente de "
                f"validation (UC16) — l'agent ne voit aucune note (RG16)"
            )

        if lignes:
            self.stdout.write('')
            self.stdout.write('Copies de démonstration :')
            for ligne in lignes:
                self.stdout.write(ligne)

    def _ouvrir_evaluation_maintien(self, evaluateur):
        """
        RG9 et RG20 — la session de maintien de qualification, déjà passée.

        Le maintien s'adosse à une formation de type « maintien » **et** à
        une évaluation du même type : la seconde manquait au jeu, si bien
        que le quatrième type d'évaluation n'apparaissait nulle part à
        l'écran. La voici, au format de l'unité, avec la copie validée
        d'Aminata SANKARA, seule titulaire d'une qualification.

        **Rien n'est branché sur la `Qualification`** : réussir l'épreuve ne
        repousse pas l'échéance, et c'est voulu. Aujourd'hui, seul
        l'enregistrement du résultat de la formation de maintien la repousse
        (`VueFormation.enregistrer_resultat`). L'échéance d'Aminata reste
        donc en alerte, et l'écran « Échéances de maintien » garde la sienne.

        Le créneau est **clos** : la session a eu lieu. La composition reste
        démontrable par l'évaluation d'essai, qu'Aminata n'a pas passée
        (RG18).
        """
        from decimal import Decimal

        from django.utils import timezone

        from apps.evaluations.models import (
            Copie, Evaluation, Question, TypeEvaluation,
        )

        if Evaluation.objects.filter(type=TypeEvaluation.MAINTIEN).exists():
            return

        agent = self._compte('0008')        # Aminata SANKARA, qualifiée
        if agent is None:
            return

        attendu = self.QUESTIONS_PAR_EVALUATION
        if Question.objects.filter(active=True).count() < attendu:
            return

        # La session s'est tenue le dernier jour de la formation de maintien.
        ouverture = (timezone.now() - datetime.timedelta(days=10)).replace(
            minute=0, second=0, microsecond=0,
        )
        fermeture = ouverture + datetime.timedelta(hours=2)

        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.MAINTIEN,
            intitule='Maintien de qualification CNS — session de démonstration',
            dateHeureDebut=ouverture,
            dateHeureFin=fermeture,
            dureeMinutes=int((fermeture - ouverture).total_seconds() // 60),
            concepteur=evaluateur,
        )
        evaluation.ajouterQuestions(
            Question.selectionner(TypeEvaluation.MAINTIEN, attendu)
        )

        copie = Copie.objects.create(evaluation=evaluation, agent=agent)
        copie.enregistrerReponses(self._reponses(evaluation, justes=88))
        copie.soumettre()
        copie.valider(note=Decimal('88'), evaluateur=evaluateur)
        # `soumettre()` horodate à l'instant présent ; la copie est rendue
        # dans son créneau, pas dix jours après sa fermeture.
        copie.dateSoumission = ouverture + datetime.timedelta(minutes=95)
        copie.save(update_fields=['dateSoumission'])

        self.stdout.write('')
        self.stdout.write('Évaluation de maintien de démonstration :')
        self.stdout.write(
            f'  {evaluation.nombreQuestions} questions, créneau clos du '
            f'{timezone.localtime(ouverture):%d/%m/%Y %H:%M} au '
            f'{timezone.localtime(fermeture):%H:%M} (RG23)'
        )
        self.stdout.write(
            f'  copie « {copie.get_statut_display()} » 88/100, réussie : '
            f"l'agent y voit sa note et sa grille (UC18)"
        )
        self.stdout.write(
            "  l'échéance de maintien n'en est pas repoussée : seul "
            'le résultat de la formation la repousse (RG9)'
        )
    @staticmethod
    def _reponses(evaluation, justes: int) -> dict:
        """
        Construit un jeu de réponses : les `justes` premières questions sont
        correctes, les suivantes portent une proposition fausse.

        Format attendu par `Copie.enregistrerReponses()` (RG23) :
        {identifiant de question: [identifiants de proposition]}.
        """
        reponses = {}
        for rang, question in enumerate(evaluation.getQuestions()):
            propositions = list(question.propositions.all())
            if rang < justes:
                choisies = [p for p in propositions if p.estCorrecte]
            else:
                fausses = [p for p in propositions if not p.estCorrecte]
                choisies = fausses[:1]
            reponses[question.pk] = [p.pk for p in choisies]
        return reponses

    # =========================================================================
    # Supports de cours (lot 5, UC19, UC20)
    # =========================================================================

    #: (thème, titre, publié, présentation, corps du PDF)
    COURS_DEMO = [
        ('Navigation aérienne', 'Les aides radio à la navigation', True,
         "Panorama des aides VOR, DME, NDB et ILS, et de leur rôle dans la "
         "navigation.",
         ["1. Le VOR fournit un relèvement magnétique par rapport à la station.",
          "2. Le DME fournit la distance oblique entre l'aéronef et la station.",
          "3. L'ILS guide l'aéronef en axe (localizer) et en pente (glide path).",
          "4. Le NDB, plus ancien, fournit un relèvement relatif."]),
        ('Navigation aérienne', 'Surveillance : radar primaire et secondaire', True,
         "Ce que chaque radar mesure, et ce que seul le secondaire apporte.",
         ["Le radar primaire mesure une distance et un azimut par écho.",
          "Le radar secondaire interroge le transpondeur : il obtient en plus "
          "l'identification et l'altitude de l'aéronef.",
          "Les deux chaînes sont exploitées en complément l'une de l'autre."]),
        ("Maintenance des équipements CNS", "Maintenance préventive des baies", True,
         "Gammes de maintenance préventive et consignation des interventions.",
         ["Avant toute intervention : consignation, puis contrôle d'absence de tension.",
          "La bascule sur l'alimentation de secours se vérifie groupe en route.",
          "Chaque intervention est consignée au carnet ARCEP, heure comprise (RG10)."]),
        ("Procédures de l'unité", "Accueil des agents nouvellement recrutés", False,
         "Brouillon : support en cours de rédaction, non publié.",
         ["Ce support est encore un brouillon : il n'est visible que de son "
          "instructeur, et son téléchargement est refusé aux agents."]),
    ]

    def _creer_cours(self):
        """
        UC20 — « liste par thème et **téléchargement** ».

        Les supports repris du jeu antérieur n'ont pas de fichier : l'écran
        n'offrait donc aucun téléchargement. Ceux-ci en portent un, engendré
        comme les autres PDF de l'application.
        """
        from apps.cours.models import Cours

        instructeur = self._compte('0005')    # Boukary TRAORÉ
        if instructeur is None:
            return

        crees = 0
        for ordre, (theme, titre, publie, presentation, corps) in enumerate(
            self.COURS_DEMO, start=1,
        ):
            if Cours.objects.filter(titre=titre, theme=theme).exists():
                continue
            cours = Cours(
                titre=titre, theme=theme, instructeur=instructeur,
                contenu=presentation, ordre=ordre, publie=publie,
            )
            cours.save()
            cours.fichier.save(
                self._nom_fichier(titre),
                self._fichier_pdf(titre, corps),
                save=True,
            )
            crees += 1

        if crees:
            self.stdout.write('')
            self.stdout.write('Supports de cours de démonstration :')
            self.stdout.write(
                f'  {crees} support(s) avec fichier, téléchargeables par thème (UC20)'
            )
            self.stdout.write(
                '  dont un brouillon : son téléchargement est refusé aux agents'
            )

    @staticmethod
    def _nom_fichier(titre: str) -> str:
        """Un nom de fichier lisible, sans accent ni espace."""
        import re
        import unicodedata

        sans_accent = ''.join(
            c for c in unicodedata.normalize('NFD', titre)
            if unicodedata.category(c) != 'Mn'
        )
        return re.sub(r'[^A-Za-z0-9]+', '-', sans_accent).strip('-').lower() + '.pdf'

    # =========================================================================
    # Documents (lot 6, UC21, UC22, UC25)
    # =========================================================================

    def _creer_documents(self):
        """
        Rend RG17 démontrable : « seul un document validé est téléchargeable ».

        Quatre situations, les quatre états de la figure D7 mis à part le
        document qui n'existe pas encore :

          - rapport de période d'essai **validé** → téléchargeable ;
          - rapport de mentorat **validé** → téléchargeable ;
          - bordereau d'envoi **en attente** → à décider (UC22) ;
          - bordereau d'envoi **rejeté** avec motif → non téléchargeable.
        """
        from apps.documents.models import Document, TypeDocument
        from apps.parcours.models import Formation, Mentorat, PeriodeEssai, TypeFormation

        agent = self._compte('0002')          # Fatoumata KABORÉ
        agentMentor = self._compte('0008')    # Aminata SANKARA
        agentMentore = self._compte('0009')   # Hamadou DIALLO
        mentor = self._compte('0003')         # Issa SAWADOGO
        evaluateur = self._compte('0004')     # Mariam OUÉDRAOGO
        instructeur = self._compte('0005')    # Boukary TRAORÉ
        chef = self._compte('0006')           # Salimata COMPAORÉ
        responsable = self._compte('0007')    # Rasmané NIKIEMA

        lignes = []

        # ── Rapport de période d'essai, validé (RG6, RG17) ──────────────────
        periode = PeriodeEssai.objects.filter(
            agent=agentMentor, concluante=True,
        ).order_by('-dateDebut').first()
        if periode is not None and not Document.objects.filter(
            type=TypeDocument.RAPPORT_PERIODE_ESSAI, periodeEssai=periode,
        ).exists():
            document = self._produire(
                TypeDocument.RAPPORT_PERIODE_ESSAI, evaluateur, periodeEssai=periode,
            )
            document.valider(approbateur=responsable)
            lignes.append(
                "  rapport de période d'essai validé : téléchargeable "
                "pour signature (RG17, UC25)"
            )

        # ── Rapport de fin de mentorat, validé (RG6, RG17) ──────────────────
        mentorat = Mentorat.objects.filter(
            mentore=agentMentore,
        ).exclude(note=None).order_by('-dateDebut').first()
        if mentorat is not None and not Document.objects.filter(
            type=TypeDocument.RAPPORT_MENTORAT, mentorat=mentorat,
        ).exists():
            document = self._produire(
                TypeDocument.RAPPORT_MENTORAT, mentor, mentorat=mentorat,
            )
            document.valider(approbateur=chef)
            lignes.append(
                '  rapport de fin de mentorat validé : téléchargeable (RG17, UC25)'
            )

        # ── Bordereau d'envoi en attente de décision (UC22) ─────────────────
        qualifiante = Formation.objects.filter(
            agent=agentMentor, type=TypeFormation.STAGE_QUALIFIANT,
        ).order_by('-dateDebut').first()
        if qualifiante is not None and not Document.objects.filter(
            type=TypeDocument.BORDEREAU_ENVOI, formation=qualifiante,
        ).exists():
            self._produire(
                TypeDocument.BORDEREAU_ENVOI, instructeur, formation=qualifiante,
            )
            lignes.append(
                "  bordereau d'envoi en attente : à valider ou à rejeter (UC22) "
                "— son téléchargement est refusé (RG17)"
            )

        # ── Bordereau d'envoi rejeté, avec motif (figure D7) ────────────────
        stage = Formation.objects.filter(
            agent=agent, type=TypeFormation.STAGE_QUALIFIANT,
        ).order_by('-dateDebut').first()
        if stage is not None and not Document.objects.filter(
            type=TypeDocument.BORDEREAU_ENVOI, formation=stage,
        ).exists():
            document = self._produire(
                TypeDocument.BORDEREAU_ENVOI, instructeur, formation=stage,
            )
            document.rejeter(
                motif="Le résultat du stage n'est pas encore enregistré : le "
                      "bordereau est prématuré.",
                approbateur=responsable,
            )
            lignes.append(
                "  bordereau d'envoi rejeté avec motif : non téléchargeable (RG17)"
            )

        if lignes:
            self.stdout.write('')
            self.stdout.write('Documents de démonstration :')
            for ligne in lignes:
                self.stdout.write(ligne)

    @staticmethod
    def _produire(type_document, producteur, **source):
        """
        DS12 — produireFichier() : le document naît « en attente », PDF compris.

        Même chemin que l'écran UC21 : aucune donnée n'est écrite à la main
        dans la base, c'est le modèle qui engendre le fichier.
        """
        from apps.documents.models import Document

        document = Document(type=type_document, producteur=producteur, **source)
        document.full_clean(exclude=['fichier'])
        document.save()
        document.produireFichier()
        return document

    def _reparer_documents_valides(self):
        """
        Un document **validé** doit porter son PDF : sans fichier, RG17 est
        indémontrable — le bouton de téléchargement s'affiche, et le serveur
        répond « fichier introuvable ».

        Les documents repris au lot 6 étaient dans ce cas : leur statut avait
        été transféré, pas leur fichier. On engendre le PDF manquant **sans
        toucher au statut** ni à la décision déjà enregistrée (ENF3) :
        `produireFichier()` refuserait, à juste titre, de régénérer un
        document validé.
        """
        from django.db.models import Q

        from apps.documents.canevas import engendrer_pdf
        from apps.documents.models import Document, StatutDocument

        sans_fichier = Document.objects.filter(
            Q(fichier='') | Q(fichier__isnull=True),
            statut=StatutDocument.VALIDE,
        )
        repares = 0
        for document in sans_fichier:
            if document.source is None:
                continue
            nom, contenu = engendrer_pdf(document)
            document.fichier.save(nom, contenu, save=True)
            repares += 1

        if repares:
            self.stdout.write('')
            self.stdout.write(self.style.WARNING(
                f'{repares} document(s) validé(s) sans fichier : PDF engendré, '
                f'statut et décision inchangés (RG17).'
            ))

    # =========================================================================
    # Carnets ARCEP de démonstration (lot 7)
    # =========================================================================

    def _creer_carnets(self):
        """
        Deux situations complémentaires, pour les écrans UC23 et UC24 :
          - un carnet **validé**, donc téléchargeable ;
          - un carnet dont la validation a été **relancée** par un ajout
            postérieur au visa (RG10), donc à viser de nouveau.

        Le second cas se consomme : une fois le carnet visé, « viser un
        carnet » n'a plus de matière. Une nouvelle exécution le rearme en
        consignant une activité de plus, ce que RG10 suffit à traduire.
        """
        import datetime

        from apps.carnet.models import CarnetARCEP
        from apps.comptes.models import Utilisateur

        aujourdhui = datetime.date.today()

        def compte(suffixe):
            return Utilisateur.objects.filter(matricule=f'{PREFIXE_DEMO}{suffixe}').first()

        agent = compte('0002')          # Fatoumata KABORÉ
        agentMentor = compte('0008')    # Aminata SANKARA
        chef = compte('0006')           # Salimata COMPAORÉ
        if not all([agent, agentMentor, chef]):
            return

        activites = [
            (12, 'Maintenance préventive VOR/DME', 4.5,
             'Intervention conforme aux procédures du constructeur.'),
            (9, 'Test de la chaîne radar secondaire', 3.0,
             "Relevés consignés, aucun écart constaté."),
            (5, 'Contrôle des alimentations sans coupure', 2.5,
             'Batteries remplacées sur la baie 2.'),
        ]

        self.stdout.write('')
        self.stdout.write('Carnets ARCEP de démonstration :')

        # ── Carnet validé, prêt à être téléchargé (UC24) ────────────────────
        carnet = CarnetARCEP.pourAgent(agentMentor)
        if carnet.nombreElements == 0:
            for jours, nature, heures, description in activites:
                element = carnet.ajouterElement(
                    date=aujourdhui - datetime.timedelta(days=jours),
                    nature=nature, description=description,
                )
                element.dureeHeures = heures
                element.save(update_fields=['dureeHeures'])
            carnet.refresh_from_db()
            carnet.valider(chefUnite=chef)
            self.stdout.write(
                f"  {agentMentor.matricule} : carnet validé par le chef d'unité, "
                f"téléchargeable (UC24)"
            )

        # ── Carnet dont le visa a été relancé par un ajout (RG10) ───────────
        carnet = CarnetARCEP.pourAgent(agent)
        if carnet.nombreElements == 0:
            for jours, nature, heures, description in activites[:2]:
                element = carnet.ajouterElement(
                    date=aujourdhui - datetime.timedelta(days=jours),
                    nature=nature, description=description,
                )
                element.dureeHeures = heures
                element.save(update_fields=['dureeHeures'])
            carnet.refresh_from_db()
            carnet.valider(chefUnite=chef)
            # L'agent consigne une activité après le visa : RG10 relance la
            # validation, le carnet repasse « non validé ».
            carnet.ajouterElement(
                date=aujourdhui - datetime.timedelta(days=1),
                nature='Supervision du réseau AFTN',
                description="Relève de poste, aucun incident à signaler.",
            )
            carnet.refresh_from_db()
            self.stdout.write(
                f"  {agent.matricule} : visa relancé par un ajout postérieur "
                f"(RG10), carnet à viser de nouveau"
            )
        elif carnet.valide:
            # La démonstration de UC24 se consomme : dès que le chef d'unité
            # vise ce carnet, il n'y a plus rien à viser et la tuile
            # « Carnets à viser » retombe à zéro. Une activité de plus relance
            # la validation (RG10) et rearme la démonstration. Le carnet
            # validé d'Aminata SANKARA reste intact : le téléchargement d'un
            # carnet visé demeure démontrable de son côté.
            element = carnet.ajouterElement(
                date=aujourdhui,
                nature='Relevé des paramètres du VOR après intervention',
                description="Consigné après le visa : la validation est à refaire.",
            )
            element.dureeHeures = 2.0
            element.save(update_fields=['dureeHeures'])
            carnet.refresh_from_db()
            self.stdout.write(
                f"  {agent.matricule} : carnet déjà visé — une activité "
                f"consignée ce jour relance le visa (RG10), « viser un "
                f"carnet » redevient démontrable"
            )

    # =========================================================================
    # Banque de questions et évaluations de démonstration (lot 3)
    # =========================================================================

    #: Nombre de questions d'une évaluation de fin de période d'essai.
    #: Le dossier ne le fixe pas ; l'unité l'a arrêté à cent, réparties sur
    #: les trois parties (RG4) — soit 34, 33 et 33.
    QUESTIONS_PAR_EVALUATION = 100

    def _creer_banque_questions(self, evaluateur):
        """
        Alimente la banque pour que UC14 puisse générer une évaluation d'essai
        (RG4 : les trois parties doivent être servies).

        Les énoncés viennent du paquet `apps.evaluations.banque_demo`, qui en
        tient plus d'un millier. Les lignes sont écrites en masse : une
        création par question et une par proposition représenteraient près de
        cinq mille allers-retours vers la base, et le semis passerait de
        quelques secondes à plusieurs minutes.
        """
        import datetime

        from django.utils import timezone

        from apps.evaluations import banque_demo
        from apps.evaluations.models import (
            Evaluation, Proposition, Question, TypeEvaluation,
        )

        self.stdout.write('')
        self.stdout.write('Banque de questions de démonstration :')

        # Deux questions actives ne doivent pas porter le même énoncé :
        # l'agent verrait sinon deux fois la même question dans un tirage.
        deja_en_banque = set(
            Question.objects.filter(active=True).values_list('enonce', flat=True)
        )

        a_creer, propositions_par_enonce, ignorees = [], {}, 0
        source = banque_demo.construire()
        for type_question, difficulte, enonce, propositions in source:
            if enonce in deja_en_banque:
                ignorees += 1
                continue
            a_creer.append(Question(
                enonce=enonce, type=type_question, difficulte=difficulte,
                concepteur=evaluateur, points=10,
            ))
            propositions_par_enonce[enonce] = propositions
            deja_en_banque.add(enonce)

        Question.objects.bulk_create(a_creer, batch_size=500)

        # `bulk_create` ne renseigne pas toujours les clés : on relit les
        # questions que l'on vient d'écrire pour rattacher les propositions.
        questions = Question.objects.filter(
            concepteur=evaluateur, enonce__in=list(propositions_par_enonce),
        ).only('id', 'enonce')
        Proposition.objects.bulk_create(
            [
                Proposition(question=question, texte=texte, estCorrecte=correcte)
                for question in questions
                for texte, correcte in propositions_par_enonce[question.enonce]
            ],
            batch_size=1000,
        )

        self._resynchroniser_propositions(evaluateur, source)
        self._desactiver_questions_perimees(evaluateur, source)

        # Le compte des questions créées et celui de la banque entière sont
        # deux choses différentes : au deuxième passage, la commande n'en crée
        # aucune et la banque en compte pourtant mille.
        detail = ', '.join(
            f'{nombre} {libelle}'
            for libelle, nombre in sorted(banque_demo.repartition().items())
        )
        active = Question.objects.filter(active=True).count()
        self.stdout.write(f'  {len(a_creer)} question(s) créée(s)')
        if ignorees:
            self.stdout.write(
                f'  {ignorees} question(s) écartée(s) : un énoncé identique '
                f'était déjà en banque'
            )
        self.stdout.write(
            f'  banque : {active} questions actives ; la source en fournit '
            f'{detail}'
        )

        self._ouvrir_evaluation_essai(evaluateur, source)

    @staticmethod
    def _desactiver_questions_perimees(evaluateur, banque):
        """
        Retire du tirage les questions de démonstration que la source ne
        porte plus — un énoncé reformulé, par exemple.

        Elles sont **désactivées, jamais supprimées** : c'est déjà la façon
        dont le modèle traite une question retirée de la banque, et les
        copies déjà composées continuent de pointer dessus. Sans cela, le
        tirage suivant les repêchait et la formulation corrigée ne prenait
        jamais effet.
        """
        from apps.evaluations.models import Question

        enonces = {enonce for _t, _d, enonce, _p in banque}
        perimees = (Question.objects
                    .filter(concepteur=evaluateur, active=True)
                    .exclude(enonce__in=enonces))
        nombre = perimees.update(active=False)
        if nombre:
            print(f'  {nombre} question(s) retirée(s) du tirage : la source '
                  f'ne les porte plus')

    @staticmethod
    def _resynchroniser_propositions(evaluateur, banque):
        """
        Remet les propositions en accord avec la source, à énoncé inchangé.

        Le semis écarte tout énoncé déjà en banque : une question dont **les
        réponses** ont été reformulées gardait donc ses anciennes
        propositions. C'est arrivé en retirant les repères du dossier des
        textes — l'énoncé n'avait pas bougé, la bonne réponse citait encore
        une règle par son numéro.
        """
        from apps.evaluations.models import Proposition, Question

        attendues = {enonce: propositions for _t, _d, enonce, propositions in banque}
        questions = (Question.objects
                     .filter(concepteur=evaluateur, enonce__in=list(attendues))
                     .prefetch_related('propositions'))

        reprises = 0
        for question in questions:
            actuelles = [(p.texte, p.estCorrecte) for p in question.propositions.all()]
            if actuelles == attendues[question.enonce]:
                continue
            question.propositions.all().delete()
            Proposition.objects.bulk_create([
                Proposition(question=question, texte=texte, estCorrecte=correcte)
                for texte, correcte in attendues[question.enonce]
            ])
            reprises += 1
        if reprises:
            print(f'  {reprises} question(s) dont les propositions ont été remises '
                  f'en accord avec la source')

    def _ouvrir_evaluation_essai(self, evaluateur, source):
        """
        Une seule évaluation d'essai de démonstration, **au format de
        l'unité** : cent questions réparties sur les trois parties.

        Le semis converge vers une épreuve unique. Une évaluation trop courte
        est portée au format, et ses copies sont refaites : des copies qui
        n'auraient répondu qu'à six questions sur cent rendraient l'écran de
        correction incompréhensible. Les évaluations de démonstration
        surnuméraires, qui ne portent aucune copie, sont retirées.

        Rien n'est touché hors du jeu de démonstration : seules les
        évaluations de ce concepteur et les copies des comptes de
        démonstration entrent dans ce traitement.
        """
        import datetime

        from django.utils import timezone

        from apps.evaluations.models import (
            Copie, Evaluation, Question, TypeEvaluation,
        )

        attendu = self.QUESTIONS_PAR_EVALUATION
        existantes = list(
            Evaluation.objects.filter(
                concepteur=evaluateur, type=TypeEvaluation.ESSAI,
            ).order_by('pk')
        )

        # L'épreuve de référence est la plus ancienne : c'est à elle que les
        # copies de démonstration se rattachent.
        reference = existantes[0] if existantes else None

        for evaluation in existantes[1:]:
            if Copie.objects.filter(evaluation=evaluation).exists():
                continue
            self.stdout.write(
                f'  évaluation surnuméraire retirée '
                f'({evaluation.nombreQuestions} questions, aucune copie)'
            )
            evaluation.delete()

        maintenant = timezone.now()
        if reference is None:
            reference = Evaluation.objects.create(
                type=TypeEvaluation.ESSAI,
                intitule="Évaluation de fin de période d'essai — démonstration",
                dateHeureDebut=maintenant - datetime.timedelta(hours=1),
                dateHeureFin=maintenant + datetime.timedelta(days=7),
                dureeMinutes=120,
                concepteur=evaluateur,
            )

        # Une question dont l'énoncé a été reformulé n'est plus dans la
        # source : la garder au sujet laisserait une formulation corrigée
        # ailleurs mais figée ici. L'épreuve est alors refaite, copies
        # comprises.
        enonces_source = {enonce for _t, _d, enonce, _p in source}
        perimees = [
            question for question in reference.questions.all()
            if question.enonce not in enonces_source
        ]
        if reference.nombreQuestions == attendu and not perimees:
            return
        if perimees:
            self.stdout.write(
                f'  {len(perimees)} question(s) périmée(s) au sujet : '
                f"l'épreuve est refaite"
            )

        copies = Copie.objects.filter(
            evaluation=reference, agent__matricule__startswith=PREFIXE_DEMO,
        )
        nombre_copies = copies.count()
        copies.delete()

        reference.ajouterQuestions(
            Question.selectionner(TypeEvaluation.ESSAI, attendu)
        )
        # Cent questions demandent plus d'une heure.
        reference.dureeMinutes = 120
        reference.dateHeureFin = maintenant + datetime.timedelta(days=7)
        reference.save(update_fields=['dureeMinutes', 'dateHeureFin'])

        self.stdout.write(
            f"  évaluation d'essai au format de l'unité : "
            f'{reference.nombreQuestions} questions, réparties '
            f'{reference.repartitionParType}'
        )
        if nombre_copies:
            self.stdout.write(
                f'  {nombre_copies} copie(s) de démonstration refaite(s) sur '
                f'le nouveau sujet'
            )
