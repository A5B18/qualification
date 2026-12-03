"""
Application « carnet » — carnet ARCEP de l'agent.

Traduction du diagramme de classes :
  CarnetARCEP   → dateOuverture, valide, dateValidation ;
                  agent (OneToOne), chefUnite (FK nullable) ;
                  ajouterElement(), getElements(), valider()
  ElementCarnet → date, nature, description ; carnet (CASCADE, composition)

RG10 — un seul carnet par agent, validé par son chef d'unité ; **tout ajout
après validation relance la validation** (figure D8 : l'état « Validé »
revient à « Non validé » dès qu'un élément est ajouté).
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class CarnetARCEP(models.Model):
    """
    Carnet ARCEP d'un agent (diagramme de classes : CarnetARCEP).

    RG10 — la relation avec l'agent est un **OneToOne** : un agent n'a qu'un
    seul carnet.
    """

    agent = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='carnetARCEP',
        verbose_name=_('Agent'),
    )
    dateOuverture = models.DateField(
        default=timezone.localdate, verbose_name=_("Date d'ouverture"),
    )
    valide = models.BooleanField(
        default=False,
        verbose_name=_('Validé'),
        help_text=_("Repasse à faux dès qu'un élément est ajouté (RG10)."),
    )
    dateValidation = models.DateTimeField(
        null=True, blank=True, verbose_name=_('Date de validation'),
    )
    chefUnite = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='carnetsValides',
        verbose_name=_("Chef d'unité"),
    )

    # ── Champs hors spécification, conservés ────────────────────────────────
    actif = models.BooleanField(
        default=True,
        verbose_name=_('Carnet actif'),
        help_text=_("Hors conception : marque un carnet clos (agent parti). "
                    "La conception ne connaît que l'état « validé »."),
    )
    archiveSignatures = models.JSONField(
        null=True, blank=True,
        verbose_name=_('Signatures antérieures (archive)'),
        help_text=_("Signatures périodiques d'avant le lot 7, conservées : la "
                    "conception ne retient qu'une validation d'ensemble."),
    )
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'carnet_carnet_arcep'
        verbose_name = _('Carnet ARCEP')
        verbose_name_plural = _('Carnets ARCEP')
        ordering = ['agent__matricule']

    def __str__(self) -> str:
        etat = 'validé' if self.valide else 'non validé'
        return f"Carnet ARCEP de {self.agent.matricule} ({etat})"

    # ── Opérations du diagramme de classes ──────────────────────────────────

    def ajouterElement(self, date, nature: str, description: str = ''):
        """
        DS15 — ajouterElement(date, nature, description).

        RG10 — tout ajout **relance la validation** : le carnet repasse à
        l'état « non validé » (figure D8).
        """
        element = ElementCarnet.objects.create(
            carnet=self, date=date, nature=nature, description=description,
        )
        if self.valide:
            self.valide = False
            self.dateValidation = None
            # Le chef d'unité qui avait validé n'est plus celui du carnet
            # courant : la validation est à refaire.
            self.chefUnite = None
            self.save(update_fields=[
                'valide', 'dateValidation', 'chefUnite', 'dateModification',
            ])
        return element

    def getElements(self):
        """DS16 — getElements() : éléments du carnet, du plus récent au plus ancien."""
        return self.elements.all()

    def valider(self, chefUnite, date=None):
        """
        DS16 — valider(chefUnite, date).

        RG10 — le carnet est validé par le chef d'unité de l'agent. ENF3 :
        l'auteur et la date de la validation sont conservés.
        """
        if not self.elements.exists():
            raise ValidationError(
                _("Un carnet vide ne peut pas être validé.")
            )
        if self.valide:
            raise ValidationError(_("Ce carnet est déjà validé."))

        self.valide = True
        self.chefUnite = chefUnite
        self.dateValidation = date or timezone.now()
        self.save(update_fields=[
            'valide', 'chefUnite', 'dateValidation', 'dateModification',
        ])
        return self

    # ── Confort d'affichage ─────────────────────────────────────────────────

    @property
    def nombreElements(self) -> int:
        return self.elements.count()

    @property
    def libelleEtat(self) -> str:
        return str(_('Validé') if self.valide else _('Non validé'))

    @property
    def televersable(self) -> bool:
        """Seul un carnet validé peut être téléchargé (lot 7, UC24)."""
        return self.valide

    @classmethod
    def pourAgent(cls, agent):
        """RG10 — récupère le carnet de l'agent, ou l'ouvre s'il n'existe pas."""
        carnet, _cree = cls.objects.get_or_create(agent=agent)
        return carnet


class ElementCarnet(models.Model):
    """
    Élément consigné dans le carnet (diagramme de classes : ElementCarnet).

    Composition : l'élément n'existe pas sans son carnet (CASCADE).
    """

    carnet = models.ForeignKey(
        CarnetARCEP,
        on_delete=models.CASCADE,          # composition
        related_name='elements',
        verbose_name=_('Carnet'),
    )
    date = models.DateField(verbose_name=_('Date'))
    nature = models.CharField(
        max_length=120,
        verbose_name=_('Nature'),
        help_text=_("Nature de l'activité consignée."),
    )
    description = models.TextField(verbose_name=_('Description'))

    # ── Champs hors spécification, conservés de l'existant ──────────────────
    dureeHeures = models.DecimalField(
        max_digits=4, decimal_places=1, default=0, verbose_name=_('Durée (heures)'),
    )
    dateCreation = models.DateTimeField(auto_now_add=True)
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'carnet_element'
        verbose_name = _('Élément du carnet')
        verbose_name_plural = _('Éléments du carnet')
        ordering = ['-date', '-id']
        indexes = [
            models.Index(fields=['carnet', 'date'], name='idx_element_carnet_date'),
        ]

    def __str__(self) -> str:
        return f"{self.date} — {self.nature}"
