"""
ENF5 — mesure du temps de réponse des écrans principaux.

Le dossier demande que l'application reste utilisable avec une centaine
d'agents en base. Cette commande crée au besoin ce volume, puis chronomètre
les appels d'API qui alimentent les écrans les plus chargés.

    python manage.py mesurer_temps_reponse
    python manage.py mesurer_temps_reponse --agents 100 --repetitions 5
    python manage.py mesurer_temps_reponse --nettoyer   # retire le jeu de mesure

Les comptes créés portent le préfixe « PERF- » : ils sont reconnaissables et
supprimables, et ne se mélangent pas au jeu de démonstration (« QIP-DEMO- »).
La mesure passe par le client de test Django : elle traverse donc la même
pile (session, permissions, sérialiseurs, requêtes SQL) qu'un vrai appel,
sans dépendre du réseau.
"""

from __future__ import annotations

import datetime
import statistics
import time

from django.core.management.base import BaseCommand
from django.db import transaction
from django.test import Client

#: Préfixe des matricules créés pour la mesure.
PREFIXE_PERF = 'PERF-'

MOT_DE_PASSE_PERF = 'password'

#: Seuil d'acceptation retenu pour ENF5, en millisecondes.
SEUIL_MS = 2000


class Command(BaseCommand):
    help = "ENF5 — mesure le temps de réponse des écrans avec 100 agents en base."

    def add_arguments(self, parseur):
        parseur.add_argument(
            '--agents', type=int, default=100,
            help="Nombre d'agents à avoir en base pour la mesure (défaut : 100).",
        )
        parseur.add_argument(
            '--repetitions', type=int, default=5,
            help="Nombre d'appels par écran (défaut : 5).",
        )
        parseur.add_argument(
            '--nettoyer', action='store_true',
            help="Supprime le jeu de mesure et s'arrête.",
        )

    def handle(self, *args, **options):
        from apps.comptes.models import Utilisateur

        if options['nettoyer']:
            nombre = self._nettoyer()
            self.stdout.write(self.style.WARNING(
                f"{nombre} enregistrement(s) de mesure supprimé(s)."
            ))
            return

        unite, chef = self._preparer_jeu(options['agents'])

        total = Utilisateur.objects.filter(unite=unite).count()
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(
            f"Jeu de mesure prêt : {total} comptes dans l'unité « {unite.code} »."
        ))
        self.stdout.write(
            f"Seuil retenu pour ENF5 : {SEUIL_MS} ms par écran "
            f"({options['repetitions']} appels par écran, médiane et maximum)."
        )
        self.stdout.write('')

        resultats = self._mesurer(chef, options['repetitions'])
        self._afficher(resultats)

    # =========================================================================
    # Jeu de mesure
    # =========================================================================

    @transaction.atomic
    def _preparer_jeu(self, nombre_agents: int):
        """Crée l'unité, un chef d'unité et les agents manquants."""
        from apps.comptes.models import LibelleRole, Role, Unite, Utilisateur
        from apps.comptes.utils import construire_identifiant

        for libelle in LibelleRole.values:
            Role.objects.get_or_create(libelle=libelle)

        unite, _creee = Unite.objects.get_or_create(
            code='PERF',
            defaults={
                'libelle': 'Unité de mesure des performances (ENF5)',
                'localisation': 'Ouagadougou',
                'pays': 'Burkina Faso',
                'description': "Jeu de mesure ENF5 — données fictives.",
            },
        )

        chef = Utilisateur.objects.filter(matricule=f'{PREFIXE_PERF}CHEF').first()
        if chef is None:
            chef = Utilisateur.objects.create_user(
                identifiant=construire_identifiant('Chef', 'Mesure'),
                email='chef.mesure@perf.qip.local',
                password=MOT_DE_PASSE_PERF,
                matricule=f'{PREFIXE_PERF}CHEF',
                nom='MESURE', prenom='Chef', unite=unite,
                dateRecrutement=datetime.date.today() - datetime.timedelta(days=3000),
            )
            chef.attribuerRoles(['chefUnite', 'evaluateur'])

        existants = Utilisateur.objects.filter(
            matricule__startswith=PREFIXE_PERF,
        ).exclude(matricule=f'{PREFIXE_PERF}CHEF').count()

        a_creer = max(0, nombre_agents - existants)
        if a_creer:
            self.stdout.write(f"Création de {a_creer} agent(s) de mesure…")
        aujourdhui = datetime.date.today()
        for index in range(existants, existants + a_creer):
            matricule = f'{PREFIXE_PERF}{index + 1:04d}'
            identifiant = construire_identifiant('Agent', f'Mesure{index + 1}')
            agent = Utilisateur.objects.create_user(
                identifiant=identifiant,
                email=f'{identifiant}@perf.qip.local',
                password=MOT_DE_PASSE_PERF,
                matricule=matricule,
                nom=f'MESURE{index + 1}', prenom='Agent', unite=unite,
                dateRecrutement=aujourdhui - datetime.timedelta(days=200 + index),
            )
            agent.attribuerRoles(['agent'])

        self._garnir_parcours(unite)
        return unite, chef

    def _garnir_parcours(self, unite):
        """
        Donne du contenu aux écrans de suivi : sans données rattachées, la
        mesure ne dirait rien des jointures ni des sérialiseurs.
        """
        from apps.carnet.models import CarnetARCEP
        from apps.comptes.models import Utilisateur
        from apps.parcours.models import PeriodeEssai
        from core.validators import ajouter_mois

        aujourdhui = datetime.date.today()
        agents = list(
            Utilisateur.objects.filter(
                matricule__startswith=PREFIXE_PERF,
            ).exclude(matricule=f'{PREFIXE_PERF}CHEF').order_by('matricule')
        )

        essais = 0
        for index, agent in enumerate(agents):
            if not PeriodeEssai.objects.filter(agent=agent).exists():
                PeriodeEssai.objects.create(
                    agent=agent, dateDebut=ajouter_mois(aujourdhui, -(index % 6) - 1),
                )
                essais += 1

        carnets = 0
        for index, agent in enumerate(agents):
            carnet = CarnetARCEP.pourAgent(agent)
            if carnet.nombreElements == 0:
                for jour in range(3):
                    carnet.ajouterElement(
                        date=aujourdhui - datetime.timedelta(days=jour + 1),
                        nature=f'Activité de mesure {jour + 1}',
                        description='Jeu de mesure ENF5.',
                    )
                carnets += 1

        if essais or carnets:
            self.stdout.write(
                f"  {essais} période(s) d'essai et {carnets} carnet(s) ajoutés "
                f"au jeu de mesure."
            )

    def _nettoyer(self) -> int:
        from apps.comptes.models import Unite, Utilisateur
        from apps.parcours.models import PeriodeEssai

        comptes = Utilisateur.objects.filter(matricule__startswith=PREFIXE_PERF)
        total, _detail = PeriodeEssai.objects.filter(agent__in=comptes).delete()
        nombre, _detail = comptes.delete()
        Unite.objects.filter(code='PERF', utilisateurs__isnull=True).delete()
        return total + nombre

    # =========================================================================
    # Mesure
    # =========================================================================

    #: Un appel par écran chargé de l'application.
    ECRANS = [
        ('Tableau de bord (UC1)', '/api/v1/comptes/tableau-de-bord/'),
        ('Liste des comptes (UC2)', '/api/v1/comptes/utilisateurs/'),
        ("Périodes d'essai (UC6)", '/api/v1/parcours/periodes-essai/'),
        ("Essais à évaluer (RG3)", '/api/v1/parcours/periodes-essai/a-evaluer/'),
        ('Mentorats (UC8)', '/api/v1/parcours/mentorats/'),
        ('Formations (UC10)', '/api/v1/parcours/formations/'),
        ('Échéances de maintien (UC12)', '/api/v1/parcours/qualifications/echeances/'),
        ('Banque de questions (UC13)', '/api/v1/evaluations/questions/'),
        ('Copies à corriger (UC16)', '/api/v1/evaluations/copies/'),
        ('Cours (UC20)', '/api/v1/cours/par-theme/'),
        ('Documents (UC22)', '/api/v1/documents/?statut=enAttente'),
        ('Carnets ARCEP (UC24)', '/api/v1/carnet/carnets/'),
    ]

    def _mesurer(self, chef, repetitions: int) -> list[dict]:
        # `localhost` figure dans ALLOWED_HOSTS ; l'en-tête par défaut du
        # client de test (« testserver ») serait refusé hors des tests.
        client = Client(SERVER_NAME='localhost')
        connexion = client.post(
            '/api/v1/comptes/connexion/',
            {'identifiant': chef.identifiant, 'motDePasse': MOT_DE_PASSE_PERF},
            content_type='application/json',
        )
        if connexion.status_code != 200:
            self.stderr.write(self.style.ERROR(
                f"Connexion du compte de mesure refusée ({connexion.status_code}). "
                f"Le mot de passe du compte {chef.matricule} a peut-être été changé ; "
                f"relancez avec --nettoyer puis réessayez."
            ))
            return []

        resultats = []
        for libelle, url in self.ECRANS:
            durees, statut = [], None
            for _ in range(repetitions):
                debut = time.perf_counter()
                reponse = client.get(url)
                durees.append((time.perf_counter() - debut) * 1000)
                statut = reponse.status_code
            resultats.append({
                'ecran': libelle,
                'url': url,
                'statut': statut,
                'median': statistics.median(durees),
                'max': max(durees),
            })
        return resultats

    def _afficher(self, resultats: list[dict]) -> None:
        if not resultats:
            return

        self.stdout.write(f"{'Écran':<32}{'Code':>6}{'Médiane':>12}{'Max':>10}")
        self.stdout.write('-' * 60)
        depassements = []
        for ligne in resultats:
            marque = ''
            if ligne['statut'] != 200:
                marque = '  (non mesuré : accès refusé ou route absente)'
            elif ligne['max'] > SEUIL_MS:
                marque = '  ← au-delà du seuil'
                depassements.append(ligne)
            self.stdout.write(
                f"{ligne['ecran']:<32}{ligne['statut']:>6}"
                f"{ligne['median']:>9.0f} ms{ligne['max']:>7.0f} ms{marque}"
            )

        self.stdout.write('-' * 60)
        mesures = [l for l in resultats if l['statut'] == 200]
        if mesures:
            pire = max(mesures, key=lambda l: l['max'])
            self.stdout.write(
                f"Écran le plus lent : {pire['ecran']} — {pire['max']:.0f} ms au maximum."
            )
        self.stdout.write('')
        if depassements:
            self.stdout.write(self.style.WARNING(
                f"ENF5 : {len(depassements)} écran(s) dépassent {SEUIL_MS} ms."
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"ENF5 respecté : tous les écrans répondent sous {SEUIL_MS} ms."
            ))
        self.stdout.write(
            "Mesure prise par le client de test Django, sur le poste de "
            "développement : elle traverse toute la pile applicative mais "
            "n'inclut ni le réseau, ni le rendu React."
        )
