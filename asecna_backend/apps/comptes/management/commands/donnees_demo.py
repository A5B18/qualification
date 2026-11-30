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

MOT_DE_PASSE_DEMO = 'Demo2026!QIP'

#: Préfixe des matricules de démonstration, pour pouvoir les distinguer.
PREFIXE_DEMO = 'QIP-DEMO-'

#: Un utilisateur par rôle, plus un cumul (RG22).
COMPTES_DEMO = [
    # (suffixe, identifiant, nom, prenom, [rôles])
    ('0001', 'a.zongo', 'ZONGO', 'Alassane', ['administrateur']),
    ('0002', 'f.kabore', 'KABORÉ', 'Fatoumata', ['agent']),
    ('0003', 'i.sawadogo', 'SAWADOGO', 'Issa', ['mentor']),
    ('0004', 'm.ouedraogo', 'OUÉDRAOGO', 'Mariam', ['evaluateur']),
    ('0005', 'b.traore', 'TRAORÉ', 'Boukary', ['instructeur']),
    ('0006', 's.compaore', 'COMPAORÉ', 'Salimata', ['chefUnite']),
    ('0007', 'r.nikiema', 'NIKIEMA', 'Rasmané', ['responsable']),
    # RG22 — cumul de rôles : cet agent est aussi mentor.
    ('0008', 'a.sankara', 'SANKARA', 'Aminata', ['agent', 'mentor']),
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
            supprimes, _ = Utilisateur.objects.filter(
                matricule__startswith=PREFIXE_DEMO,
            ).delete()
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
        for index, (suffixe, identifiant, nom, prenom, roles) in enumerate(COMPTES_DEMO):
            matricule = f'{PREFIXE_DEMO}{suffixe}'
            if Utilisateur.objects.filter(matricule=matricule).exists():
                continue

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
                f"  {matricule}  {identifiant:<14} {prenom} {nom:<12} → {', '.join(roles)}"
            )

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
