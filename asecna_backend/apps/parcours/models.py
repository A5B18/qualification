"""
Application « parcours » — suivi du parcours de l'agent.

LOT 1 : cette application rassemble le code qui vivait auparavant dans
`probation`, `mentoring` et `training`. Les noms de modèles et de champs sont
volontairement **inchangés** à ce stade : leur mise en conformité avec le
diagramme de classes (PeriodeEssai, Mentorat, Formation, Qualification,
PieceDossier) relève du lot 2, pour ne pas anticiper.

Les seules modifications du lot 1 sont celles qu'impose le déplacement :
  - les clés étrangères pointent vers comptes.Utilisateur ;
  - `ProfilAgent` perd `unit` et `hire_date`, remontés sur Utilisateur
    (RG13 et attribut dateRecrutement du diagramme), et devient le modèle
    transitoire `ProfilAgent` qui conserve les données restantes jusqu'au lot 2.
"""

from __future__ import annotations

import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


# =============================================================================
# Profil de parcours — modèle transitoire (à dissoudre au lot 2)
# =============================================================================

class StatutAgent(models.TextChoices):
    """
    Statut de parcours hérité de l'existant.

    RG14 impose que l'étape du parcours se **déduise des données** (période
    d'essai, mentorat, qualification) et ne soit jamais portée par un rôle.
    Ce champ stocké est donc appelé à disparaître au lot 2, lorsque les modèles
    PeriodeEssai, Mentorat et Qualification permettront de calculer l'étape.
    Il est conservé ici pour ne pas perdre les valeurs déjà saisies.
    """

    NOUVEAU = 'NEW', _('Nouveau')
    ESSAI = 'PROBATION', _("En période d'essai")
    MENTORAT = 'MENTORED', _('En mentorat')
    FORMATION = 'TRAINEE', _('En formation')
    QUALIFIE = 'QUALIFIED', _('Qualifié')
    SUSPENDU = 'SUSPENDED', _('Suspendu')
    RETRAITE = 'RETIRED', _('Retraité')


class ProfilAgent(models.Model):
    """
    Reliquat de l'ancien `accounts.ProfilAgent`.

    MODÈLE TRANSITOIRE — hors diagramme de classes. Il ne conserve que les
    données qui n'ont pas encore de place dans la conception :
      - `statut` → sera calculé (RG14, lot 2) ;
      - `dateQualification` → deviendra Qualification.dateObtention (lot 2) ;
      - `specialite` → hors spécification, décision en attente ;
      - `notes` → hors spécification.
    `unite` et `dateRecrutement` ont été remontés sur comptes.Utilisateur.
    """

    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profilAgent',
        verbose_name=_('Utilisateur'),
    )
    statut = models.CharField(
        max_length=20,
        choices=StatutAgent.choices,
        default=StatutAgent.NOUVEAU,
        verbose_name=_('Statut de parcours'),
    )
    dateQualification = models.DateField(
        null=True, blank=True, verbose_name=_('Date de qualification'),
    )
    specialite = models.ForeignKey(
        'parcours.Specialty',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='agents', verbose_name=_('Spécialité'),
    )
    notes = models.TextField(blank=True, verbose_name=_('Notes internes'))
    dateCreation = models.DateTimeField(auto_now_add=True)
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_profil_agent'
        verbose_name = _('Profil de parcours (transitoire)')
        verbose_name_plural = _('Profils de parcours (transitoires)')

    def __str__(self) -> str:
        return f"Profil de {self.utilisateur.matricule} — {self.statut}"


# =============================================================================
# Période d'essai — conforme au lot 2 (noms actuels conservés en lot 1)
# =============================================================================

class ProbationPeriod(models.Model):
    """
    Période d'essai d'un agent.

    LOT 2 : à renommer `PeriodeEssai`, avec `nombreRenouvellements` (0 ou 1),
    `concluante`, `contratRompu`, `renouveler()` et `getDonnees()`.
    Les règles RG1, RG2, RG3 et RG7 seront finalisées à ce moment-là.
    """

    class ProbationStatus(models.TextChoices):
        IN_PROGRESS = 'IN_PROGRESS', _('En cours')
        PASSED = 'PASSED', _('Réussie')
        FAILED = 'FAILED', _('Échouée')
        EXTENDED = 'EXTENDED', _('Prolongée')
        ABANDONED = 'ABANDONED', _('Abandonnée')

    #: RG5 — seuil de réussite. Centralisé au lot 4 dans une constante unique.
    PASSING_SCORE = 70

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='probation_periods', verbose_name=_('Agent'),
    )
    attempt_number = models.PositiveSmallIntegerField(
        verbose_name=_('Numéro de tentative'),
        help_text=_('1 pour la première tentative, 2 pour la deuxième et dernière'),
    )
    start_date = models.DateField(verbose_name=_('Date de début'))
    end_date = models.DateField(verbose_name=_('Date de fin prévue'))
    actual_end_date = models.DateField(null=True, blank=True, verbose_name=_('Date de fin réelle'))
    probation_status = models.CharField(
        max_length=20, choices=ProbationStatus.choices,
        default=ProbationStatus.IN_PROGRESS, verbose_name=_('Statut'),
    )
    score = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name=_('Note (/100)'),
    )
    unit_chief_comment = models.TextField(blank=True, verbose_name=_("Avis chef d'unité"))
    mentor_comment = models.TextField(blank=True, verbose_name=_('Avis mentor'))
    evaluated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='probation_evaluations', verbose_name=_('Évalué par'),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_periode_essai'
        verbose_name = _("Période d'essai")
        verbose_name_plural = _("Périodes d'essai")
        ordering = ['agent', 'attempt_number']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(attempt_number__in=[1, 2]),
                name='essai_deux_tentatives_max',
            ),
            models.UniqueConstraint(
                fields=['agent', 'attempt_number'], name='unicite_tentative_par_agent',
            ),
        ]
        indexes = [
            models.Index(fields=['agent', 'probation_status'], name='idx_essai_statut'),
        ]

    def clean(self):
        super().clean()

        if self.attempt_number == 2:
            premiere = ProbationPeriod.objects.filter(
                agent=self.agent, attempt_number=1,
            ).exclude(pk=self.pk).first()
            if not premiere:
                raise ValidationError(
                    _("Impossible de créer une 2ᵉ tentative sans 1ʳᵉ tentative enregistrée.")
                )
            if premiere.probation_status == self.ProbationStatus.IN_PROGRESS:
                raise ValidationError(
                    _("La 1ʳᵉ tentative est encore en cours. Finalisez-la d'abord.")
                )
            if premiere.probation_status == self.ProbationStatus.PASSED:
                raise ValidationError(
                    _("La 1ʳᵉ tentative a été réussie : une 2ᵉ n'est pas nécessaire.")
                )

        if self.start_date and self.end_date:
            duree = (self.end_date - self.start_date).days
            if not (80 <= duree <= 100):
                raise ValidationError(
                    _("La durée de la période d'essai (%(n)d jours) doit être "
                      "d'environ 3 mois (80 à 100 jours).") % {'n': duree}
                )

        if self.probation_status == self.ProbationStatus.PASSED:
            if self.score is None:
                raise ValidationError(
                    _("Une note est obligatoire pour déclarer la période concluante.")
                )
            if self.score < self.PASSING_SCORE:
                raise ValidationError(
                    _("Note insuffisante (%(s)s/100) : minimum %(m)s/100.")
                    % {'s': self.score, 'm': self.PASSING_SCORE}
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_last_attempt(self) -> bool:
        return self.attempt_number == 2

    @property
    def is_renewable(self) -> bool:
        return (
            self.attempt_number == 1
            and self.probation_status == self.ProbationStatus.FAILED
            and not ProbationPeriod.objects.filter(agent=self.agent, attempt_number=2).exists()
        )

    @property
    def score_passed(self) -> bool:
        return self.score is not None and self.score >= self.PASSING_SCORE

    @property
    def evaluation_due_date(self) -> datetime.date:
        """RG3 — l'évaluation d'essai a lieu 2 semaines avant la fin."""
        return self.end_date - datetime.timedelta(days=14)

    @property
    def evaluation_is_due(self) -> bool:
        return (
            self.probation_status == self.ProbationStatus.IN_PROGRESS
            and datetime.date.today() >= self.evaluation_due_date
        )

    @property
    def days_until_evaluation(self) -> int:
        return (self.evaluation_due_date - datetime.date.today()).days

    def __str__(self) -> str:
        note = f" — {self.score}/100" if self.score is not None else ""
        return (
            f"Essai #{self.attempt_number} de {self.agent} — "
            f"{self.start_date} → {self.end_date} [{self.probation_status}]{note}"
        )


# =============================================================================
# Mentorat — conforme au lot 2 (noms actuels conservés en lot 1)
# =============================================================================

class MentoringRecord(models.Model):
    """
    Fiche de mentorat.

    LOT 2 : à renommer `Mentorat`, avec `mentore`, `note`, `appreciation`,
    `reussi`, `getDetails()`, `enregistrerEvaluation()`, `calculerResultat()`.
    RG8 (essai concluant préalable) sera ajoutée au lot 2.
    """

    class MentoringStatus(models.TextChoices):
        DRAFT = 'DRAFT', _('Brouillon')
        SUBMITTED = 'SUBMITTED', _("Soumise au chef d'unité")
        APPROVED = 'APPROVED', _('Approuvée')
        REJECTED = 'REJECTED', _('Rejetée')
        COMPLETED = 'COMPLETED', _('Terminée')

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='mentorats_comme_mentore', verbose_name=_('Agent mentoré'),
    )
    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='mentorats_comme_mentor', verbose_name=_('Mentor'),
    )
    unit_chief = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='mentorats_comme_chef', verbose_name=_("Chef d'unité signataire"),
    )
    start_date = models.DateField(verbose_name=_('Date de début'))
    end_date = models.DateField(null=True, blank=True, verbose_name=_('Date de fin'))
    objectives = models.TextField(verbose_name=_('Objectifs de mentorat'))
    mentor_observations = models.TextField(blank=True, verbose_name=_('Observations du mentor'))
    mentor_opinion = models.TextField(blank=True, verbose_name=_('Avis final du mentor'))
    unit_chief_opinion = models.TextField(blank=True, verbose_name=_("Avis du chef d'unité"))
    mentoring_status = models.CharField(
        max_length=20, choices=MentoringStatus.choices,
        default=MentoringStatus.DRAFT, verbose_name=_('Statut'),
    )
    submitted_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Soumise le'))
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Approuvée le'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_mentorat'
        verbose_name = _('Fiche de mentorat')
        verbose_name_plural = _('Fiches de mentorat')
        ordering = ['-created_at']
        constraints = [
            # RG19 — un seul mentor à la fois : une seule fiche active par agent.
            models.UniqueConstraint(
                fields=['agent'],
                condition=models.Q(mentoring_status__in=['DRAFT', 'SUBMITTED']),
                name='unicite_mentorat_actif_par_agent',
            ),
        ]
        indexes = [
            models.Index(fields=['agent', 'mentoring_status'], name='idx_mentorat_statut'),
            models.Index(fields=['mentor'], name='idx_mentorat_mentor'),
        ]

    def clean(self):
        super().clean()
        if self.mentor and self.agent_id == self.mentor_id:
            raise ValidationError(_("Un agent ne peut pas être son propre mentor."))

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def submit(self, chefUnite):
        from django.utils import timezone
        if self.mentoring_status != self.MentoringStatus.DRAFT:
            raise ValidationError(_("Seules les fiches en brouillon peuvent être soumises."))
        self.unit_chief = chefUnite
        self.mentoring_status = self.MentoringStatus.SUBMITTED
        self.submitted_at = timezone.now()
        self.save()

    def approve(self, avis: str = ''):
        from django.utils import timezone
        if self.mentoring_status != self.MentoringStatus.SUBMITTED:
            raise ValidationError(_("Seules les fiches soumises peuvent être approuvées."))
        self.unit_chief_opinion = avis
        self.mentoring_status = self.MentoringStatus.APPROVED
        self.approved_at = timezone.now()
        self.save()

    def reject(self, avis: str = ''):
        if self.mentoring_status != self.MentoringStatus.SUBMITTED:
            raise ValidationError(_("Seules les fiches soumises peuvent être rejetées."))
        self.unit_chief_opinion = avis
        self.mentoring_status = self.MentoringStatus.REJECTED
        self.save()

    def __str__(self) -> str:
        return f"Mentorat {self.agent} par {self.mentor} [{self.mentoring_status}]"


# =============================================================================
# Formations, stages et maintien — conformes au lot 2
# =============================================================================

class Specialty(models.Model):
    """
    Spécialité technique.

    Hors spécification : conservée en attendant votre décision (AUDIT.md §5).
    """

    code = models.CharField(max_length=20, unique=True, verbose_name=_('Code'))
    name = models.CharField(max_length=100, verbose_name=_('Nom'))
    description = models.TextField(blank=True, verbose_name=_('Description'))
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'parcours_specialite'
        verbose_name = _('Spécialité')
        verbose_name_plural = _('Spécialités')
        ordering = ['code']

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"


class Training(models.Model):
    """
    Catalogue de formations.

    LOT 2 : `Training` et `Internship` fusionneront en `Formation`
    (type, intitule, dateDebut, dateFin, resultat, agent).
    """

    class TrainingType(models.TextChoices):
        QUALIFYING = 'QUALIFYING', _('Qualifiante (EAMAC)')
        NON_QUALIFYING = 'NON_QUALIFYING', _('Non qualifiante')
        ELEARNING = 'ELEARNING', _('E-learning')
        WORKSHOP = 'WORKSHOP', _('Atelier')

    specialty = models.ForeignKey(
        Specialty, on_delete=models.SET_NULL, null=True,
        related_name='trainings', verbose_name=_('Spécialité'),
    )
    title = models.CharField(max_length=200, verbose_name=_('Intitulé'))
    training_type = models.CharField(
        max_length=20, choices=TrainingType.choices, verbose_name=_('Type'),
    )
    description = models.TextField(blank=True, verbose_name=_('Description'))
    duration_days = models.PositiveIntegerField(default=0, verbose_name=_('Durée (jours)'))
    passing_score = models.PositiveSmallIntegerField(
        default=70, verbose_name=_('Note de réussite'),
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'parcours_formation'
        verbose_name = _('Formation')
        verbose_name_plural = _('Formations')

    def __str__(self) -> str:
        return f"{self.title} [{self.training_type}]"


class Internship(models.Model):
    """Stage pratique d'un agent (fusionne avec Training au lot 2)."""

    class InternshipType(models.TextChoices):
        QUALIFYING = 'QUALIFYING', _('Qualifiant')
        NON_QUALIFYING = 'NON_QUALIFYING', _('Non qualifiant')

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='stages', verbose_name=_('Agent'),
    )
    training = models.ForeignKey(
        Training, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='internships',
    )
    internship_type = models.CharField(max_length=20, choices=InternshipType.choices)
    location = models.CharField(max_length=100, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_passed = models.BooleanField(null=True, blank=True)
    report = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'parcours_stage'
        verbose_name = _('Stage')
        verbose_name_plural = _('Stages')

    def __str__(self) -> str:
        return f"Stage {self.internship_type} de {self.agent} ({self.start_date})"


class QualificationMaintenance(models.Model):
    """
    Contrôle de maintien de qualification.

    LOT 2 : le calcul de l'échéance (RG20 : +2 ans, alerte à 3 mois) sera porté
    par `Qualification.calculerEcheanceMaintien()`.
    """

    class MaintenanceStatus(models.TextChoices):
        PENDING = 'PENDING', _('En attente')
        PASSED = 'PASSED', _('Réussi')
        FAILED = 'FAILED', _('Échoué')
        WAIVED = 'WAIVED', _("Dispensé (décision chef d'unité)")

    #: RG5 — seuil de réussite. Centralisé au lot 4.
    MAINTENANCE_SCORE = 70

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='maintiens', verbose_name=_('Agent'),
    )
    training = models.ForeignKey(
        Training, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='maintenances', verbose_name=_('Formation de maintien'),
    )
    due_date = models.DateField(verbose_name=_("Date d'échéance"))
    score = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, verbose_name=_('Note (/100)'),
    )
    maintenance_status = models.CharField(
        max_length=20, choices=MaintenanceStatus.choices,
        default=MaintenanceStatus.PENDING, verbose_name=_('Statut'),
    )
    evaluated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='maintiens_evalues', verbose_name=_('Évalué par'),
    )
    evaluated_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_maintien_qualification'
        verbose_name = _('Maintien de qualification')
        verbose_name_plural = _('Maintiens de qualification')
        ordering = ['-due_date']
        indexes = [
            models.Index(fields=['agent', 'maintenance_status'], name='idx_maintien_statut'),
            models.Index(fields=['due_date'], name='idx_maintien_echeance'),
        ]

    @property
    def score_passed(self) -> bool:
        return self.score is not None and self.score >= self.MAINTENANCE_SCORE

    def finalize(self, evaluateur, note: float, notes: str = ''):
        """Enregistre le résultat du contrôle de maintien."""
        from django.utils import timezone

        self.score = note
        self.evaluated_by = evaluateur
        self.evaluated_at = timezone.now()
        self.notes = notes
        self.maintenance_status = (
            self.MaintenanceStatus.PASSED if note >= self.MAINTENANCE_SCORE
            else self.MaintenanceStatus.FAILED
        )
        self._repercuter_statut_agent()
        self.save()

    def _repercuter_statut_agent(self):
        """Met à jour le profil transitoire de l'agent (sera revu au lot 2)."""
        profil = getattr(self.agent, 'profilAgent', None)
        if profil is None:
            return
        if self.maintenance_status == self.MaintenanceStatus.PASSED:
            if profil.statut == StatutAgent.SUSPENDU:
                profil.statut = StatutAgent.QUALIFIE
                profil.save(update_fields=['statut'])
        else:
            profil.statut = StatutAgent.SUSPENDU
            profil.save(update_fields=['statut'])

    def __str__(self) -> str:
        note = f' — {self.score}/100' if self.score is not None else ''
        return f'Maintien {self.agent} (échéance {self.due_date}){note} [{self.maintenance_status}]'
