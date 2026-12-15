"""
Retire les formations saisies deux fois par l'import de l'ancienne base.

L'import a été rejoué : chaque ligne existe une seconde fois, décalée de deux
jours. L'écran « Résultats EAMAC » montrait ainsi six stages en attente pour
quatre agents — Ndeye DIOP deux fois, Malick SY deux fois — sans que rien
n'indique lequel noter.

La commande ne devine pas : une ligne n'est retirée que si une autre ligne du
**même agent** porte le **même intitulé** et commence à moins de dix jours.
Entre les deux, elle garde celle qui porte une qualification ou un document —
une décision déjà enregistrée ne se supprime pas — et à défaut la plus
ancienne. Si les deux en portent, elle ne touche à rien et le signale.

Sans option, elle n'affiche que ce qu'elle ferait. `--confirmer` exécute, et
`--sauvegarde` écrit les lignes retirées dans un fichier qu'il suffit de
recharger (`manage.py loaddata`) pour revenir en arrière.

    manage.py purger_doublons_formations
    manage.py purger_doublons_formations --confirmer --sauvegarde sauvegardes/doublons.json
"""

from itertools import combinations

from django.core import serializers
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.documents.models import Document
from apps.parcours.models import Formation

ECART_MAXIMAL_EN_JOURS = 10


def porte_une_decision(formation: Formation) -> bool:
    """Vrai si la ligne tient une qualification ou un document déjà produit."""
    if getattr(formation, 'qualification', None):
        return True
    return Document.objects.filter(formation=formation).exists()


def paires_en_double(formations: list[Formation]) -> list[tuple[Formation, Formation]]:
    paires = []
    for premiere, seconde in combinations(formations, 2):
        if premiere.agent_id != seconde.agent_id:
            continue
        if premiere.intitule != seconde.intitule:
            continue
        ecart = abs((premiere.dateDebut - seconde.dateDebut).days)
        if ecart > ECART_MAXIMAL_EN_JOURS:
            continue
        paires.append((premiere, seconde))
    return paires


class Command(BaseCommand):
    help = "Retire les formations en double héritées de l'ancienne base."

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirmer', action='store_true',
            help="Exécute la suppression. Sans cette option, rien n'est touché.",
        )
        parser.add_argument(
            '--sauvegarde', default=None,
            help='Fichier où écrire les lignes retirées, rechargeable par loaddata.',
        )

    def handle(self, *args, **options):
        formations = list(
            Formation.objects.select_related('agent').order_by('agent_id', 'dateDebut')
        )

        a_retirer: list[tuple[Formation, Formation]] = []
        conflits: list[tuple[Formation, Formation]] = []

        for premiere, seconde in paires_en_double(formations):
            porte_a = porte_une_decision(premiere)
            porte_b = porte_une_decision(seconde)
            if porte_a and porte_b:
                conflits.append((premiere, seconde))
                continue
            # On garde celle qui porte une décision ; sinon la plus ancienne.
            if porte_b:
                garde, jette = seconde, premiere
            else:
                garde, jette = premiere, seconde
            a_retirer.append((jette, garde))

        for jette, garde in a_retirer:
            self.stdout.write(
                f'  {jette.agent.matricule:<16} {jette.agent.nomComplet:<20} '
                f'{jette.type:<20} {jette.dateDebut}  '
                f'(retirée : #{jette.pk} — gardée : #{garde.pk})'
            )
        for premiere, seconde in conflits:
            self.stdout.write(self.style.WARNING(
                f'  conservées toutes deux, chacune porte une décision : '
                f'#{premiere.pk} et #{seconde.pk} ({premiere.agent.nomComplet})'
            ))

        if not a_retirer:
            self.stdout.write(self.style.SUCCESS('Aucun doublon.'))
            return

        if not options['confirmer']:
            self.stdout.write(self.style.WARNING(
                f'\n{len(a_retirer)} ligne(s) seraient retirées. '
                'Relancez avec --confirmer pour les supprimer.'
            ))
            return

        identifiants = [jette.pk for jette, _ in a_retirer]
        lignes = Formation.objects.filter(pk__in=identifiants)

        if options['sauvegarde']:
            with open(options['sauvegarde'], 'w', encoding='utf-8') as fichier:
                fichier.write(serializers.serialize('json', lignes, indent=2))
            self.stdout.write(f"\nSauvegarde : {options['sauvegarde']}")

        with transaction.atomic():
            nombre, _ = lignes.delete()

        self.stdout.write(self.style.SUCCESS(
            f'{nombre} ligne(s) retirée(s). '
            f'Formations restantes : {Formation.objects.count()}.'
        ))
