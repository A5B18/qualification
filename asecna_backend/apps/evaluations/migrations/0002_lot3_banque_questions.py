"""
Lot 3 — banque de questions, propositions et évaluations.

Renommages (tables et données conservées) :
  Exam → Evaluation, et les champs des deux modèles prennent les noms du
  diagramme de classes.

Créations : `Proposition`, et les attributs `version` (RG11) et
`type` (TypeEvaluation).

Transformation de données (risque R2 de l'audit) :
  le `JSONField options` et le texte `correct_answer` de chaque question
  deviennent des lignes `Proposition`. Les questions non convertibles — celles
  sans options, c'est-à-dire les anciennes questions ouvertes — sont
  désactivées, archivées dans `archiveOrigine`, et listées en fin de migration
  pour être reprises à la main.
"""

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def appliquer_contraintes(schema_editor):
    """PostgreSQL refuse un ALTER TABLE tant qu'il reste des déclencheurs en attente."""
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


#: Anciennes valeurs de QuestionType → les trois parties de RG4.
CORRESPONDANCE_TYPE_QUESTION = {
    'GENERAL': 'generalites',
    'TECHNICAL': 'technique',
    'UNIT_SPECIFIC': 'unite',
}


def convertir_questions(apps, schema_editor):
    """
    R2 — éclate `options` et `correct_answer` en lignes `Proposition`.

    Les données d'origine sont systématiquement archivées, qu'elles aient pu
    être converties ou non.
    """
    Question = apps.get_model('evaluations', 'Question')
    Proposition = apps.get_model('evaluations', 'Proposition')

    non_convertibles = []

    for question in Question.objects.order_by('pk'):
        options = question.options or []
        attendue = (question.correct_answer or '').strip()

        # Archive systématique : rien n'est perdu.
        question.archiveOrigine = {
            'options': options,
            'correct_answer': question.correct_answer,
            'question_kind': question.question_kind,
            'training_id': question.training_id,
        }
        question.type = CORRESPONDANCE_TYPE_QUESTION.get(
            question.type, 'generalites',
        )

        if len(options) >= 2:
            for texte in options:
                Proposition.objects.create(
                    question=question,
                    texte=texte,
                    estCorrecte=(texte.strip() == attendue),
                )
            # Si la réponse attendue ne figure dans aucune option, la question
            # n'est pas corrigeable automatiquement : on la signale.
            if not any(str(o).strip() == attendue for o in options):
                non_convertibles.append(
                    (question.pk, question.enonce[:60],
                     'réponse attendue absente des propositions')
                )
        else:
            # Ancienne question ouverte : aucune proposition ne peut en être
            # tirée. Elle sort de la banque active (RG11 : seules les questions
            # actives sont tirées).
            question.active = False
            non_convertibles.append(
                (question.pk, question.enonce[:60], 'aucune proposition à reprendre')
            )

        question.save(update_fields=['archiveOrigine', 'type', 'active'])

    if non_convertibles:
        print('\n  Questions à reprendre à la main (R2) :')
        for identifiant, enonce, motif in non_convertibles:
            print(f'    #{identifiant} — {motif} — « {enonce} »')

    appliquer_contraintes(schema_editor)


def convertir_evaluations(apps, schema_editor):
    """
    Donne un type (TypeEvaluation) et un créneau horaire à chaque évaluation.

    Les évaluations d'avant le lot 3 n'avaient pas d'heures d'ouverture et de
    fermeture : on les reconstitue à partir de la date de création et de la
    durée indicative, ce qui les place dans le passé — elles sont donc closes
    au sens de RG23, ce qui correspond à leur état réel.
    """
    import datetime

    Evaluation = apps.get_model('evaluations', 'Evaluation')

    for evaluation in Evaluation.objects.order_by('pk'):
        intitule = (evaluation.intitule or '').lower()
        if 'essai' in intitule:
            evaluation.type = 'essai'
        elif 'maintien' in intitule:
            evaluation.type = 'maintien'
        elif 'mentorat' in intitule:
            evaluation.type = 'mentorat'
        else:
            evaluation.type = 'qualification'

        if evaluation.dateHeureDebut is None:
            evaluation.dateHeureDebut = evaluation.dateCreation
        if evaluation.dateHeureFin is None:
            evaluation.dateHeureFin = evaluation.dateHeureDebut + datetime.timedelta(
                minutes=evaluation.dureeMinutes or 60,
            )
        evaluation.statutHerite = evaluation.exam_status or ''
        evaluation.nombreQuestions = evaluation.questions.count()
        evaluation.save(update_fields=[
            'type', 'dateHeureDebut', 'dateHeureFin',
            'statutHerite', 'nombreQuestions',
        ])

    appliquer_contraintes(schema_editor)


def rien_a_defaire(apps, schema_editor):
    """Les champs d'origine ayant disparu, il n'y a rien à restaurer."""


class Migration(migrations.Migration):

    dependencies = [
        ('evaluations', '0001_initial'),
        ('parcours', '0003_lot2_libelles'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # =====================================================================
        # 1. Question — noms du diagramme de classes
        # =====================================================================
        migrations.RemoveIndex(model_name='question', name='idx_question_lookup'),
        migrations.RenameField('question', 'text', 'enonce'),
        migrations.RenameField('question', 'question_type', 'type'),
        migrations.RenameField('question', 'difficulty', 'difficulte'),
        migrations.RenameField('question', 'is_active', 'active'),
        migrations.RenameField('question', 'created_by', 'concepteur'),
        migrations.RenameField('question', 'created_at', 'dateCreation'),
        migrations.AddField(
            model_name='question', name='version',
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="Incrémentée à chaque modification d'une question déjà utilisée (RG11).",
                verbose_name='Version',
            ),
        ),
        migrations.AddField(
            model_name='question', name='archiveOrigine',
            field=models.JSONField(
                blank=True, null=True,
                help_text="Options et réponse attendue d'avant le lot 3, conservées "
                          "pour les questions non convertibles en propositions.",
                verbose_name="Données d'origine",
            ),
        ),
        migrations.AlterField(
            model_name='question', name='type',
            field=models.CharField(
                choices=[
                    ('generalites', 'Généralités ASECNA'),
                    ('technique', 'Connaissances techniques'),
                    ('unite', "Unité d'affectation"),
                ], max_length=20, verbose_name='Type',
            ),
        ),
        migrations.AlterField(
            model_name='question', name='difficulte',
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text='De 1 (facile) à 5 (très difficile).',
                validators=[
                    django.core.validators.MinValueValidator(1),
                    django.core.validators.MaxValueValidator(5),
                ],
                verbose_name='Difficulté',
            ),
        ),
        migrations.AlterField(
            model_name='question', name='active',
            field=models.BooleanField(
                default=True,
                help_text='Seules les questions actives sont tirées dans une évaluation.',
                verbose_name='Active',
            ),
        ),
        migrations.AlterField(
            model_name='question', name='concepteur',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='questionsRedigees', to=settings.AUTH_USER_MODEL,
                verbose_name='Rédigée par',
            ),
        ),
        migrations.AlterField(
            model_name='question', name='points',
            field=models.PositiveSmallIntegerField(
                default=1, help_text='Barème de la question. Hors diagramme de classes.',
                verbose_name='Points',
            ),
        ),
        migrations.AlterModelOptions(
            name='question',
            options={
                'ordering': ['-dateCreation'],
                'verbose_name': 'Question',
                'verbose_name_plural': 'Questions',
            },
        ),

        # =====================================================================
        # 2. Proposition
        # =====================================================================
        migrations.CreateModel(
            name='Proposition',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('texte', models.TextField(verbose_name='Texte')),
                ('estCorrecte', models.BooleanField(default=False, verbose_name='Correcte')),
                ('question', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='propositions', to='evaluations.question',
                    verbose_name='Question')),
            ],
            options={
                'verbose_name': 'Proposition',
                'verbose_name_plural': 'Propositions',
                'db_table': 'evaluations_proposition',
                'ordering': ['id'],
            },
        ),
        migrations.AddIndex(
            model_name='proposition',
            index=models.Index(fields=['question'], name='idx_proposition_question'),
        ),

        # R2 — conversion des options en propositions
        migrations.RunPython(convertir_questions, rien_a_defaire),

        migrations.RemoveField(model_name='question', name='question_kind'),
        migrations.RemoveField(model_name='question', name='correct_answer'),
        migrations.RemoveField(model_name='question', name='options'),
        migrations.RemoveField(model_name='question', name='training'),
        migrations.AddIndex(
            model_name='question',
            index=models.Index(
                fields=['type', 'difficulte', 'active'], name='idx_question_tirage',
            ),
        ),

        # =====================================================================
        # 3. Exam → Evaluation
        # =====================================================================
        migrations.RenameModel(old_name='Exam', new_name='Evaluation'),
        migrations.AlterModelTable(name='evaluation', table='evaluations_evaluation'),
        migrations.RenameField('evaluation', 'title', 'intitule'),
        migrations.RenameField('evaluation', 'created_by', 'concepteur'),
        migrations.RenameField('evaluation', 'start_datetime', 'dateHeureDebut'),
        migrations.RenameField('evaluation', 'end_datetime', 'dateHeureFin'),
        migrations.RenameField('evaluation', 'duration_minutes', 'dureeMinutes'),
        migrations.RenameField('evaluation', 'created_at', 'dateCreation'),
        migrations.AddField(
            model_name='evaluation', name='type',
            field=models.CharField(
                default='qualification',
                choices=[
                    ('essai', "Évaluation de fin de période d'essai"),
                    ('mentorat', 'Évaluation de mentorat'),
                    ('qualification', 'Évaluation de qualification'),
                    ('maintien', 'Évaluation de maintien'),
                ], max_length=20, verbose_name='Type',
            ),
        ),
        migrations.AddField(
            model_name='evaluation', name='nombreQuestions',
            field=models.PositiveSmallIntegerField(
                default=0, verbose_name='Nombre de questions',
            ),
        ),
        migrations.AddField(
            model_name='evaluation', name='statutHerite',
            field=models.CharField(
                blank=True, max_length=20,
                help_text="Valeur héritée (brouillon, publié, clos). Purement "
                          "informative : RG23 ne dépend que des heures d'ouverture "
                          "et de fermeture.",
                verbose_name='Ancien statut (archive)',
            ),
        ),
        migrations.AlterField(
            model_name='evaluation', name='intitule',
            field=models.CharField(blank=True, max_length=200, verbose_name='Intitulé'),
        ),
        migrations.AlterField(
            model_name='evaluation', name='dureeMinutes',
            field=models.PositiveIntegerField(
                default=60, verbose_name='Durée indicative (minutes)',
            ),
        ),
        migrations.AlterField(
            model_name='evaluation', name='questions',
            field=models.ManyToManyField(
                blank=True, related_name='evaluations', to='evaluations.question',
                verbose_name='Questions',
            ),
        ),

        # Type, créneau horaire et nombre de questions
        migrations.RunPython(convertir_evaluations, rien_a_defaire),

        migrations.AlterField(
            model_name='evaluation', name='dateHeureDebut',
            field=models.DateTimeField(verbose_name='Ouverture'),
        ),
        migrations.AlterField(
            model_name='evaluation', name='dateHeureFin',
            field=models.DateTimeField(verbose_name='Fermeture'),
        ),
        migrations.AlterField(
            model_name='evaluation', name='concepteur',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='evaluationsConcues', to=settings.AUTH_USER_MODEL,
                verbose_name='Concepteur',
            ),
        ),
        migrations.RemoveField(model_name='evaluation', name='training'),
        # RG5 — le seuil de réussite est désormais une constante unique.
        migrations.RemoveField(model_name='evaluation', name='passing_score'),
        migrations.RemoveField(model_name='evaluation', name='exam_status'),
        migrations.AlterModelOptions(
            name='evaluation',
            options={
                'ordering': ['-dateHeureDebut'],
                'verbose_name': 'Évaluation',
                'verbose_name_plural': 'Évaluations',
            },
        ),
        migrations.AddConstraint(
            model_name='evaluation',
            constraint=models.CheckConstraint(
                condition=models.Q(dateHeureFin__gt=models.F('dateHeureDebut')),
                name='evaluation_fin_apres_debut',
            ),
        ),
        migrations.AddIndex(
            model_name='evaluation',
            index=models.Index(fields=['type'], name='idx_evaluation_type'),
        ),
        migrations.AddIndex(
            model_name='evaluation',
            index=models.Index(
                fields=['dateHeureDebut', 'dateHeureFin'], name='idx_evaluation_creneau',
            ),
        ),

        # =====================================================================
        # 4. Réponses — nom de relation inverse
        # =====================================================================
        migrations.AlterField(
            model_name='answer', name='question',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='reponses', to='evaluations.question',
            ),
        ),
    ]
