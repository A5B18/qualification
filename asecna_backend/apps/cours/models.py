"""
Application « cours » — supports de cours déposés par les instructeurs.

Traduction du diagramme de classes :
  Cours → titre, theme, fichier, datePublication ; instructeur (FK)

La conception rend les cours **autonomes** : ils ne dépendent plus d'un
catalogue de formations. Le regroupement se fait désormais par `theme`
(UC20 : « liste par thème et téléchargement »).

RG24 — un fichier déposé ne doit pas dépasser 5 Mo.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.validators import valider_taille_fichier


class Cours(models.Model):
    """Support de cours (diagramme de classes : Cours)."""

    titre = models.CharField(max_length=200, verbose_name=_('Titre'))
    theme = models.CharField(
        max_length=120,
        verbose_name=_('Thème'),
        help_text=_('Sert au regroupement des cours dans la liste (UC20).'),
    )
    fichier = models.FileField(
        upload_to='cours/%Y/%m/',
        validators=[valider_taille_fichier],   # RG24
        null=True, blank=True,
        verbose_name=_('Fichier'),
    )
    datePublication = models.DateTimeField(
        auto_now_add=True, verbose_name=_('Date de publication'),
    )
    instructeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='coursDeposes',
        verbose_name=_('Instructeur'),
    )

    # ── Champs hors spécification, conservés de l'existant ──────────────────
    contenu = models.TextField(blank=True, verbose_name=_('Contenu'))
    ordre = models.PositiveSmallIntegerField(default=0, verbose_name=_('Ordre'))
    publie = models.BooleanField(
        default=False,
        verbose_name=_('Publié'),
        help_text=_("Un cours non publié n'est visible que de son instructeur."),
    )
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cours_cours'
        verbose_name = _('Cours')
        verbose_name_plural = _('Cours')
        ordering = ['theme', 'ordre', 'titre']
        indexes = [
            models.Index(fields=['theme'], name='idx_cours_theme'),
            models.Index(fields=['publie'], name='idx_cours_publie'),
        ]

    def __str__(self) -> str:
        return f"{self.theme} — {self.titre}"

    @property
    def nomFichier(self) -> str:
        import os

        return os.path.basename(self.fichier.name) if self.fichier else ''

    @property
    def telechargeable(self) -> bool:
        """
        UC20 — un support n'est téléchargeable que s'il porte un fichier.

        Le fichier n'est jamais servi par MEDIA_URL (il n'y est pas exposé
        en exploitation) : il transite par `VueCours.telecharger`, qui
        contrôle d'abord le droit d'accès.
        """
        return bool(self.fichier)

    @property
    def tailleFichier(self):
        try:
            return self.fichier.size if self.fichier else None
        except (OSError, ValueError):
            return None

    @classmethod
    def themes(cls, publiesSeulement: bool = True):
        """UC20 — liste des thèmes existants, pour le regroupement."""
        qs = cls.objects.all()
        if publiesSeulement:
            qs = qs.filter(publie=True)
        return sorted(set(qs.values_list('theme', flat=True)))
