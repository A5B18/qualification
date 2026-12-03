"""
Lot 7 — carnet ARCEP conforme à la conception.

Renommages : `ARCEPBook` → `CarnetARCEP`, `ARCEPEntry` → `ElementCarnet`,
avec les noms d'attributs du diagramme de classes.

Suppression de `ARCEPSignature` (risque R5 de l'audit) : la conception ne
connaît pas la signature périodique, mais une **validation d'ensemble** du
carnet (attributs `valide`, `dateValidation`, `chefUnite`).

Transformation des données :
  - la signature la plus récente de chaque carnet devient sa validation ;
  - RG10 — si des éléments ont été consignés **après** la période couverte
    par cette signature, le carnet repasse « non validé » : c'est exactement
    la règle « tout ajout relance la validation » (figure D8) ;
  - toutes les signatures sont conservées dans `archiveSignatures`, afin que
    l'historique des visas périodiques ne soit pas perdu.
"""

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


def appliquer_contraintes(schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


def tronquer_natures(apps, schema_editor):
    """`activity` était un texte libre ; `nature` est bornée à 120 caractères."""
    ElementCarnet = apps.get_model('carnet', 'ElementCarnet')
    trop_longues = []
    for element in ElementCarnet.objects.order_by('pk'):
        if len(element.nature or '') > 120:
            trop_longues.append(element.pk)
            # Le texte intégral reste lisible : il est reporté en tête de la
            # description, rien n'est perdu.
            element.description = (
                f"{element.nature}\n\n{element.description or ''}".strip()
            )
            element.nature = element.nature[:117] + '...'
            element.save(update_fields=['nature', 'description'])
    if trop_longues:
        print(f"\n  {len(trop_longues)} nature(s) raccourcie(s) à 120 caractères ; "
              f"le texte intégral a été reporté dans la description "
              f"(éléments {trop_longues}).")
    appliquer_contraintes(schema_editor)


def convertir_signatures(apps, schema_editor):
    """
    Signature périodique la plus récente → validation du carnet (RG10).

    Toutes les signatures sont archivées dans `archiveSignatures`.
    """
    CarnetARCEP = apps.get_model('carnet', 'CarnetARCEP')
    ElementCarnet = apps.get_model('carnet', 'ElementCarnet')
    ARCEPSignature = apps.get_model('carnet', 'ARCEPSignature')

    valides, relances, sans_visa = [], [], 0

    for carnet in CarnetARCEP.objects.order_by('pk'):
        signatures = list(
            ARCEPSignature.objects.filter(book=carnet)
            .order_by('period_end', 'signed_at', 'pk')
        )
        if not signatures:
            sans_visa += 1
            continue

        carnet.archiveSignatures = [
            {
                'debutPeriode': s.period_start.isoformat(),
                'finPeriode': s.period_end.isoformat(),
                'commentaire': s.comment,
                'chefUnite': s.unit_chief_id,
                'signeLe': s.signed_at.isoformat() if s.signed_at else None,
            }
            for s in signatures
        ]

        derniere = signatures[-1]
        # RG10 — un élément consigné après le dernier visa relance la validation.
        ajouts_posterieurs = (
            ElementCarnet.objects
            .filter(carnet=carnet, date__gt=derniere.period_end)
            .order_by().exists()
        )
        if ajouts_posterieurs:
            carnet.valide = False
            carnet.dateValidation = None
            carnet.chefUnite = None
            relances.append(carnet.pk)
        else:
            carnet.valide = True
            carnet.dateValidation = derniere.signed_at
            carnet.chefUnite_id = derniere.unit_chief_id
            valides.append(carnet.pk)

        carnet.save(update_fields=[
            'valide', 'dateValidation', 'chefUnite', 'archiveSignatures',
        ])

    print(f"\n  Carnets validés depuis leur dernier visa : {len(valides)} "
          f"{valides or ''}")
    print(f"  Carnets repassés « non validé » (éléments consignés après le "
          f"dernier visa, RG10) : {len(relances)} {relances or ''}")
    print(f"  Carnets sans aucun visa : {sans_visa}")
    print("  Toutes les signatures périodiques sont conservées dans "
          "« archiveSignatures » : la conception ne retient qu'une validation "
          "d'ensemble (risque R5 de l'audit).")
    appliquer_contraintes(schema_editor)


def revenir_signatures(apps, schema_editor):
    """Retour arrière : recrée une signature à partir de l'archive."""
    CarnetARCEP = apps.get_model('carnet', 'CarnetARCEP')
    ARCEPSignature = apps.get_model('carnet', 'ARCEPSignature')
    for carnet in CarnetARCEP.objects.order_by('pk'):
        for visa in (carnet.archiveSignatures or []):
            ARCEPSignature.objects.get_or_create(
                book=carnet,
                period_start=visa['debutPeriode'],
                period_end=visa['finPeriode'],
                defaults={
                    'comment': visa.get('commentaire') or '',
                    'unit_chief_id': visa.get('chefUnite'),
                },
            )
    appliquer_contraintes(schema_editor)


class Migration(migrations.Migration):

    dependencies = [
        ('carnet', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # ── Les options d'abord : le `Meta.ordering` historique désigne des
        #    champs que les opérations suivantes renomment. ─────────────────
        migrations.AlterModelOptions(
            name='arcepbook',
            options={'ordering': ['agent__matricule']},
        ),
        migrations.AlterModelOptions(
            name='arcepentry',
            options={'ordering': ['-id']},
        ),

        # ── Renommage des modèles ───────────────────────────────────────────
        migrations.RenameModel(old_name='ARCEPBook', new_name='CarnetARCEP'),
        migrations.RenameModel(old_name='ARCEPEntry', new_name='ElementCarnet'),

        # ── Renommage des attributs : noms du diagramme de classes ──────────
        migrations.RenameField(
            model_name='carnetarcep', old_name='opened_at', new_name='dateOuverture',
        ),
        migrations.RenameField(
            model_name='carnetarcep', old_name='is_active', new_name='actif',
        ),
        migrations.RenameField(
            model_name='elementcarnet', old_name='book', new_name='carnet',
        ),
        migrations.RenameField(
            model_name='elementcarnet', old_name='entry_date', new_name='date',
        ),
        migrations.RenameField(
            model_name='elementcarnet', old_name='activity', new_name='nature',
        ),
        migrations.RenameField(
            model_name='elementcarnet', old_name='notes', new_name='description',
        ),
        migrations.RenameField(
            model_name='elementcarnet', old_name='duration_hours', new_name='dureeHeures',
        ),
        migrations.RenameField(
            model_name='elementcarnet', old_name='created_at', new_name='dateCreation',
        ),
        migrations.RenameField(
            model_name='elementcarnet', old_name='updated_at', new_name='dateModification',
        ),

        # ── Nouveaux attributs de la validation (diagramme de classes) ──────
        migrations.AddField(
            model_name='carnetarcep',
            name='valide',
            field=models.BooleanField(
                default=False,
                help_text="Repasse à faux dès qu'un élément est ajouté (RG10).",
                verbose_name='Validé',
            ),
        ),
        migrations.AddField(
            model_name='carnetarcep',
            name='dateValidation',
            field=models.DateTimeField(blank=True, null=True,
                                       verbose_name='Date de validation'),
        ),
        migrations.AddField(
            model_name='carnetarcep',
            name='chefUnite',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='carnetsValides',
                to=settings.AUTH_USER_MODEL,
                verbose_name="Chef d'unité",
            ),
        ),
        migrations.AddField(
            model_name='carnetarcep',
            name='archiveSignatures',
            field=models.JSONField(
                blank=True, null=True,
                help_text="Signatures périodiques d'avant le lot 7, conservées : "
                          "la conception ne retient qu'une validation d'ensemble.",
                verbose_name='Signatures antérieures (archive)',
            ),
        ),
        migrations.AddField(
            model_name='carnetarcep',
            name='dateModification',
            field=models.DateTimeField(auto_now=True),
        ),

        # ── Reprise des données ─────────────────────────────────────────────
        migrations.RunPython(convertir_signatures, revenir_signatures),

        # ── Suppression de la signature périodique (risque R5) ──────────────
        migrations.RemoveConstraint(
            model_name='arcepsignature',
            name='unique_arcep_signature_period',
        ),
        migrations.RemoveField(model_name='arcepsignature', name='book'),
        migrations.RemoveField(model_name='arcepsignature', name='unit_chief'),
        migrations.DeleteModel(name='ARCEPSignature'),

        # ── Types et contraintes définitifs ─────────────────────────────────
        migrations.AlterField(
            model_name='carnetarcep',
            name='agent',
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='carnetARCEP',
                to=settings.AUTH_USER_MODEL,
                verbose_name='Agent',
            ),
        ),
        migrations.AlterField(
            model_name='carnetarcep',
            name='dateOuverture',
            field=models.DateField(
                default=django.utils.timezone.localdate,
                verbose_name="Date d'ouverture",
            ),
        ),
        migrations.AlterField(
            model_name='carnetarcep',
            name='actif',
            field=models.BooleanField(
                default=True,
                help_text="Hors conception : marque un carnet clos (agent parti). "
                          "La conception ne connaît que l'état « validé ».",
                verbose_name='Carnet actif',
            ),
        ),
        migrations.AlterField(
            model_name='elementcarnet',
            name='carnet',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='elements',
                to='carnet.carnetarcep',
                verbose_name='Carnet',
            ),
        ),
        migrations.AlterField(
            model_name='elementcarnet',
            name='description',
            field=models.TextField(verbose_name='Description'),
        ),
        migrations.AlterField(
            model_name='elementcarnet',
            name='dureeHeures',
            field=models.DecimalField(decimal_places=1, default=0, max_digits=4,
                                      verbose_name='Durée (heures)'),
        ),
        migrations.RunPython(tronquer_natures, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='elementcarnet',
            name='nature',
            field=models.CharField(
                max_length=120,
                help_text="Nature de l'activité consignée.",
                verbose_name='Nature',
            ),
        ),

        # ── Table, options et index définitifs ──────────────────────────────
        migrations.AlterModelTable(name='carnetarcep', table='carnet_carnet_arcep'),
        migrations.AlterModelTable(name='elementcarnet', table='carnet_element'),
        migrations.AlterModelOptions(
            name='carnetarcep',
            options={
                'ordering': ['agent__matricule'],
                'verbose_name': 'Carnet ARCEP',
                'verbose_name_plural': 'Carnets ARCEP',
            },
        ),
        migrations.AlterModelOptions(
            name='elementcarnet',
            options={
                'ordering': ['-date', '-id'],
                'verbose_name': 'Élément du carnet',
                'verbose_name_plural': 'Éléments du carnet',
            },
        ),
        migrations.AddIndex(
            model_name='elementcarnet',
            index=models.Index(fields=['carnet', 'date'],
                               name='idx_element_carnet_date'),
        ),
    ]
