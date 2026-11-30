"""
Application « cours » — supports de cours déposés par les instructeurs.

LOT 1 : le modèle est déplacé depuis l'ancienne application `training`, sous
son nom actuel. Sa mise en conformité avec le diagramme de classes
(`Cours` : titre, theme, fichier, datePublication, instructeur ; sans clé
étrangère vers Formation) et le validateur de taille RG24 relèvent du lot 5.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Course(models.Model):
    """
    Support de cours (diagramme de classes : Cours).

    LOT 5 : à renommer `Cours`, avec `titre`, `theme`, `fichier`,
    `datePublication`, `instructeur`, et un validateur de 5 Mo (RG24).
    Le lien `training` disparaîtra : la conception rend les cours autonomes.
    """

    training = models.ForeignKey(
        'parcours.Training', on_delete=models.CASCADE,
        related_name='courses', verbose_name=_('Formation'),
    )
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='cours_deposes', verbose_name=_('Instructeur'),
    )
    title = models.CharField(max_length=200, verbose_name=_('Titre'))
    content = models.TextField(verbose_name=_('Contenu'))
    file = models.FileField(
        upload_to='cours/', null=True, blank=True, verbose_name=_('Fichier'),
    )
    order = models.PositiveSmallIntegerField(default=0, verbose_name=_('Ordre'))
    is_published = models.BooleanField(default=False, verbose_name=_('Publié'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Date de publication'))
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cours_cours'
        verbose_name = _('Cours')
        verbose_name_plural = _('Cours')
        ordering = ['training', 'order']

    def __str__(self) -> str:
        return f"{self.training.title} — {self.title}"
