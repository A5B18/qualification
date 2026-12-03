"""
Jeu de données de démonstration.

Conformément au lot 1 : une unité, un utilisateur par rôle, et un utilisateur
cumulant deux rôles (RG22). Toutes les données sont fictives — les captures
d'écran du chapitre 3 ne doivent jamais montrer de vrais dossiers d'agents.

    python manage.py donnees_demo
    python manage.py donnees_demo --reinitialiser   # recrée les comptes de démonstration

Les comptes créés utilisent tous le même mot de passe, affiché en fin
d'exécution.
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

        if crees:
            self._creer_parcours(unite)
            evaluateur = Utilisateur.objects.filter(
                matricule=f'{PREFIXE_DEMO}0004',
            ).first()
            if evaluateur is not None:
                self._creer_banque_questions(evaluateur)
            self._creer_carnets()

        self.stdout.write('')
        if crees:
            self.stdout.write(self.style.SUCCESS(f"{crees} compte(s) de démonstration créé(s)."))
            self.stdout.write(self.style.SUCCESS(
                f"Mot de passe commun : {MOT_DE_PASSE_DEMO}"
            ))
        else:
            self.stdout.write(
                "Aucun compte créé : le jeu de démonstration est déjà en place "
                "(utilisez --reinitialiser pour le recréer)."
            )

    # =========================================================================
    # Remise à zéro
    # =========================================================================

    def _supprimer_jeu_demo(self) -> int:
        """
        Supprime le jeu de démonstration, en commençant par ce qui référence
        les comptes par une clé protégée (Mentorat.mentor, Question.concepteur,
        Evaluation.concepteur sont en PROTECT).
        """
        from apps.comptes.models import Utilisateur
        from apps.evaluations.models import Evaluation, Question
        from apps.parcours.models import Formation, Mentorat, PeriodeEssai

        comptes = Utilisateur.objects.filter(matricule__startswith=PREFIXE_DEMO)
        total = 0

        for ensemble in (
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
            Formation.objects.create(
                agent=agentMentor, type=TypeFormation.PREQUALIFICATION,
                intitule='Pré-qualification CNS',
                dateDebut=ajouter_mois(aujourdhui, -14),
                dateFin=ajouter_mois(aujourdhui, -12),
                resultat=True,
            )
            qualifiante = Formation.objects.create(
                agent=agentMentor, type=TypeFormation.STAGE_QUALIFIANT,
                intitule='Qualification initiale CNS (EAMAC)',
                dateDebut=ajouter_mois(aujourdhui, -12),
                dateFin=ajouter_mois(aujourdhui, -22),
                resultat=True,
            )
            # Échéance dans deux mois : le maintien est en alerte (RG20).
            obtention = ajouter_annees(ajouter_mois(aujourdhui, 2), -2)
            qualifiante.dateFin = obtention
            qualifiante.save()
            Qualification.objects.create(
                formation=qualifiante, dateObtention=obtention,
            )
            self.stdout.write(
                "  qualification dont l'échéance de maintien est dans 2 mois (RG20)"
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

    # =========================================================================
    # Carnets ARCEP de démonstration (lot 7)
    # =========================================================================

    def _creer_carnets(self):
        """
        Deux situations complémentaires, pour les écrans UC23 et UC24 :
          - un carnet **validé**, donc téléchargeable ;
          - un carnet dont la validation a été **relancée** par un ajout
            postérieur au visa (RG10), donc à viser de nouveau.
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

    # =========================================================================
    # Banque de questions et évaluations de démonstration (lot 3)
    # =========================================================================

    #: Trois parties (RG4), avec plusieurs niveaux de difficulté (RG11).
    QUESTIONS_DEMO = [
        ('generalites', 1, "Que signifie le sigle ASECNA ?", [
            ("Agence pour la Sécurité de la Navigation Aérienne en Afrique "
             "et à Madagascar", True),
            ("Association des Services de Contrôle de la Navigation Aérienne", False),
            ("Autorité de Surveillance et de Certification de la Navigation Aérienne", False),
        ]),
        ('generalites', 1, "Le carnet ARCEP est visé par le chef d'unité.", [
            ("Vrai", True), ("Faux", False),
        ]),
        ('generalites', 2, "Quelle est la durée réglementaire de la période d'essai ?", [
            ("Trois mois, renouvelable une fois", True),
            ("Six mois, non renouvelable", False),
            ("Un an, renouvelable deux fois", False),
        ]),
        ('generalites', 3, "À quelle fréquence le maintien de qualification est-il dû ?", [
            ("Tous les deux ans", True),
            ("Tous les ans", False),
            ("Tous les cinq ans", False),
        ]),
        ('technique', 2, "Un ILS comprend un localizer et un glide path.", [
            ("Vrai", True), ("Faux", False),
        ]),
        ('technique', 3, "Quelle est la bande de fréquence d'un VOR ?", [
            ("108 – 117,975 MHz", True),
            ("329 – 335 MHz", False),
            ("960 – 1215 MHz", False),
            ("2700 – 2900 MHz", False),
        ]),
        ('technique', 4, "Quel équipement fournit la distance oblique à l'aéronef ?", [
            ("Le DME", True), ("Le VOR", False), ("Le NDB", False), ("L'ILS", False),
        ]),
        ('technique', 5, "Que fournit le radar secondaire que le primaire ne donne pas ?", [
            ("L'identification et l'altitude transmises par le transpondeur", True),
            ("La distance de l'aéronef uniquement", False),
            ("La vitesse au sol mesurée par effet Doppler", False),
        ]),
        ('unite', 2, "Qui vise le carnet ARCEP d'un agent de l'unité QIP ?", [
            ("Le chef d'unité", True),
            ("L'instructeur", False),
            ("Le représentant de l'ASECNA", False),
        ]),
        ('unite', 3, "Quel registre l'agent de l'unité QIP tient-il au quotidien ?", [
            ("Le carnet ARCEP", True),
            ("Le registre des vols", False),
            ("Le cahier de quart météo", False),
        ]),
        ('unite', 4, "Quel est le premier geste d'une bascule sur l'alimentation de secours ?", [
            ("Vérifier le groupe électrogène avant la bascule", True),
            ("Couper les départs puis relancer au hasard", False),
            ("Basculer l'onduleur sans consignation", False),
            ("Attendre le retour du réseau sans intervenir", False),
        ]),
        ('unite', 5, "Que consigne-t-on après une intervention sur l'alimentation ?", [
            ("La consignation dans le carnet, avec l'heure et le contrôle des départs", True),
            ("Rien, l'intervention est tracée automatiquement", False),
            ("Seulement la durée de la coupure", False),
        ]),
    ]

    def _creer_banque_questions(self, evaluateur):
        """
        Alimente la banque pour que UC14 puisse générer une évaluation d'essai
        (RG4 : les trois parties doivent être servies).
        """
        import datetime

        from django.utils import timezone

        from apps.evaluations.models import Evaluation, Question, TypeEvaluation

        if Question.objects.filter(concepteur=evaluateur).exists():
            return

        self.stdout.write('')
        self.stdout.write('Banque de questions de démonstration :')

        # Deux questions actives ne doivent pas porter le même énoncé :
        # l'agent verrait sinon deux fois la même question dans un tirage.
        deja_en_banque = set(
            Question.objects.filter(active=True).values_list('enonce', flat=True)
        )

        creees, ignorees = 0, 0
        for type_question, difficulte, enonce, propositions in self.QUESTIONS_DEMO:
            if enonce in deja_en_banque:
                ignorees += 1
                continue
            question = Question.objects.create(
                enonce=enonce, type=type_question, difficulte=difficulte,
                concepteur=evaluateur, points=10,
            )
            for texte, correcte in propositions:
                question.ajouterProposition(texte, correcte)
            deja_en_banque.add(enonce)
            creees += 1

        self.stdout.write(f'  {creees} questions actives, réparties sur les trois parties (RG4)')
        if ignorees:
            self.stdout.write(
                f'  {ignorees} question(s) ignorée(s) : un énoncé identique était déjà en banque'
            )

        # Une évaluation d'essai ouverte, pour la composition du lot 4.
        maintenant = timezone.now()
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.ESSAI,
            intitule="Évaluation de fin de période d'essai — démonstration",
            dateHeureDebut=maintenant - datetime.timedelta(hours=1),
            dateHeureFin=maintenant + datetime.timedelta(days=7),
            dureeMinutes=60,
            concepteur=evaluateur,
        )
        evaluation.ajouterQuestions(Question.selectionner(TypeEvaluation.ESSAI, 6))
        self.stdout.write(
            f'  évaluation d\'essai ouverte, {evaluation.nombreQuestions} questions '
            f'réparties {evaluation.repartitionParType} (RG4, RG23)'
        )
