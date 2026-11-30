"""
Vues API de l'application « cours ».

UC19 Déposer un cours (instructeur) · UC20 Consulter les cours (agent).
Le lot 5 reprendra ces écrans selon DS18 et ajoutera le regroupement par thème.
"""

from rest_framework import viewsets

from apps.comptes.permissions import EstAuthentifieEtActif, InstructeurRequis

from .models import Course
from .serializers import CourseSerializer


class VueCours(viewsets.ModelViewSet):
    """
    Dépôt et consultation des cours.

    ENF2 : seul un instructeur (ou un administrateur) peut déposer un cours ;
    tout utilisateur connecté peut consulter les cours publiés.
    """

    serializer_class = CourseSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [EstAuthentifieEtActif()]
        return [InstructeurRequis()]

    def get_queryset(self):
        utilisateur = self.request.user
        base = Course.objects.select_related('training', 'instructor')
        if utilisateur.estAdministrateur or utilisateur.aRole('instructeur'):
            return base.all().order_by('training', 'order')
        # Un agent ne voit que les cours publiés.
        return base.filter(is_published=True).order_by('training', 'order')

    def perform_create(self, serializer):
        serializer.save(instructor=self.request.user)
