"""
Lot 6 — production et validation des documents.

Renommage : `Report` → `Document`, avec les noms du diagramme de classes.

Transformations de données :
  - `report_type` devient un `TypeDocument` ; « bilan périodique », qui
    n'existe pas dans la conception, devient un bordereau d'envoi ;
  - chaque document est rattaché à sa **source** (période d'essai, mentorat
    ou formation), que l'existant ne portait pas : elle est retrouvée à
    partir de l'agent ;
  - le titre, le corps et les avis rédigés à la main sont archivés dans
    `archiveOrigine` : la conception produit désormais le contenu à partir
    de la source.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def appliquer_contraintes(schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


#: Les trois types de la conception. « ASSESSMENT » n'en fait pas partie.
CORRESPONDANCE_TYPE = {
    'PROBATION': 'rapportPeriodeEssai',
    'MENTORING': 'rapportMentorat',
    'ASSESSMENT': 'bordereauEnvoi',
}

CORRESPONDANCE_STATUT = {
    'DRAFT': 'enAttente',
    'SUBMITTED': 'enAttente',
    'APPROVED': 'valide',
    'REJECTED': 'rejete',
}


def convertir_documents(apps, schema_editor):
    """Rattache chaque document à sa source et archive le contenu rédigé."""
    Document = apps.get_model('documents', 'Document')
    PeriodeEssai = apps.get_model('parcours', 'PeriodeEssai')
    Mentorat = apps.get_model('parcours', 'Mentorat')
    Formation = apps.get_model('parcours', 'Formation')

    sans_source, requalifies = [], []

    for document in Document.objects.order_by('pk'):
        ancien_type = document.type
        document.type = CORRESPONDANCE_TYPE.get(ancien_type, 'bordereauEnvoi')
        document.statut = CORRESPONDANCE_STATUT.get(document.statut, 'enAttente')

        if ancien_type == 'ASSESSMENT':
            requalifies.append(document.pk)

        # Le contenu rédigé à la main est conservé tel quel.
        document.archiveOrigine = {
            'type_origine': ancien_type,
            'titre': document.title,
            'contenu': document.content,
            'conclusion': document.conclusion,
            'avisApprobateur': document.approver_opinion,
            'avisChefUnite': document.unit_chief_opinion,
        }

        # La source n'existait pas : on la retrouve à partir de l'agent.
        agent_id = document.agent_id
        if document.type == 'rapportPeriodeEssai':
            source = PeriodeEssai.objects.filter(agent_id=agent_id).order_by('-dateDebut').first()
            document.periodeEssai_id = source.pk if source else None
        elif document.type == 'rapportMentorat':
            source = Mentorat.objects.filter(mentore_id=agent_id).order_by('-dateDebut').first()
            document.mentorat_id = source.pk if source else None
        else:
            source = Formation.objects.filter(agent_id=agent_id).order_by('-dateDebut').first()
            document.formation_id = source.pk if source else None

        if source is None:
            sans_source.append((document.pk, document.type))
            continue

        # Un rejet exige un motif : l'avis de l'approbateur en tient lieu.
        if document.statut == 'rejete' and not (document.motifRejet or '').strip():
            document.motifRejet = (
                document.approver_opinion
                or document.unit_chief_opinion
                or "Motif non renseigné avant le lot 6."
            )

        document.approbateur_id = document.approver_id or document.unit_chief_id
        document.producteur_id = document.created_by_id
        document.dateDecision = document.approved_at
        document.save()

    if requalifies:
        print(f"\n  {len(requalifies)} « bilan périodique » converti(s) en bordereau "
              f"d'envoi : ce type n'existe pas dans la conception "
              f"(documents {', '.join(str(i) for i in requalifies)}).")
    if sans_source:
        print('  Documents sans source retrouvable, supprimés :')
        for identifiant, type_document in sans_source:
            print(f'    #{identifiant} ({type_document})')
        Document.objects.filter(pk__in=[i for i, _ in sans_source]).delete()

    appliquer_contraintes(schema_editor)


def rien_a_defaire(apps, schema_editor):
    """Les champs d'origine ayant disparu, il n'y a rien à restaurer."""


class Migration(migrations.Migration):

    dependencies = [
        ('documents', '0001_initial'),
        ('parcours', '0004_lot5_suppression_catalogue'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveIndex(model_name='report', name='idx_report_agent_type'),
        migrations.RemoveIndex(model_name='report', name='idx_report_status'),
        migrations.RenameModel(old_name='Report', new_name='Document'),
        migrations.AlterModelTable(name='document', table='documents_document'),
        migrations.RenameField('document', 'report_type', 'type'),
        migrations.RenameField('document', 'report_status', 'statut'),
        migrations.RenameField('document', 'created_at', 'dateGeneration'),
        migrations.RenameField('document', 'file', 'fichier'),
        migrations.RenameField('document', 'updated_at', 'dateModification'),

        migrations.AddField(
            model_name='document', name='motifRejet',
            field=models.TextField(
                blank=True, default='',
                help_text='Obligatoire pour rejeter un document (figure D7).',
                verbose_name='Motif du rejet',
            ),
        ),
        migrations.AddField(
            model_name='document', name='archiveOrigine',
            field=models.JSONField(
                blank=True, null=True,
                help_text="Titre, corps et avis rédigés avant le lot 6, conservés : "
                          "la conception produit désormais le contenu à partir de "
                          "la source du document.",
                verbose_name="Contenu d'origine",
            ),
        ),
        migrations.AddField(
            model_name='document', name='dateDecision',
            field=models.DateTimeField(
                blank=True, null=True, verbose_name='Date de la décision',
            ),
        ),
        migrations.AddField(
            model_name='document', name='periodeEssai',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                related_name='documents', to='parcours.periodeessai',
                verbose_name="Période d'essai",
            ),
        ),
        migrations.AddField(
            model_name='document', name='mentorat',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                related_name='documents', to='parcours.mentorat',
                verbose_name='Mentorat',
            ),
        ),
        migrations.AddField(
            model_name='document', name='formation',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                related_name='documents', to='parcours.formation',
                verbose_name='Formation',
            ),
        ),
        migrations.AddField(
            model_name='document', name='approbateur',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='documentsApprouves', to=settings.AUTH_USER_MODEL,
                verbose_name='Approbateur',
            ),
        ),
        migrations.AddField(
            model_name='document', name='producteur',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='documentsProduits', to=settings.AUTH_USER_MODEL,
                verbose_name='Produit par',
            ),
        ),
        migrations.AlterField(
            model_name='document', name='type',
            field=models.CharField(
                choices=[
                    ('rapportPeriodeEssai', "Rapport de période d'essai"),
                    ('bordereauEnvoi', "Bordereau d'envoi"),
                    ('rapportMentorat', 'Rapport de mentorat'),
                ], max_length=25, verbose_name='Type',
            ),
        ),
        migrations.AlterField(
            model_name='document', name='statut',
            field=models.CharField(
                choices=[
                    ('enAttente', 'En attente'),
                    ('valide', 'Validé'),
                    ('rejete', 'Rejeté'),
                ], default='enAttente', max_length=15, verbose_name='Statut',
            ),
        ),
        migrations.AlterField(
            model_name='document', name='fichier',
            field=models.FileField(
                blank=True, null=True, upload_to='documents/%Y/%m/',
                verbose_name='Fichier PDF',
            ),
        ),

        # Rattachement à la source et archivage du contenu rédigé
        migrations.RunPython(convertir_documents, rien_a_defaire),

        migrations.RemoveField(model_name='document', name='agent'),
        migrations.RemoveField(model_name='document', name='created_by'),
        migrations.RemoveField(model_name='document', name='approver'),
        migrations.RemoveField(model_name='document', name='unit_chief'),
        migrations.RemoveField(model_name='document', name='title'),
        migrations.RemoveField(model_name='document', name='content'),
        migrations.RemoveField(model_name='document', name='conclusion'),
        migrations.RemoveField(model_name='document', name='approver_opinion'),
        migrations.RemoveField(model_name='document', name='unit_chief_opinion'),
        migrations.RemoveField(model_name='document', name='submitted_at'),
        migrations.RemoveField(model_name='document', name='approved_at'),

        migrations.AlterModelOptions(
            name='document',
            options={
                'ordering': ['-dateGeneration'],
                'verbose_name': 'Document',
                'verbose_name_plural': 'Documents',
            },
        ),
        migrations.AddIndex(
            model_name='document',
            index=models.Index(fields=['type', 'statut'], name='idx_document_type_statut'),
        ),
        migrations.AddConstraint(
            model_name='document',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(periodeEssai__isnull=False, mentorat__isnull=True,
                             formation__isnull=True)
                    | models.Q(periodeEssai__isnull=True, mentorat__isnull=False,
                               formation__isnull=True)
                    | models.Q(periodeEssai__isnull=True, mentorat__isnull=True,
                               formation__isnull=False)
                ),
                name='document_une_seule_source',
            ),
        ),
        migrations.AddConstraint(
            model_name='document',
            constraint=models.CheckConstraint(
                condition=(~models.Q(statut='rejete') | ~models.Q(motifRejet='')),
                name='document_rejet_avec_motif',
            ),
        ),
    ]
