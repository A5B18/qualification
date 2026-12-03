"""
Lot 5 — le cours devient autonome.

Le diagramme de classes ne prévoit pas de catalogue de formations : `Cours`
porte directement un `theme`. Le lien vers `parcours.CatalogueFormation`
disparaît donc, et le modèle transitoire peut être supprimé — `cours` était
sa dernière dépendance.

Transformation de données : l'intitulé de la formation du catalogue devient
le thème du cours, pour ne rien perdre du regroupement existant.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import core.validators


def appliquer_contraintes(schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


def reprendre_les_themes(apps, schema_editor):
    """L'intitulé de la formation du catalogue devient le thème du cours."""
    # Le renommage du modèle intervient après cette étape : à ce point, il
    # s'appelle encore `Course`.
    Cours = apps.get_model('cours', 'Course')

    for cours in Cours.objects.select_related('training').order_by('pk'):
        if not cours.theme:
            cours.theme = (
                cours.training.title if cours.training_id else 'Divers'
            )[:120]
            cours.save(update_fields=['theme'])

    appliquer_contraintes(schema_editor)


def rien_a_defaire(apps, schema_editor):
    """Le catalogue ayant été supprimé, il n'y a rien à restaurer."""


class Migration(migrations.Migration):

    dependencies = [
        ('cours', '0001_initial'),
        ('parcours', '0003_lot2_libelles'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RenameField('course', 'title', 'titre'),
        migrations.RenameField('course', 'file', 'fichier'),
        migrations.RenameField('course', 'created_at', 'datePublication'),
        migrations.RenameField('course', 'instructor', 'instructeur'),
        migrations.RenameField('course', 'content', 'contenu'),
        migrations.RenameField('course', 'order', 'ordre'),
        migrations.RenameField('course', 'is_published', 'publie'),
        migrations.RenameField('course', 'updated_at', 'dateModification'),
        migrations.AddField(
            model_name='course', name='theme',
            field=models.CharField(
                default='', max_length=120,
                help_text='Sert au regroupement des cours dans la liste (UC20).',
                verbose_name='Thème',
            ),
            preserve_default=False,
        ),

        # Le thème reprend l'intitulé de la formation du catalogue.
        migrations.RunPython(reprendre_les_themes, rien_a_defaire),

        migrations.RemoveField(model_name='course', name='training'),
        migrations.RenameModel(old_name='Course', new_name='Cours'),
        migrations.AlterModelTable(name='cours', table='cours_cours'),
        migrations.AlterField(
            model_name='cours', name='fichier',
            field=models.FileField(
                blank=True, null=True, upload_to='cours/%Y/%m/',
                validators=[core.validators.valider_taille_fichier],
                verbose_name='Fichier',
            ),
        ),
        migrations.AlterField(
            model_name='cours', name='instructeur',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='coursDeposes', to=settings.AUTH_USER_MODEL,
                verbose_name='Instructeur',
            ),
        ),
        migrations.AlterField(
            model_name='cours', name='publie',
            field=models.BooleanField(
                default=False,
                help_text="Un cours non publié n'est visible que de son instructeur.",
                verbose_name='Publié',
            ),
        ),
        migrations.AlterModelOptions(
            name='cours',
            options={
                'ordering': ['theme', 'ordre', 'titre'],
                'verbose_name': 'Cours',
                'verbose_name_plural': 'Cours',
            },
        ),
        migrations.AddIndex(
            model_name='cours',
            index=models.Index(fields=['theme'], name='idx_cours_theme'),
        ),
        migrations.AddIndex(
            model_name='cours',
            index=models.Index(fields=['publie'], name='idx_cours_publie'),
        ),
    ]
