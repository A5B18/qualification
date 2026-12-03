"""
Lot 2 — mise en conformité du module « parcours » avec le diagramme de classes.

Renommages (les tables et les données sont conservées) :
  Specialty         → Specialite
  Training          → CatalogueFormation   (transitoire, hors spécification)
  ProbationPeriod   → PeriodeEssai
  MentoringRecord   → Mentorat

Créations : Formation, Qualification, PieceDossier.

Transformations de données :
  R1 — les périodes d'essai en deux lignes (tentatives 1 et 2) sont fusionnées
       en une seule ligne portant `nombreRenouvellements` (RG2) ;
  R4 — `Internship` et `QualificationMaintenance` deviennent des `Formation`
       rattachées à un agent ;
  R7 — `ProfilAgent.statut` devient une archive : l'étape du parcours se
       déduit désormais des données (RG14).
"""

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import core.validators


def appliquer_contraintes(schema_editor):
    """
    Force l'application des contraintes différées.

    PostgreSQL refuse un ALTER TABLE tant qu'il reste des événements de
    déclencheurs en attente sur la table, ce qui arrive lorsqu'une migration
    de données précède une modification de schéma dans la même transaction.
    """
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


# =============================================================================
# R1 — Fusion des périodes d'essai
# =============================================================================

def fusionner_periodes_essai(apps, schema_editor):
    """
    Deux tentatives (`attempt_number` 1 et 2) deviennent une seule période
    avec `nombreRenouvellements = 1` (RG2).

    La ligne de la 1ʳᵉ tentative survit et porte la date de début ; sa date de
    fin est recalculée par RG1 (début + 3 mois × (1 + renouvellements)).
    Le résultat, la note et les avis proviennent de la dernière tentative ; les
    avis de la première sont conservés en préfixe pour ne rien perdre.
    """
    from core.validators import ajouter_mois

    PeriodeEssai = apps.get_model('parcours', 'PeriodeEssai')

    CONCLUANTE = {'PASSED': True, 'FAILED': False}

    agents = PeriodeEssai.objects.order_by().values_list('agent_id', flat=True).distinct()
    for agent_id in agents:
        tentatives = list(
            PeriodeEssai.objects.filter(agent_id=agent_id).order_by('attempt_number')
        )
        survivante = tentatives[0]
        derniere = tentatives[-1]

        survivante.nombreRenouvellements = len(tentatives) - 1
        survivante.concluante = CONCLUANTE.get(derniere.probation_status)
        survivante.contratRompu = derniere.probation_status == 'ABANDONED'
        survivante.note = derniere.note if derniere.note is not None else survivante.note
        survivante.dateFinReelle = derniere.dateFinReelle
        if derniere.evaluePar_id:
            survivante.evaluePar_id = derniere.evaluePar_id

        # On conserve les avis des deux tentatives.
        if len(tentatives) > 1:
            avis_chef = [t.avisChefUnite for t in tentatives if t.avisChefUnite]
            avis_mentor = [t.avisMentor for t in tentatives if t.avisMentor]
            survivante.avisChefUnite = '\n---\n'.join(avis_chef)
            survivante.avisMentor = '\n---\n'.join(avis_mentor)

        # RG1 + RG2 — la date de fin se recalcule depuis la date de début.
        survivante.dateFin = ajouter_mois(
            survivante.dateDebut, 3 * (1 + survivante.nombreRenouvellements),
        )
        survivante.save()

        # Les tentatives suivantes disparaissent : leur contenu a été repris.
        for doublon in tentatives[1:]:
            doublon.delete()

    appliquer_contraintes(schema_editor)


def defusionner_periodes_essai(apps, schema_editor):
    """Retour en arrière : impossible de recréer les tentatives supprimées."""
    raise RuntimeError(
        "La fusion des périodes d'essai n'est pas réversible : "
        "restaurez la sauvegarde sauvegardes/asecna_qip_avant_lot2_*.sql."
    )


# =============================================================================
# Mentorats
# =============================================================================

def convertir_mentorats(apps, schema_editor):
    """
    Clôture les mentorats dont le circuit d'approbation était terminé, pour
    que RG19 (un seul mentorat en cours) parte d'un état cohérent.

    `note` et `reussi` restent vides : l'existant n'évaluait le mentorat que
    par du texte libre, il n'y a aucune note à reprendre (risque R9).
    """
    from django.utils import timezone

    Mentorat = apps.get_model('parcours', 'Mentorat')

    STATUTS_TERMINES = ('APPROVED', 'COMPLETED', 'REJECTED')
    for mentorat in Mentorat.objects.order_by().filter(mentoring_status__in=STATUTS_TERMINES):
        if mentorat.dateFin is None:
            mentorat.dateFin = (
                mentorat.approved_at.date() if mentorat.approved_at
                else timezone.localdate()
            )
            mentorat.save(update_fields=['dateFin'])

    appliquer_contraintes(schema_editor)


def rien_a_defaire(apps, schema_editor):
    """Les champs d'origine ayant disparu, il n'y a rien à restaurer."""


# =============================================================================
# R4 — Formations et qualifications
# =============================================================================

def construire_formations_et_qualifications(apps, schema_editor):
    """
    Crée les `Formation` de la conception à partir de l'existant :
      - chaque `Internship` devient une formation rattachée à son agent ;
      - chaque `QualificationMaintenance` devient une formation de type
        « maintien » ;
      - chaque `ProfilAgent.dateQualification` donne une `Qualification`
        (RG20 : échéance à +2 ans, ou date du dernier maintien prévu).

    Le catalogue (`CatalogueFormation`) est conservé tel quel : il reste
    référencé par les cours et les évaluations jusqu'aux lots 3 à 5.
    """
    from core.validators import ajouter_annees

    Internship = apps.get_model('parcours', 'Internship')
    Maintenance = apps.get_model('parcours', 'QualificationMaintenance')
    Formation = apps.get_model('parcours', 'Formation')
    Qualification = apps.get_model('parcours', 'Qualification')
    ProfilAgent = apps.get_model('parcours', 'ProfilAgent')

    TYPE_STAGE = {
        'QUALIFYING': 'stageQualifiant',
        'NON_QUALIFYING': 'stageNonQualifiant',
    }

    # ── Les stages ──────────────────────────────────────────────────────────
    for stage in Internship.objects.order_by().select_related('training').all():
        catalogue = stage.training
        Formation.objects.create(
            agent_id=stage.agent_id,
            type=TYPE_STAGE.get(stage.internship_type, 'stageNonQualifiant'),
            intitule=(catalogue.title if catalogue else 'Stage'),
            dateDebut=stage.start_date,
            dateFin=stage.end_date,
            resultat=stage.is_passed,
            lieu=stage.location or '',
            compteRendu=stage.report or '',
            specialite_id=(catalogue.specialty_id if catalogue else None),
        )

    # ── Les contrôles de maintien ───────────────────────────────────────────
    for maintien in Maintenance.objects.order_by().select_related('training').all():
        catalogue = maintien.training
        Formation.objects.create(
            agent_id=maintien.agent_id,
            type='maintien',
            intitule=(catalogue.title if catalogue else 'Maintien de qualification'),
            dateDebut=maintien.due_date,
            dateFin=(maintien.evaluated_at.date() if maintien.evaluated_at else None),
            resultat=(
                True if maintien.maintenance_status == 'PASSED'
                else False if maintien.maintenance_status == 'FAILED'
                else None
            ),
            compteRendu=maintien.notes or '',
            specialite_id=(catalogue.specialty_id if catalogue else None),
        )

    # ── Les qualifications ──────────────────────────────────────────────────
    for profil in ProfilAgent.objects.order_by().exclude(dateQualification=None):
        agent_id = profil.utilisateur_id
        obtention = profil.dateQualification

        # On rattache la qualification à un stage qualifiant réussi s'il existe,
        # sinon on crée la formation correspondante.
        formation = (
            Formation.objects
            .filter(agent_id=agent_id, type='stageQualifiant', resultat=True)
            .exclude(qualification__isnull=False)
            .order_by('dateDebut')
            .first()
        )
        if formation is None:
            formation = Formation.objects.create(
                agent_id=agent_id,
                type='stageQualifiant',
                intitule='Qualification EAMAC',
                dateDebut=obtention,
                dateFin=obtention,
                resultat=True,
                compteRendu="Formation reconstituée à partir de la date de "
                            "qualification enregistrée avant le lot 2.",
            )

        # RG20 — échéance à +2 ans, ou échéance de maintien déjà planifiée.
        dernier_maintien = (
            Maintenance.objects.filter(agent_id=agent_id)
            .order_by('-due_date').first()
        )
        echeance = (
            dernier_maintien.due_date if dernier_maintien
            else ajouter_annees(obtention, 2)
        )
        Qualification.objects.create(
            formation=formation,
            dateObtention=obtention,
            dateEcheanceMaintien=echeance,
        )

    appliquer_contraintes(schema_editor)


def archiver_statuts(apps, schema_editor):
    """
    R7 — `ProfilAgent.statut` devient une archive.

    RG14 impose que l'étape du parcours se déduise des données. La valeur
    saisie est conservée telle quelle dans `statutArchive` ; elle n'est plus
    lue par l'application.
    """
    # Le renommage du champ a déjà déplacé les valeurs : rien à transformer.


class Migration(migrations.Migration):

    dependencies = [
        ('parcours', '0001_initial'),
        ('cours', '0001_initial'),
        ('evaluations', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # =====================================================================
        # 1. Specialty → Specialite
        # =====================================================================
        migrations.RenameModel(old_name='Specialty', new_name='Specialite'),
        migrations.RenameField(model_name='specialite', old_name='name', new_name='libelle'),
        migrations.RenameField(model_name='specialite', old_name='is_active', new_name='active'),
        migrations.AlterField(
            model_name='specialite', name='libelle',
            field=models.CharField(max_length=100, verbose_name='Libellé'),
        ),
        migrations.AlterField(
            model_name='specialite', name='active',
            field=models.BooleanField(default=True, verbose_name='Active'),
        ),
        migrations.AlterModelTable(name='specialite', table='parcours_specialite'),

        # =====================================================================
        # 2. Training → CatalogueFormation (transitoire)
        # =====================================================================
        migrations.RenameModel(old_name='Training', new_name='CatalogueFormation'),
        migrations.AlterModelTable(
            name='catalogueformation', table='parcours_catalogue_formation',
        ),
        migrations.AlterField(
            model_name='catalogueformation', name='specialty',
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='catalogue', to='parcours.specialite',
                verbose_name='Spécialité',
            ),
        ),
        migrations.AlterModelOptions(
            name='catalogueformation',
            options={
                'ordering': ['title'],
                'verbose_name': 'Formation au catalogue (transitoire)',
                'verbose_name_plural': 'Formations au catalogue (transitoires)',
            },
        ),

        # =====================================================================
        # 3. ProbationPeriod → PeriodeEssai (RG1, RG2, RG7)
        # =====================================================================
        migrations.RemoveIndex(model_name='probationperiod', name='idx_essai_statut'),
        migrations.RemoveConstraint(
            model_name='probationperiod', name='essai_deux_tentatives_max',
        ),
        migrations.RemoveConstraint(
            model_name='probationperiod', name='unicite_tentative_par_agent',
        ),
        migrations.RenameModel(old_name='ProbationPeriod', new_name='PeriodeEssai'),
        migrations.RenameField('periodeessai', 'start_date', 'dateDebut'),
        migrations.RenameField('periodeessai', 'end_date', 'dateFin'),
        migrations.RenameField('periodeessai', 'actual_end_date', 'dateFinReelle'),
        migrations.RenameField('periodeessai', 'score', 'note'),
        migrations.RenameField('periodeessai', 'unit_chief_comment', 'avisChefUnite'),
        migrations.RenameField('periodeessai', 'mentor_comment', 'avisMentor'),
        migrations.RenameField('periodeessai', 'evaluated_by', 'evaluePar'),
        migrations.RenameField('periodeessai', 'created_at', 'dateCreation'),
        migrations.RenameField('periodeessai', 'updated_at', 'dateModification'),
        migrations.AddField(
            model_name='periodeessai', name='nombreRenouvellements',
            field=models.PositiveSmallIntegerField(
                default=0,
                validators=[
                    django.core.validators.MinValueValidator(0),
                    django.core.validators.MaxValueValidator(1),
                ],
                verbose_name='Nombre de renouvellements',
            ),
        ),
        migrations.AddField(
            model_name='periodeessai', name='concluante',
            field=models.BooleanField(
                blank=True, null=True,
                help_text="Non renseigné tant que la période n'est pas évaluée.",
                verbose_name='Concluante',
            ),
        ),
        migrations.AddField(
            model_name='periodeessai', name='contratRompu',
            field=models.BooleanField(
                default=False,
                help_text="RG7 — rupture à l'initiative de l'agent pendant l'essai.",
                verbose_name='Contrat rompu',
            ),
        ),
        migrations.AlterField(
            model_name='periodeessai', name='agent',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='periodesEssai', to=settings.AUTH_USER_MODEL,
                verbose_name='Agent',
            ),
        ),
        migrations.AlterField(
            model_name='periodeessai', name='evaluePar',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='periodesEssaiEvaluees', to=settings.AUTH_USER_MODEL,
                verbose_name='Évaluée par',
            ),
        ),
        migrations.AlterField(
            model_name='periodeessai', name='dateFin',
            field=models.DateField(
                help_text='Calculée automatiquement : début + 3 mois (RG1).',
                verbose_name='Date de fin',
            ),
        ),

        # R1 — fusion des tentatives en une seule période
        migrations.RunPython(fusionner_periodes_essai, defusionner_periodes_essai),

        migrations.AlterModelOptions(
            name='periodeessai',
            options={
                'ordering': ['-dateDebut'],
                'verbose_name': "Période d'essai",
                'verbose_name_plural': "Périodes d'essai",
            },
        ),
        migrations.RemoveField(model_name='periodeessai', name='attempt_number'),
        migrations.RemoveField(model_name='periodeessai', name='probation_status'),
        migrations.AddConstraint(
            model_name='periodeessai',
            constraint=models.CheckConstraint(
                condition=models.Q(('nombreRenouvellements__lte', 1)),
                name='essai_un_renouvellement_maximum',
            ),
        ),
        migrations.AddIndex(
            model_name='periodeessai',
            index=models.Index(fields=['agent'], name='idx_essai_agent'),
        ),
        migrations.AddIndex(
            model_name='periodeessai',
            index=models.Index(fields=['dateFin'], name='idx_essai_fin'),
        ),

        # =====================================================================
        # 4. MentoringRecord → Mentorat (RG5, RG8, RG19)
        # =====================================================================
        migrations.RemoveIndex(model_name='mentoringrecord', name='idx_mentorat_statut'),
        migrations.RemoveIndex(model_name='mentoringrecord', name='idx_mentorat_mentor'),
        migrations.RemoveConstraint(
            model_name='mentoringrecord', name='unicite_mentorat_actif_par_agent',
        ),
        migrations.RenameModel(old_name='MentoringRecord', new_name='Mentorat'),
        migrations.RenameField('mentorat', 'agent', 'mentore'),
        migrations.RenameField('mentorat', 'start_date', 'dateDebut'),
        migrations.RenameField('mentorat', 'end_date', 'dateFin'),
        migrations.RenameField('mentorat', 'objectives', 'objectifs'),
        migrations.RenameField('mentorat', 'mentor_observations', 'observations'),
        migrations.RenameField('mentorat', 'mentor_opinion', 'appreciation'),
        migrations.RenameField('mentorat', 'unit_chief', 'chefUnite'),
        migrations.RenameField('mentorat', 'created_at', 'dateCreation'),
        migrations.RenameField('mentorat', 'updated_at', 'dateModification'),
        migrations.AddField(
            model_name='mentorat', name='note',
            field=models.DecimalField(
                blank=True, decimal_places=2, max_digits=5, null=True,
                validators=[
                    django.core.validators.MinValueValidator(0),
                    django.core.validators.MaxValueValidator(100),
                ],
                verbose_name='Note (/100)',
            ),
        ),
        migrations.AddField(
            model_name='mentorat', name='reussi',
            field=models.BooleanField(
                blank=True, null=True,
                help_text='Calculé : la note atteint-elle 70/100 ? (RG5)',
                verbose_name='Réussi',
            ),
        ),

        migrations.AlterModelOptions(
            name='mentorat',
            options={
                'ordering': ['-dateDebut'],
                'verbose_name': 'Mentorat',
                'verbose_name_plural': 'Mentorats',
            },
        ),

        migrations.RunPython(convertir_mentorats, rien_a_defaire),

        migrations.RemoveField(model_name='mentorat', name='unit_chief_opinion'),
        migrations.RemoveField(model_name='mentorat', name='mentoring_status'),
        migrations.RemoveField(model_name='mentorat', name='submitted_at'),
        migrations.RemoveField(model_name='mentorat', name='approved_at'),
        migrations.AlterField(
            model_name='mentorat', name='mentore',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='mentorats', to=settings.AUTH_USER_MODEL,
                verbose_name='Agent mentoré',
            ),
        ),
        migrations.AlterField(
            model_name='mentorat', name='mentor',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='mentoratsEncadres', to=settings.AUTH_USER_MODEL,
                verbose_name='Mentor',
            ),
        ),
        migrations.AlterField(
            model_name='mentorat', name='chefUnite',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='mentoratsSuivis', to=settings.AUTH_USER_MODEL,
                verbose_name="Chef d'unité",
            ),
        ),
        migrations.AlterField(
            model_name='mentorat', name='dateFin',
            field=models.DateField(
                blank=True, null=True,
                help_text='Vide tant que le mentorat est en cours (RG19).',
                verbose_name='Date de fin',
            ),
        ),
        migrations.AddConstraint(
            model_name='mentorat',
            constraint=models.UniqueConstraint(
                condition=models.Q(('dateFin__isnull', True)),
                fields=('mentore',), name='unicite_mentorat_en_cours',
            ),
        ),
        migrations.AddIndex(
            model_name='mentorat',
            index=models.Index(fields=['mentore'], name='idx_mentorat_mentore'),
        ),
        migrations.AddIndex(
            model_name='mentorat',
            index=models.Index(fields=['mentor'], name='idx_mentorat_mentor'),
        ),

        # =====================================================================
        # 5. Nouveaux modèles : Formation, Qualification, PieceDossier
        # =====================================================================
        migrations.CreateModel(
            name='Formation',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('type', models.CharField(
                    choices=[
                        ('prequalification', 'Formation de pré-qualification'),
                        ('stageQualifiant', 'Stage qualifiant'),
                        ('stageNonQualifiant', 'Stage non qualifiant'),
                        ('maintien', 'Formation de maintien'),
                    ], max_length=25, verbose_name='Type')),
                ('intitule', models.CharField(max_length=200, verbose_name='Intitulé')),
                ('dateDebut', models.DateField(verbose_name='Date de début')),
                ('dateFin', models.DateField(blank=True, null=True, verbose_name='Date de fin')),
                ('resultat', models.BooleanField(
                    blank=True, null=True,
                    help_text='Admis ou non admis ; vide tant que la formation est en cours.',
                    verbose_name='Résultat')),
                ('lieu', models.CharField(blank=True, max_length=100, verbose_name='Lieu')),
                ('compteRendu', models.TextField(blank=True, verbose_name='Compte rendu')),
                ('dateCreation', models.DateTimeField(auto_now_add=True)),
                ('dateModification', models.DateTimeField(auto_now=True)),
                ('agent', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='formations', to=settings.AUTH_USER_MODEL,
                    verbose_name='Agent')),
                ('specialite', models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name='formations', to='parcours.specialite',
                    verbose_name='Spécialité')),
            ],
            options={
                'verbose_name': 'Formation',
                'verbose_name_plural': 'Formations',
                'db_table': 'parcours_formation_agent',
                'ordering': ['-dateDebut'],
            },
        ),
        migrations.AddIndex(
            model_name='formation',
            index=models.Index(fields=['agent', 'type'], name='idx_formation_agent_type'),
        ),
        migrations.CreateModel(
            name='Qualification',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('dateObtention', models.DateField(verbose_name="Date d'obtention")),
                ('dateEcheanceMaintien', models.DateField(
                    help_text='Calculée automatiquement : obtention + 2 ans (RG20).',
                    verbose_name='Échéance de maintien')),
                ('dateCreation', models.DateTimeField(auto_now_add=True)),
                ('dateModification', models.DateTimeField(auto_now=True)),
                ('formation', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='qualification', to='parcours.formation',
                    verbose_name='Formation')),
            ],
            options={
                'verbose_name': 'Qualification',
                'verbose_name_plural': 'Qualifications',
                'db_table': 'parcours_qualification',
                'ordering': ['dateEcheanceMaintien'],
            },
        ),
        migrations.AddIndex(
            model_name='qualification',
            index=models.Index(fields=['dateEcheanceMaintien'], name='idx_qualif_echeance'),
        ),
        migrations.CreateModel(
            name='PieceDossier',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('typePiece', models.CharField(
                    choices=[
                        ('acteNaissance', 'Acte de naissance'),
                        ('diplome', 'Diplôme'),
                        ('cv', 'Curriculum vitæ'),
                        ('certificatMedical', 'Certificat médical'),
                        ('photoIdentite', "Photo d'identité"),
                        ('contrat', 'Contrat de travail'),
                        ('autre', 'Autre pièce'),
                    ], max_length=30, verbose_name='Type de pièce')),
                ('fichier', models.FileField(
                    upload_to='pieces_dossier/%Y/%m/',
                    validators=[core.validators.valider_taille_fichier],
                    verbose_name='Fichier')),
                ('dateDepot', models.DateTimeField(auto_now_add=True, verbose_name='Date de dépôt')),
                ('agent', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='piecesDossier', to=settings.AUTH_USER_MODEL,
                    verbose_name='Agent')),
            ],
            options={
                'verbose_name': 'Pièce du dossier',
                'verbose_name_plural': 'Pièces du dossier',
                'db_table': 'parcours_piece_dossier',
                'ordering': ['-dateDepot'],
            },
        ),
        migrations.AddIndex(
            model_name='piecedossier',
            index=models.Index(fields=['agent', 'typePiece'], name='idx_piece_agent_type'),
        ),

        # R4 — les stages et les maintiens deviennent des formations
        migrations.RunPython(construire_formations_et_qualifications, rien_a_defaire),

        # =====================================================================
        # 6. Suppression des modèles repris dans Formation
        # =====================================================================
        migrations.DeleteModel(name='Internship'),
        migrations.DeleteModel(name='QualificationMaintenance'),

        # =====================================================================
        # 7. ProfilAgent — R7, RG14
        # =====================================================================
        migrations.RenameField('profilagent', 'statut', 'statutArchive'),
        migrations.AlterField(
            model_name='profilagent', name='statutArchive',
            field=models.CharField(
                blank=True, max_length=20,
                help_text="Valeur héritée, non utilisée : l'étape se déduit des données (RG14).",
                verbose_name='Ancien statut (archive)',
            ),
        ),
        migrations.RunPython(archiver_statuts, rien_a_defaire),
        migrations.RemoveField(model_name='profilagent', name='dateQualification'),
        migrations.AlterField(
            model_name='profilagent', name='specialite',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='agents', to='parcours.specialite',
                verbose_name='Spécialité',
            ),
        ),

        # La table définitive de Formation libère le nom historique.
        migrations.AlterModelTable(name='formation', table='parcours_formation'),
    ]
