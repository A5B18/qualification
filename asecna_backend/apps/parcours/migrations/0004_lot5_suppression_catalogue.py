"""
Lot 5 — suppression du catalogue de formations transitoire.

`CatalogueFormation` (anciennement `Training`) n'existait pas dans le
diagramme de classes : il avait été conservé au lot 2 parce que `cours` et
`evaluations` s'y référaient encore. Le lot 3 a détaché `evaluations`, le
lot 5 détache `cours` : le modèle n'a plus aucune dépendance.

Les cinq lignes du catalogue restent disponibles dans les sauvegardes
(`sauvegardes/asecna_qip_avant_lots4a7_*.sql`) et leur intitulé a été repris
comme thème des cours.
"""

from django.db import migrations


def tracer_le_catalogue(apps, schema_editor):
    """Affiche le contenu supprimé, pour que la trace figure au journal."""
    Catalogue = apps.get_model('parcours', 'CatalogueFormation')
    lignes = list(Catalogue.objects.order_by('pk').values_list('pk', 'title'))
    if lignes:
        print('\n  Catalogue de formations supprimé (données en sauvegarde) :')
        for identifiant, intitule in lignes:
            print(f'    #{identifiant} — {intitule}')


def rien_a_defaire(apps, schema_editor):
    """La suppression n'est pas réversible : restaurez la sauvegarde."""


class Migration(migrations.Migration):

    dependencies = [
        ('parcours', '0003_lot2_libelles'),
        # Le catalogue ne peut disparaître qu'une fois `cours` détaché.
        ('cours', '0002_lot5_cours_autonome'),
        ('evaluations', '0002_lot3_banque_questions'),
    ]

    operations = [
        migrations.RunPython(tracer_le_catalogue, rien_a_defaire),
        migrations.DeleteModel(name='CatalogueFormation'),
    ]
