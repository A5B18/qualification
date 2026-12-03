"""
Lot 4 — composition, correction automatique et validation.

Renommages (tables et données conservées) :
  ExamSession → Copie, Answer → Reponse, avec les noms du diagramme de classes.

Création : `AvisCorrection`.

Transformations de données :
  R8 — le champ unique `score` devient `noteProvisoire` et `noteFinale`, afin
       que l'agent ne voie une note définitive qu'après validation (RG16) ;
  R3 — le texte libre de chaque réponse est rapproché des propositions de sa
       question ; il reste archivé dans `reponseArchive` ;
  R10 — l'unicité (evaluation, agent) devient inconditionnelle (RG18) ;
  les motifs de rejet deviennent des `AvisCorrection`.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def appliquer_contraintes(schema_editor):
    """PostgreSQL refuse un ALTER TABLE tant qu'il reste des déclencheurs en attente."""
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


#: Les six statuts de l'existant se ramènent aux états de la figure D6.
CORRESPONDANCE_STATUT = {
    'IN_PROGRESS': 'enCours',
    'SUBMITTED': 'soumise',
    # La correction était commencée sans être achevée : la copie reste soumise.
    'CORRECTING': 'soumise',
    # La correction était faite et attendait un visa : la copie est corrigée.
    'PENDING_APPROVAL': 'corrigee',
    'GRADED': 'validee',
    # Une correction rejetée revient à l'état « corrigée » ; le motif du rejet
    # devient un avis de l'approbateur.
    'REJECTED': 'corrigee',
}


def convertir_copies(apps, schema_editor):
    """R8 et R10 — dédouble la note et reprend les statuts."""
    Copie = apps.get_model('evaluations', 'Copie')
    AvisCorrection = apps.get_model('evaluations', 'AvisCorrection')

    for copie in Copie.objects.order_by('pk'):
        ancien = copie.session_status
        copie.statut = CORRESPONDANCE_STATUT.get(ancien, 'enCours')

        # R8 — la note d'origine devient la note provisoire ; elle ne devient
        # définitive que pour les copies qui étaient effectivement validées.
        copie.noteProvisoire = copie.noteFinale
        if copie.statut != 'validee':
            copie.noteFinale = None
            copie.reussi = None

        # Le correcteur est celui qui avait corrigé la copie.
        copie.save(update_fields=[
            'statut', 'noteProvisoire', 'noteFinale', 'reussi',
        ])

        # Le motif de rejet devient un avis de l'approbateur (UC17).
        if (copie.rejection_reason or '').strip() and copie.approved_by_id:
            AvisCorrection.objects.create(
                copie=copie,
                approbateur_id=copie.approved_by_id,
                commentaire=copie.rejection_reason,
            )

    appliquer_contraintes(schema_editor)


def convertir_reponses(apps, schema_editor):
    """
    R3 — rapproche le texte libre des propositions de la question.

    Quand le texte correspond exactement à une proposition, celle-ci est
    cochée. Sinon, la réponse reste sans proposition : elle compte alors comme
    fausse, et le texte d'origine demeure dans `reponseArchive`.
    """
    Reponse = apps.get_model('evaluations', 'Reponse')
    Proposition = apps.get_model('evaluations', 'Proposition')

    rapprochees, non_rapprochees = 0, 0
    for reponse in Reponse.objects.select_related('question').order_by('pk'):
        texte = (reponse.reponseArchive or '').strip()
        proposition = Proposition.objects.filter(
            question_id=reponse.question_id, texte__iexact=texte,
        ).first() if texte else None

        if proposition is not None:
            reponse.propositions.set([proposition])
            rapprochees += 1
        else:
            non_rapprochees += 1

    print(f'\n  Réponses rapprochées d\'une proposition : {rapprochees}')
    if non_rapprochees:
        print(f'  Réponses conservées en archive seulement : {non_rapprochees} '
              f'(texte libre sans équivalent, risque R3)')

    appliquer_contraintes(schema_editor)


def rien_a_defaire(apps, schema_editor):
    """Les champs d'origine ayant disparu, il n'y a rien à restaurer."""


class Migration(migrations.Migration):

    dependencies = [
        ('evaluations', '0003_lot3_libelles'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # =====================================================================
        # 1. ExamSession → Copie
        # =====================================================================
        migrations.RemoveConstraint(
            model_name='examsession', name='unique_active_session_per_exam_agent',
        ),
        migrations.RenameModel(old_name='ExamSession', new_name='Copie'),
        migrations.AlterModelTable(name='copie', table='evaluations_copie'),
        migrations.RenameField('copie', 'exam', 'evaluation'),
        migrations.RenameField('copie', 'submitted_at', 'dateSoumission'),
        migrations.RenameField('copie', 'score', 'noteFinale'),
        migrations.RenameField('copie', 'is_passed', 'reussi'),
        migrations.RenameField('copie', 'graded_by', 'correcteur'),
        migrations.RenameField('copie', 'started_at', 'dateDebut'),
        migrations.RenameField('copie', 'graded_at', 'dateCorrection'),
        migrations.RenameField('copie', 'updated_at', 'dateModification'),
        migrations.AddField(
            model_name='copie', name='noteProvisoire',
            field=models.DecimalField(
                blank=True, decimal_places=2, max_digits=5, null=True,
                help_text='Calculée par la correction automatique.',
                verbose_name='Note provisoire (/100)',
            ),
        ),
        migrations.AddField(
            model_name='copie', name='statut',
            field=models.CharField(
                default='enCours',
                choices=[
                    ('enCours', 'En cours de composition'),
                    ('soumise', 'Soumise'),
                    ('corrigee', 'Corrigée'),
                    ('validee', 'Validée'),
                ], max_length=20, verbose_name='Statut',
            ),
        ),
        migrations.AlterField(
            model_name='copie', name='evaluation',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='copies', to='evaluations.evaluation',
                verbose_name='Évaluation',
            ),
        ),
        migrations.AlterField(
            model_name='copie', name='agent',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='copies', to=settings.AUTH_USER_MODEL,
                verbose_name='Agent',
            ),
        ),
        migrations.AlterField(
            model_name='copie', name='correcteur',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='copiesCorrigees', to=settings.AUTH_USER_MODEL,
                verbose_name='Correcteur',
            ),
        ),
        migrations.AlterField(
            model_name='copie', name='noteFinale',
            field=models.DecimalField(
                blank=True, decimal_places=2, max_digits=5, null=True,
                help_text="Fixée par l'évaluateur à la validation (RG16).",
                verbose_name='Note finale (/100)',
            ),
        ),

        # =====================================================================
        # 2. AvisCorrection
        # =====================================================================
        migrations.CreateModel(
            name='AvisCorrection',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('commentaire', models.TextField(verbose_name='Commentaire')),
                ('date', models.DateTimeField(auto_now_add=True, verbose_name='Date')),
                ('approbateur', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='avisDonnes', to=settings.AUTH_USER_MODEL,
                    verbose_name='Approbateur')),
                ('copie', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='avis', to='evaluations.copie',
                    verbose_name='Copie')),
            ],
            options={
                'verbose_name': 'Avis sur une correction',
                'verbose_name_plural': 'Avis sur les corrections',
                'db_table': 'evaluations_avis_correction',
                'ordering': ['-date'],
            },
        ),
        migrations.AddIndex(
            model_name='aviscorrection',
            index=models.Index(fields=['copie'], name='idx_avis_copie'),
        ),

        # R8, R10 et reprise des motifs de rejet
        migrations.RunPython(convertir_copies, rien_a_defaire),

        migrations.RemoveField(model_name='copie', name='session_status'),
        migrations.RemoveField(model_name='copie', name='approved_by'),
        migrations.RemoveField(model_name='copie', name='approved_at'),
        migrations.RemoveField(model_name='copie', name='rejection_reason'),
        migrations.AlterModelOptions(
            name='copie',
            options={
                'ordering': ['-dateDebut'],
                'verbose_name': 'Copie',
                'verbose_name_plural': 'Copies',
            },
        ),
        # RG18 — l'unicité devient inconditionnelle.
        migrations.AddConstraint(
            model_name='copie',
            constraint=models.UniqueConstraint(
                fields=('evaluation', 'agent'), name='unicite_copie_par_agent',
            ),
        ),
        migrations.AddIndex(
            model_name='copie',
            index=models.Index(fields=['agent', 'statut'], name='idx_copie_agent_statut'),
        ),
        migrations.AddIndex(
            model_name='copie',
            index=models.Index(
                fields=['evaluation', 'statut'], name='idx_copie_eval_statut',
            ),
        ),

        # =====================================================================
        # 3. Answer → Reponse
        # =====================================================================
        migrations.RemoveConstraint(
            model_name='answer', name='unique_answer_per_session_question',
        ),
        migrations.RenameModel(old_name='Answer', new_name='Reponse'),
        migrations.AlterModelTable(name='reponse', table='evaluations_reponse'),
        migrations.RenameField('reponse', 'session', 'copie'),
        migrations.RenameField('reponse', 'response', 'reponseArchive'),
        migrations.RenameField('reponse', 'updated_at', 'dateReponse'),
        migrations.AddField(
            model_name='reponse', name='propositions',
            field=models.ManyToManyField(
                blank=True, related_name='reponses', to='evaluations.proposition',
                verbose_name='Propositions choisies',
            ),
        ),
        migrations.AlterField(
            model_name='reponse', name='copie',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='reponses', to='evaluations.copie',
                verbose_name='Copie',
            ),
        ),
        migrations.AlterField(
            model_name='reponse', name='question',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='reponses', to='evaluations.question',
                verbose_name='Question',
            ),
        ),
        migrations.AlterField(
            model_name='reponse', name='reponseArchive',
            field=models.TextField(
                blank=True,
                help_text='Texte libre saisi avant le lot 4, conservé pour ne rien perdre.',
                verbose_name="Réponse d'origine (archive)",
            ),
        ),

        # R3 — rapprochement du texte libre et des propositions
        migrations.RunPython(convertir_reponses, rien_a_defaire),

        migrations.RemoveField(model_name='reponse', name='evaluator_score'),
        migrations.RemoveField(model_name='reponse', name='is_correct'),
        migrations.RemoveField(model_name='reponse', name='feedback'),
        migrations.RemoveField(model_name='reponse', name='corrected_by'),
        migrations.RemoveField(model_name='reponse', name='corrected_at'),
        migrations.RemoveField(model_name='reponse', name='answered_at'),
        migrations.AlterModelOptions(
            name='reponse',
            options={'verbose_name': 'Réponse', 'verbose_name_plural': 'Réponses'},
        ),
        migrations.AddConstraint(
            model_name='reponse',
            constraint=models.UniqueConstraint(
                fields=('copie', 'question'), name='unicite_reponse_par_question',
            ),
        ),
    ]
