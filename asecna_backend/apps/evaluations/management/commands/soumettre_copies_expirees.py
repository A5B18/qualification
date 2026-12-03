"""
RG23 — soumission automatique des copies à l'heure de fin.

Toute copie encore en cours de composition sur une évaluation dont le créneau
est passé est soumise, puis corrigée automatiquement.

À lancer régulièrement par le planificateur du serveur (tâche planifiée
Windows ou cron), par exemple toutes les cinq minutes :

    python manage.py soumettre_copies_expirees
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Soumet les copies dont l'évaluation est fermée (RG23)."

    def handle(self, *args, **options):
        from apps.evaluations.views import soumettre_copies_expirees

        soumises = soumettre_copies_expirees()
        if soumises:
            self.stdout.write(self.style.SUCCESS(
                f"{soumises} copie(s) soumise(s) automatiquement et corrigée(s)."
            ))
        else:
            self.stdout.write("Aucune copie à soumettre.")
