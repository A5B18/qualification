"""
Application « documents » — production et validation des documents.

Traduction du diagramme de classes :
  Document → type (TypeDocument), dateGeneration, fichier, statut
             (StatutDocument), motifRejet ;
             periodeEssai / mentorat / formation : FK nullables, une seule
             renseignée ; approbateur : FK nullable ;
             produireFichier(), getContenu(), valider(), rejeter()

Règles appliquées ici : RG6 (canevas du rapport), RG17 (téléchargement réservé
aux documents validés), ENF3 (auteur et date des validations).

Cycle de vie (figure D7) : produireFichier() → En attente
  → valider(approbateur, date) → Validé → téléchargeable pour signature
  → rejeter(motif) [motif renseigné] → Rejeté (on génère alors un nouveau
    document ; un document rejeté n'est jamais corrigé).
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


# =============================================================================
# Énumérations (section 4)
# =============================================================================

class TypeDocument(models.TextChoices):
    RAPPORT_PERIODE_ESSAI = 'rapportPeriodeEssai', _("Rapport de période d'essai")
    BORDEREAU_ENVOI = 'bordereauEnvoi', _("Bordereau d'envoi")
    RAPPORT_MENTORAT = 'rapportMentorat', _('Rapport de mentorat')


class StatutDocument(models.TextChoices):
    EN_ATTENTE = 'enAttente', _('En attente')
    VALIDE = 'valide', _('Validé')
    REJETE = 'rejete', _('Rejeté')


# =============================================================================
# Document
# =============================================================================

class Document(models.Model):
    """Document produit puis validé (diagramme de classes : Document)."""

    type = models.CharField(
        max_length=25, choices=TypeDocument.choices, verbose_name=_('Type'),
    )
    dateGeneration = models.DateTimeField(
        auto_now_add=True, verbose_name=_('Date de génération'),
    )
    fichier = models.FileField(
        upload_to='documents/%Y/%m/', null=True, blank=True,
        verbose_name=_('Fichier PDF'),
    )
    statut = models.CharField(
        max_length=15, choices=StatutDocument.choices,
        default=StatutDocument.EN_ATTENTE, verbose_name=_('Statut'),
    )
    motifRejet = models.TextField(
        blank=True,
        verbose_name=_('Motif du rejet'),
        help_text=_('Obligatoire pour rejeter un document (figure D7).'),
    )

    # ── Source du document : une seule des trois est renseignée ─────────────
    periodeEssai = models.ForeignKey(
        'parcours.PeriodeEssai', on_delete=models.CASCADE,
        null=True, blank=True, related_name='documents',
        verbose_name=_("Période d'essai"),
    )
    mentorat = models.ForeignKey(
        'parcours.Mentorat', on_delete=models.CASCADE,
        null=True, blank=True, related_name='documents',
        verbose_name=_('Mentorat'),
    )
    formation = models.ForeignKey(
        'parcours.Formation', on_delete=models.CASCADE,
        null=True, blank=True, related_name='documents',
        verbose_name=_('Formation'),
    )

    approbateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='documentsApprouves',
        verbose_name=_('Approbateur'),
    )

    # ── Champs hors spécification, conservés ────────────────────────────────
    producteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='documentsProduits', verbose_name=_('Produit par'),
    )
    dateDecision = models.DateTimeField(
        null=True, blank=True, verbose_name=_('Date de la décision'),
    )
    archiveOrigine = models.JSONField(
        null=True, blank=True,
        verbose_name=_("Contenu d'origine"),
        help_text=_("Titre, corps et avis rédigés avant le lot 6, conservés : "
                    "la conception produit désormais le contenu à partir de "
                    "la source du document."),
    )
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'documents_document'
        verbose_name = _('Document')
        verbose_name_plural = _('Documents')
        ordering = ['-dateGeneration']
        constraints = [
            # Une seule source est renseignée (diagramme de classes).
            models.CheckConstraint(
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
            # Figure D7 — un rejet exige un motif.
            models.CheckConstraint(
                condition=(
                    ~models.Q(statut='rejete')
                    | ~models.Q(motifRejet='')
                ),
                name='document_rejet_avec_motif',
            ),
        ]
        indexes = [
            models.Index(fields=['type', 'statut'], name='idx_document_type_statut'),
        ]

    def __str__(self) -> str:
        return f"{self.get_type_display()} — {self.get_statut_display()}"

    # ── Source et agent concerné ────────────────────────────────────────────

    @property
    def source(self):
        """L'objet dont le document rend compte."""
        return self.periodeEssai or self.mentorat or self.formation

    @property
    def agent(self):
        """L'agent concerné, atteint à travers la source."""
        source = self.source
        if source is None:
            return None
        return getattr(source, 'agent', None) or getattr(source, 'mentore', None)

    def clean(self):
        super().clean()
        sources = [self.periodeEssai_id, self.mentorat_id, self.formation_id]
        renseignees = [s for s in sources if s is not None]
        if len(renseignees) != 1:
            raise ValidationError(
                _("Un document doit se rattacher à exactement une source : "
                  "période d'essai, mentorat ou formation.")
            )
        if self.statut == StatutDocument.REJETE and not self.motifRejet.strip():
            raise ValidationError(
                _("Le motif est obligatoire pour rejeter un document (figure D7).")
            )

    # ── Opérations du diagramme de classes ──────────────────────────────────

    def getContenu(self) -> dict:
        """
        DS13 — getContenu() : données qui alimentent le PDF et l'aperçu.

        RG6 — la mise en page suit le canevas de l'unité QIP.
        """
        from .canevas import contenu_document

        return contenu_document(self)

    def produireFichier(self):
        """
        DS12 — produireFichier() : engendre le PDF et place le document
        « en attente » de validation (figure D7).
        """
        from .canevas import engendrer_pdf

        if self.statut == StatutDocument.VALIDE:
            raise ValidationError(
                _("Un document validé ne se régénère pas : produisez-en un nouveau.")
            )

        nom, contenu = engendrer_pdf(self)
        self.fichier.save(nom, contenu, save=False)
        self.statut = StatutDocument.EN_ATTENTE
        self.motifRejet = ''
        self.approbateur = None
        self.dateDecision = None
        self.save()
        return self.fichier

    def valider(self, approbateur, date=None):
        """
        Figure D7 — valider(approbateur, date) : le document devient
        téléchargeable pour signature (RG17). ENF3 : l'auteur et la date de
        la validation sont conservés.
        """
        if self.statut != StatutDocument.EN_ATTENTE:
            raise ValidationError(
                _("Seul un document en attente peut être validé (figure D7).")
            )
        self.statut = StatutDocument.VALIDE
        self.approbateur = approbateur
        self.dateDecision = date or timezone.now()
        self.motifRejet = ''
        self.save(update_fields=[
            'statut', 'approbateur', 'dateDecision', 'motifRejet', 'dateModification',
        ])
        return self

    def rejeter(self, motif: str, approbateur=None):
        """
        Figure D7 — rejeter(motif) [motif renseigné].

        Un document rejeté n'est pas corrigé : on en génère un nouveau après
        avoir corrigé les données source.
        """
        if self.statut != StatutDocument.EN_ATTENTE:
            raise ValidationError(
                _("Seul un document en attente peut être rejeté (figure D7).")
            )
        if not (motif or '').strip():
            raise ValidationError(
                _("Le motif est obligatoire pour rejeter un document.")
            )
        self.statut = StatutDocument.REJETE
        self.motifRejet = motif.strip()
        self.approbateur = approbateur
        self.dateDecision = timezone.now()
        self.save(update_fields=[
            'statut', 'motifRejet', 'approbateur', 'dateDecision', 'dateModification',
        ])
        return self

    # ── RG17 — téléchargement ───────────────────────────────────────────────

    @property
    def televersable(self) -> bool:
        """RG17 — seul un document validé peut être téléchargé pour signature."""
        return self.statut == StatutDocument.VALIDE and bool(self.fichier)
