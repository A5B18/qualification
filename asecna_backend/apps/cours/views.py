"""
Vues API de l'application « cours ».

  UC19 Déposer un cours ..... DS18 → VueCours (écriture, instructeur)
  UC20 Consulter les cours ..       → VueCours (lecture, par thème)

ENF2 — seul un instructeur (ou un administrateur) dépose un cours.
RG24 — un fichier de plus de 5 Mo est refusé.
"""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.comptes.permissions import EstAuthentifieEtActif, InstructeurRequis
from apps.comptes.views import erreur

from .models import Cours
from .serializers import CoursSerializer


class VueCours(viewsets.ModelViewSet):
    """Dépôt (UC19) et consultation (UC20) des supports de cours."""

    serializer_class = CoursSerializer
    # Jamais consulte a l'execution (get_queryset le remplace) ; present
    # pour que le schema OpenAPI type le parametre de chemin `id` en
    # entier, au lieu de le deduire d'un get_queryset() qui echoue hors
    # requete.
    queryset = Cours.objects.none()

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'themes', 'par_theme'):
            return [EstAuthentifieEtActif()]
        return [InstructeurRequis()]

    def get_queryset(self):
        utilisateur = self.request.user
        base = Cours.objects.select_related('instructeur')

        if utilisateur.estAdministrateur:
            qs = base.all()
        elif utilisateur.aRole('instructeur'):
            # L'instructeur voit ses brouillons, et tous les cours publiés.
            from django.db.models import Q
            qs = base.filter(Q(publie=True) | Q(instructeur=utilisateur))
        else:
            # Un agent ne voit que les cours publiés.
            qs = base.filter(publie=True)

        theme = self.request.query_params.get('theme')
        if theme:
            qs = qs.filter(theme__iexact=theme)
        recherche = self.request.query_params.get('recherche')
        if recherche:
            qs = qs.filter(titre__icontains=recherche)
        return qs.order_by('theme', 'ordre', 'titre')

    def create(self, request, *args, **kwargs):
        """DS18 — deposerCours(titre, thème, fichier)."""
        formulaire = self.get_serializer(data=request.data)
        if not formulaire.is_valid():
            # RG24 : le message du validateur de taille remonte ici.
            return erreur('depot_refuse', 'Dépôt refusé.', details=formulaire.errors)
        cours = formulaire.save(instructeur=request.user)
        return Response(
            CoursSerializer(cours).data, status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        cours = self.get_object()
        if cours.instructeur_id != request.user.pk and not request.user.estAdministrateur:
            return erreur(
                'acces_refuse', "Vous ne pouvez modifier que vos propres cours.",
                http=status.HTTP_403_FORBIDDEN,
            )
        formulaire = self.get_serializer(
            cours, data=request.data, partial=kwargs.pop('partial', False),
        )
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Cours invalide.', details=formulaire.errors)
        formulaire.save()
        return Response(CoursSerializer(cours).data)

    def destroy(self, request, *args, **kwargs):
        cours = self.get_object()
        if cours.instructeur_id != request.user.pk and not request.user.estAdministrateur:
            return erreur(
                'acces_refuse', "Vous ne pouvez retirer que vos propres cours.",
                http=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)

    # ── UC20 — regroupement par thème ───────────────────────────────────────

    @action(detail=False, methods=['get'], url_path='themes')
    def themes(self, request):
        """Liste des thèmes, pour le filtre de l'écran de consultation."""
        publiesSeulement = not (
            request.user.estAdministrateur or request.user.aRole('instructeur')
        )
        return Response(Cours.themes(publiesSeulement=publiesSeulement))

    @action(detail=False, methods=['get'], url_path='par-theme')
    def par_theme(self, request):
        """UC20 — cours regroupés par thème."""
        groupes: dict[str, list] = {}
        for cours in self.get_queryset():
            groupes.setdefault(cours.theme, []).append(CoursSerializer(cours).data)
        return Response([
            {'theme': theme, 'cours': liste}
            for theme, liste in sorted(groupes.items())
        ])
