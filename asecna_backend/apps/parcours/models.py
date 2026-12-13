"""
Application « parcours » — suivi du parcours de l'agent.

Traduction du diagramme de classes (section 4) :
  PieceDossier  → typePiece, fichier, dateDepot ; agent (CASCADE, composition)
  PeriodeEssai  → dateDebut, dateFin, nombreRenouvellements, concluante,
                  contratRompu ; renouveler(), getDonnees()
  Mentorat      → dateDebut, dateFin, objectifs, note, appreciation, reussi ;
                  getDetails(), enregistrerEvaluation(), calculerResultat()
  Formation     → type, intitule, dateDebut, dateFin, resultat ;
                  enregistrerResultat()
  Qualification → dateObtention, dateEcheanceMaintien ;
                  calculerEcheanceMaintien(), listerParUnite()

Règles appliquées ici : RG1, RG2, RG3, RG5, RG7, RG8, RG9, RG19, RG20, RG24.
RG14 — l'étape du parcours n'est jamais stockée : elle se déduit des données
(voir services.etape_parcours).
"""

from __future__ import annotations

import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.constantes import (
    RENOUVELLEMENTS_MAX,
    est_reussi,
)
from core.parametres import valeur as parametre
from core.texte import de_
from core.validators import ajouter_annees, ajouter_mois, valider_taille_fichier


# =============================================================================
# Énumérations (section 4)
# =============================================================================

class TypeFormation(models.TextChoices):
    """Les quatre types de formation du diagramme de classes."""

    PREQUALIFICATION = 'prequalification', _('Formation de pré-qualification')
    STAGE_QUALIFIANT = 'stageQualifiant', _('Stage qualifiant')
    STAGE_NON_QUALIFIANT = 'stageNonQualifiant', _('Stage non qualifiant')
    MAINTIEN = 'maintien', _('Formation de maintien')


class TypePieceDossier(models.TextChoices):
    """
    Pièces constitutives du dossier d'un agent (UC26).

    Hors diagramme de classes, qui laisse `typePiece` libre : ces valeurs sont
    une proposition, à valider avec l'unité QIP.
    """

    ACTE_NAISSANCE = 'acteNaissance', _('Acte de naissance')
    DIPLOME = 'diplome', _('Diplôme')
    CV = 'cv', _('Curriculum vitæ')
    CERTIFICAT_MEDICAL = 'certificatMedical', _('Certificat médical')
    PHOTO_IDENTITE = 'photoIdentite', _("Photo d'identité")
    CONTRAT = 'contrat', _('Contrat de travail')
    AUTRE = 'autre', _('Autre pièce')


# =============================================================================
# PieceDossier (UC26, DS14)
# =============================================================================

class PieceDossier(models.Model):
    """
    Pièce déposée par l'agent dans son dossier (diagramme de classes).

    Composition : la pièce n'existe pas sans son agent (CASCADE).
    RG24 — le fichier déposé ne doit pas dépasser 5 Mo.
    """

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,          # composition
        related_name='piecesDossier',
        verbose_name=_('Agent'),
    )
    typePiece = models.CharField(
        max_length=30,
        choices=TypePieceDossier.choices,
        verbose_name=_('Type de pièce'),
    )
    fichier = models.FileField(
        upload_to='pieces_dossier/%Y/%m/',
        validators=[valider_taille_fichier],   # RG24
        verbose_name=_('Fichier'),
    )
    dateDepot = models.DateTimeField(auto_now_add=True, verbose_name=_('Date de dépôt'))

    class Meta:
        db_table = 'parcours_piece_dossier'
        verbose_name = _('Pièce du dossier')
        verbose_name_plural = _('Pièces du dossier')
        ordering = ['-dateDepot']
        indexes = [
            models.Index(fields=['agent', 'typePiece'], name='idx_piece_agent_type'),
        ]

    def __str__(self) -> str:
        return f"{self.get_typePiece_display()} — {self.agent.matricule}"


# =============================================================================
# PeriodeEssai (UC6, UC7, DS02)
# =============================================================================

class EtatPeriodeEssai(models.TextChoices):
    """
    États de la figure D5. L'état n'est pas stocké : il se **déduit** des
    champs `concluante`, `contratRompu` et `nombreRenouvellements`.
    """

    EN_COURS = 'enCours', _('En cours')
    CONCLUANTE = 'concluante', _('Concluante')
    NON_CONCLUANTE = 'nonConcluante', _('Non concluante')
    CONTRAT_ROMPU = 'contratRompu', _('Contrat rompu')


class PeriodeEssai(models.Model):
    """
    Période d'essai d'un agent (diagramme de classes : PeriodeEssai).

    RG1 — la période dure 3 mois : `dateFin` est calculée, jamais saisie.
    RG2 — renouvelable une seule fois, si non concluante, pour la même durée.
    RG7 — l'agent peut rompre son contrat ; une période rompue n'est plus
          renouvelable.
    """

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='periodesEssai',
        verbose_name=_('Agent'),
    )
    dateDebut = models.DateField(verbose_name=_('Date de début'))
    dateFin = models.DateField(
        verbose_name=_('Date de fin'),
        help_text=_('Calculée automatiquement : début + 3 mois (RG1).'),
    )
    nombreRenouvellements = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(RENOUVELLEMENTS_MAX)],
        verbose_name=_('Nombre de renouvellements'),
    )
    concluante = models.BooleanField(
        null=True, blank=True,
        verbose_name=_('Concluante'),
        help_text=_("Non renseigné tant que la période n'est pas évaluée."),
    )
    contratRompu = models.BooleanField(
        default=False,
        verbose_name=_('Contrat rompu'),
        help_text=_("RG7 — rupture à l'initiative de l'agent pendant l'essai."),
    )

    # ── Champs hors spécification, conservés de l'existant ──────────────────
    # Signalés dans AUDIT.md : ils portent la trace de l'évaluation de fin
    # d'essai et des avis, que le diagramme de classes ne détaille pas.
    note = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name=_('Note de fin de période (/100)'),
    )
    dateFinReelle = models.DateField(
        null=True, blank=True, verbose_name=_('Date de fin réelle'),
    )
    avisChefUnite = models.TextField(blank=True, verbose_name=_("Avis du chef d'unité"))
    avisMentor = models.TextField(blank=True, verbose_name=_('Avis du mentor'))
    evaluePar = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='periodesEssaiEvaluees', verbose_name=_('Évaluée par'),
    )

    dateCreation = models.DateTimeField(auto_now_add=True)
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_periode_essai'
        verbose_name = _("Période d'essai")
        verbose_name_plural = _("Périodes d'essai")
        ordering = ['-dateDebut']
        constraints = [
            # RG2 — au plus un renouvellement.
            models.CheckConstraint(
                condition=models.Q(nombreRenouvellements__lte=RENOUVELLEMENTS_MAX),
                name='essai_un_renouvellement_maximum',
            ),
        ]
        indexes = [
            models.Index(fields=['agent'], name='idx_essai_agent'),
            models.Index(fields=['dateFin'], name='idx_essai_fin'),
        ]

    def __str__(self) -> str:
        return (
            f"Essai {de_(self.agent.nomComplet)} — "
            f"{self.dateDebut} → {self.dateFin} [{self.get_etat_display()}]"
        )

    # ── RG1 — la durée est calculée, jamais saisie ──────────────────────────

    def save(self, *args, **kwargs):
        """
        RG1 — `dateFin` vaut toujours `dateDebut` + 3 mois, augmentée de
        3 mois par renouvellement déjà accordé (RG2).
        """
        if self.dateDebut:
            mois = (int(parametre('dureePeriodeEssaiMois'))
                    * (1 + (self.nombreRenouvellements or 0)))
            self.dateFin = ajouter_mois(self.dateDebut, mois)
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        # RG7 — une période rompue ne peut pas être déclarée concluante.
        if self.contratRompu and self.concluante:
            raise ValidationError(
                _("Une période dont le contrat a été rompu ne peut pas être concluante.")
            )

    # ── État (figure D5), déduit des champs ─────────────────────────────────

    @property
    def etat(self) -> str:
        if self.contratRompu:
            return EtatPeriodeEssai.CONTRAT_ROMPU
        if self.concluante is True:
            return EtatPeriodeEssai.CONCLUANTE
        if self.concluante is False:
            return EtatPeriodeEssai.NON_CONCLUANTE
        return EtatPeriodeEssai.EN_COURS

    def get_etat_display(self) -> str:
        return EtatPeriodeEssai(self.etat).label

    # ── RG2 — renouvellement ────────────────────────────────────────────────

    @property
    def renouvelable(self) -> bool:
        """
        RG2 — renouvelable une seule fois, si la période n'est pas concluante.
        RG7 — une période rompue n'est plus renouvelable.
        """
        return (
            not self.contratRompu
            and self.concluante is not True
            and (self.nombreRenouvellements or 0) < RENOUVELLEMENTS_MAX
        )

    def renouveler(self):
        """
        Renouvelle la période pour la même durée (RG2).

        Refuse si la période a déjà été renouvelée, si elle est concluante, ou
        si le contrat a été rompu (RG7). Retourne la nouvelle date de fin.
        """
        if self.contratRompu:
            raise ValidationError(
                _("Le contrat a été rompu : la période d'essai n'est plus renouvelable.")
            )
        if self.concluante is True:
            raise ValidationError(
                _("Une période d'essai concluante ne se renouvelle pas.")
            )
        if (self.nombreRenouvellements or 0) >= RENOUVELLEMENTS_MAX:
            raise ValidationError(
                _("La période d'essai a déjà été renouvelée une fois : "
                  "elle ne peut pas l'être à nouveau.")
            )

        self.nombreRenouvellements = (self.nombreRenouvellements or 0) + 1
        # La période repart en cours : le renouvellement remet l'évaluation à faire.
        self.concluante = None
        self.save()   # save() recalcule dateFin (RG1 + RG2)
        return self.dateFin

    def calculerNouvelleFin(self) -> datetime.date:
        """DS02 — date de fin après un renouvellement, sans l'appliquer."""
        return ajouter_mois(self.dateFin, int(parametre('dureePeriodeEssaiMois')))

    # ── RG7 — rupture du contrat ────────────────────────────────────────────

    def rompre(self):
        """RG7 — l'agent rompt son contrat pendant la période d'essai."""
        if self.concluante is True:
            raise ValidationError(
                _("Une période d'essai concluante ne peut plus être rompue.")
            )
        self.contratRompu = True
        self.concluante = None
        self.save()

    # ── Évaluation de fin de période ────────────────────────────────────────

    def enregistrerResultat(self, note, evaluateur=None, avisChefUnite='', avisMentor=''):
        """
        Clôture la période d'essai (figure D5 : [note ≥ 70/100] → Concluante).

        RG5 — le seuil de réussite est celui en vigueur : la constante du
        projet, ou la valeur réglée par l'administrateur.
        """
        if self.contratRompu:
            raise ValidationError(
                _("Le contrat a été rompu : la période d'essai ne peut plus être évaluée.")
            )
        self.note = note
        self.concluante = est_reussi(note)
        self.evaluePar = evaluateur
        self.dateFinReelle = timezone.localdate()
        if avisChefUnite:
            self.avisChefUnite = avisChefUnite
        if avisMentor:
            self.avisMentor = avisMentor
        self.save()
        return self.concluante

    # ── RG3 — l'évaluation a lieu 2 semaines avant la fin ───────────────────

    @property
    def dateEvaluationPrevue(self) -> datetime.date:
        """RG3 — date à laquelle l'évaluation de fin d'essai doit être lancée."""
        return self.dateFin - datetime.timedelta(
            days=int(parametre('delaiEvaluationEssaiJours')),
        )

    @property
    def evaluationAFaire(self) -> bool:
        """RG3 — vrai si l'on est à J-14 ou moins et que la période court encore."""
        return (
            self.etat == EtatPeriodeEssai.EN_COURS
            and timezone.localdate() >= self.dateEvaluationPrevue
        )

    @property
    def joursAvantEvaluation(self) -> int:
        """Négatif si l'évaluation est en retard."""
        return (self.dateEvaluationPrevue - timezone.localdate()).days

    # ── Opération du diagramme de classes ───────────────────────────────────

    def getDonnees(self) -> dict:
        """
        Données de la période, pour le rapport de période d'essai (DS12, lot 6).
        """
        return {
            'id': self.pk,
            'agent': self.agent.getInformations(),
            'dateDebut': self.dateDebut,
            'dateFin': self.dateFin,
            'nombreRenouvellements': self.nombreRenouvellements,
            'concluante': self.concluante,
            'contratRompu': self.contratRompu,
            'etat': self.etat,
            'note': self.note,
            'avisChefUnite': self.avisChefUnite,
            'avisMentor': self.avisMentor,
            'dateEvaluationPrevue': self.dateEvaluationPrevue,
        }

    # ── Aide aux autres règles ──────────────────────────────────────────────

    @classmethod
    def aEssaiConcluant(cls, agent) -> bool:
        """RG8 — vrai si l'agent a au moins une période d'essai concluante."""
        return cls.objects.filter(agent=agent, concluante=True).exists()


# =============================================================================
# Mentorat (UC8, UC9, DS03, DS04)
# =============================================================================

class Mentorat(models.Model):
    """
    Mentorat d'un agent par un mentor (diagramme de classes : Mentorat).

    RG8  — un mentor n'est affecté qu'après une période d'essai concluante.
    RG19 — un seul mentor à la fois : un mentorat est en cours tant que sa
           date de fin est vide ou future.
    RG5  — le mentorat est réussi à partir de 70/100.
    """

    mentore = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mentorats',
        verbose_name=_('Agent mentoré'),
    )
    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='mentoratsEncadres',
        verbose_name=_('Mentor'),
    )
    dateDebut = models.DateField(verbose_name=_('Date de début'))
    dateFin = models.DateField(
        null=True, blank=True,
        verbose_name=_('Date de fin'),
        help_text=_('Vide tant que le mentorat est en cours (RG19).'),
    )
    objectifs = models.TextField(verbose_name=_('Objectifs du mentorat'))
    note = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name=_('Note (/100)'),
    )
    appreciation = models.TextField(blank=True, verbose_name=_('Appréciation'))
    reussi = models.BooleanField(
        null=True, blank=True,
        verbose_name=_('Réussi'),
        help_text=_('Calculé : la note atteint-elle 70/100 ? (RG5)'),
    )

    # ── Champs hors spécification, conservés de l'existant ──────────────────
    observations = models.TextField(blank=True, verbose_name=_('Observations du mentor'))
    chefUnite = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='mentoratsSuivis', verbose_name=_("Chef d'unité"),
    )

    dateCreation = models.DateTimeField(auto_now_add=True)
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_mentorat'
        verbose_name = _('Mentorat')
        verbose_name_plural = _('Mentorats')
        ordering = ['-dateDebut']
        constraints = [
            # RG19 — au plus un mentorat sans date de fin par agent. Les
            # mentorats dont la date de fin est future sont contrôlés par
            # clean() et par la vue d'affectation : une contrainte de base ne
            # peut pas comparer à la date du jour.
            models.UniqueConstraint(
                fields=['mentore'],
                condition=models.Q(dateFin__isnull=True),
                name='unicite_mentorat_en_cours',
            ),
        ]
        indexes = [
            models.Index(fields=['mentore'], name='idx_mentorat_mentore'),
            models.Index(fields=['mentor'], name='idx_mentorat_mentor'),
        ]

    def __str__(self) -> str:
        return f"Mentorat {de_(self.mentore.nomComplet)} par {self.mentor.nomComplet}"

    def clean(self):
        super().clean()

        if self.mentore_id and self.mentor_id and self.mentore_id == self.mentor_id:
            raise ValidationError(_("Un agent ne peut pas être son propre mentor."))

        # RG8 — affectation refusée sans période d'essai concluante.
        if self.mentore_id and not PeriodeEssai.aEssaiConcluant(self.mentore):
            raise ValidationError(
                _("Un mentor ne peut être affecté qu'après une période d'essai "
                  "concluante.")
            )

        # RG19 — un seul mentorat en cours à la fois.
        if self.mentore_id:
            autres = Mentorat.objects.filter(mentore_id=self.mentore_id).exclude(pk=self.pk)
            if any(autre.enCours for autre in autres):
                raise ValidationError(
                    _("Cet agent a déjà un mentorat en cours : un seul mentor "
                      "à la fois.")
                )

        if self.dateFin and self.dateDebut and self.dateFin < self.dateDebut:
            raise ValidationError(
                _("La date de fin ne peut pas précéder la date de début.")
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    # ── RG19 — mentorat en cours ────────────────────────────────────────────

    @property
    def enCours(self) -> bool:
        """RG19 — un mentorat est en cours si sa date de fin est vide ou future."""
        return self.dateFin is None or self.dateFin >= timezone.localdate()

    # ── Opérations du diagramme de classes ──────────────────────────────────

    def getDetails(self) -> dict:
        """DS04 — agent, dates et objectifs du mentorat."""
        return {
            'id': self.pk,
            'mentore': self.mentore.getInformations(),
            'mentor': self.mentor.getInformations(),
            'dateDebut': self.dateDebut,
            'dateFin': self.dateFin,
            'objectifs': self.objectifs,
            'observations': self.observations,
            'note': self.note,
            'appreciation': self.appreciation,
            'reussi': self.reussi,
            'enCours': self.enCours,
        }

    def enregistrerEvaluation(self, note, appreciation: str = ''):
        """
        DS04 — le mentor saisit la note et l'appréciation, puis le résultat
        est calculé (RG5).
        """
        self.note = note
        self.appreciation = appreciation
        self.calculerResultat()
        if self.dateFin is None:
            self.dateFin = timezone.localdate()
        self.save()
        return self.reussi

    def calculerResultat(self) -> bool | None:
        """RG5 — le mentorat est réussi si la note atteint 70/100."""
        self.reussi = None if self.note is None else est_reussi(self.note)
        return self.reussi

    @classmethod
    def mentoratEnCours(cls, agent):
        """Retourne le mentorat en cours d'un agent, ou None (RG19)."""
        for mentorat in cls.objects.filter(mentore=agent).order_by('-dateDebut'):
            if mentorat.enCours:
                return mentorat
        return None


# =============================================================================
# Formation (UC10, DS05)
# =============================================================================

class Formation(models.Model):
    """
    Formation ou stage suivi par un agent (diagramme de classes : Formation).

    RG9 — le maintien de qualification s'appuie sur une formation de type
    « maintien » et une évaluation de même type.
    """

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='formations',
        verbose_name=_('Agent'),
    )
    type = models.CharField(
        max_length=25, choices=TypeFormation.choices, verbose_name=_('Type'),
    )
    intitule = models.CharField(max_length=200, verbose_name=_('Intitulé'))
    dateDebut = models.DateField(verbose_name=_('Date de début'))
    dateFin = models.DateField(null=True, blank=True, verbose_name=_('Date de fin'))
    resultat = models.BooleanField(
        null=True, blank=True,
        verbose_name=_('Résultat'),
        help_text=_('Admis ou non admis ; vide tant que la formation est en cours.'),
    )

    # ── Champs hors spécification, conservés de l'existant ──────────────────
    lieu = models.CharField(max_length=100, blank=True, verbose_name=_('Lieu'))
    compteRendu = models.TextField(blank=True, verbose_name=_('Compte rendu'))
    specialite = models.ForeignKey(
        'parcours.Specialite', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='formations', verbose_name=_('Spécialité'),
    )

    dateCreation = models.DateTimeField(auto_now_add=True)
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_formation'
        verbose_name = _('Formation')
        verbose_name_plural = _('Formations')
        ordering = ['-dateDebut']
        indexes = [
            models.Index(fields=['agent', 'type'], name='idx_formation_agent_type'),
        ]

    def __str__(self) -> str:
        return f"{self.get_type_display()} — {self.intitule} ({self.agent.nomComplet})"

    def clean(self):
        super().clean()
        if self.dateFin and self.dateDebut and self.dateFin < self.dateDebut:
            raise ValidationError(
                _("La date de fin ne peut pas précéder la date de début.")
            )

    # ── Opération du diagramme de classes ───────────────────────────────────

    def enregistrerResultat(self, resultat: bool, dateFin=None):
        """
        DS06 — enregistre le résultat de la formation et la clôture.

        Pour une formation qualifiante admise, la vue crée ensuite la
        Qualification et calcule l'échéance de maintien (RG20).
        """
        self.resultat = bool(resultat)
        self.dateFin = dateFin or self.dateFin or timezone.localdate()
        self.save()
        return self.resultat

    @property
    def estQualifiante(self) -> bool:
        """Seul un stage qualifiant ouvre droit à une qualification EAMAC."""
        return self.type == TypeFormation.STAGE_QUALIFIANT


# =============================================================================
# Qualification (UC11, UC12, DS06, DS17)
# =============================================================================

class Qualification(models.Model):
    """
    Qualification obtenue par un agent (diagramme de classes : Qualification).

    RG20 — le maintien est dû 2 ans après la dernière qualification ou le
    dernier maintien réussi ; une alerte est émise 3 mois avant l'échéance.
    """

    formation = models.OneToOneField(
        Formation,
        on_delete=models.CASCADE,
        related_name='qualification',
        verbose_name=_('Formation'),
    )
    dateObtention = models.DateField(verbose_name=_("Date d'obtention"))
    dateEcheanceMaintien = models.DateField(
        verbose_name=_("Échéance de maintien"),
        help_text=_('Calculée automatiquement : obtention + 2 ans (RG20).'),
    )

    dateCreation = models.DateTimeField(auto_now_add=True)
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_qualification'
        verbose_name = _('Qualification')
        verbose_name_plural = _('Qualifications')
        ordering = ['dateEcheanceMaintien']
        indexes = [
            models.Index(fields=['dateEcheanceMaintien'], name='idx_qualif_echeance'),
        ]

    def __str__(self) -> str:
        return (
            f"Qualification de {self.agent.matricule} du {self.dateObtention} "
            f"(maintien dû le {self.dateEcheanceMaintien})"
        )

    @property
    def agent(self):
        """L'agent se lit à travers la formation (diagramme de classes)."""
        return self.formation.agent

    # ── RG20 — échéance de maintien ─────────────────────────────────────────

    def calculerEcheanceMaintien(self, depuis=None) -> datetime.date:
        """
        RG20 — échéance = date d'obtention (ou dernier maintien réussi) + 2 ans.
        """
        reference = depuis or self.dateObtention
        self.dateEcheanceMaintien = ajouter_annees(
            reference, int(parametre('periodiciteMaintienAnnees')),
        )
        return self.dateEcheanceMaintien

    def save(self, *args, **kwargs):
        # L'échéance est toujours calculée, jamais saisie (RG20).
        if self.dateObtention and not self.dateEcheanceMaintien:
            self.calculerEcheanceMaintien()
        super().save(*args, **kwargs)

    def enregistrerMaintien(self, dateMaintien=None):
        """
        RG9/RG20 — un maintien réussi repousse l'échéance de 2 ans.
        """
        reference = dateMaintien or timezone.localdate()
        self.calculerEcheanceMaintien(depuis=reference)
        self.save(update_fields=['dateEcheanceMaintien', 'dateModification'])
        return self.dateEcheanceMaintien

    @property
    def dateDebutAlerte(self) -> datetime.date:
        """RG20 — l'alerte commence 3 mois avant l'échéance."""
        return ajouter_mois(
            self.dateEcheanceMaintien, -int(parametre('alerteMaintienMois')),
        )

    @property
    def enAlerte(self) -> bool:
        """RG20 — vrai à partir de 3 mois avant l'échéance."""
        return timezone.localdate() >= self.dateDebutAlerte

    @property
    def echue(self) -> bool:
        return timezone.localdate() > self.dateEcheanceMaintien

    @property
    def joursAvantEcheance(self) -> int:
        return (self.dateEcheanceMaintien - timezone.localdate()).days

    # ── Opération du diagramme de classes ───────────────────────────────────

    @classmethod
    def listerParUnite(cls, unite=None):
        """
        DS17 — qualifications et dates d'échéance d'une unité, triées par
        échéance la plus proche (trierParEcheance).
        """
        qs = cls.objects.select_related(
            'formation', 'formation__agent', 'formation__agent__unite',
        )
        if unite is not None:
            qs = qs.filter(formation__agent__unite=unite)
        return qs.order_by('dateEcheanceMaintien')

    @classmethod
    def echeancesProches(cls, unite=None):
        """RG20 — qualifications dont l'échéance est à moins de 3 mois."""
        limite = ajouter_mois(
            timezone.localdate(), int(parametre('alerteMaintienMois')),
        )
        return cls.listerParUnite(unite).filter(dateEcheanceMaintien__lte=limite)


# =============================================================================
# Modèles hors spécification, conservés
# =============================================================================

class Specialite(models.Model):
    """
    Spécialité technique d'un agent.

    Hors diagramme de classes : conservée en attendant votre décision
    (AUDIT.md §5, ligne 4).
    """

    code = models.CharField(max_length=20, unique=True, verbose_name=_('Code'))
    libelle = models.CharField(max_length=100, verbose_name=_('Libellé'))
    description = models.TextField(blank=True, verbose_name=_('Description'))
    active = models.BooleanField(default=True, verbose_name=_('Active'))

    class Meta:
        db_table = 'parcours_specialite'
        verbose_name = _('Spécialité')
        verbose_name_plural = _('Spécialités')
        ordering = ['code']

    def __str__(self) -> str:
        return f"{self.code} — {self.libelle}"


class ProfilAgent(models.Model):
    """
    Reliquat de l'ancien `accounts.AgentProfile`.

    MODÈLE TRANSITOIRE, hors diagramme de classes. Il ne conserve plus que ce
    qui n'a pas de place dans la conception :
      - `specialite` : hors spécification, décision en attente ;
      - `notes` : hors spécification ;
      - `statutArchive` : ancien statut saisi à la main. **Plus utilisé par
        l'application** : RG14 impose que l'étape du parcours se déduise des
        données (voir services.etape_parcours). Conservé pour ne pas perdre
        les valeurs déjà saisies.
    """

    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profilAgent',
        verbose_name=_('Utilisateur'),
    )
    specialite = models.ForeignKey(
        Specialite, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='agents', verbose_name=_('Spécialité'),
    )
    notes = models.TextField(blank=True, verbose_name=_('Notes internes'))
    statutArchive = models.CharField(
        max_length=20, blank=True,
        verbose_name=_('Ancien statut (archive)'),
        help_text=_("Valeur héritée, non utilisée : l'étape se déduit des données (RG14)."),
    )
    dateCreation = models.DateTimeField(auto_now_add=True)
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'parcours_profil_agent'
        verbose_name = _('Profil de parcours (transitoire)')
        verbose_name_plural = _('Profils de parcours (transitoires)')

    def __str__(self) -> str:
        return f"Profil de {self.utilisateur.matricule}"
