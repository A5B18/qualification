"""
Vues API de l'application « carnet ».

  UC23 Consigner une activité ......... DS15 → VueCarnet.ajouter_element
  UC24 Valider le carnet ARCEP ........ DS16 → VueCarnet.valider
       Télécharger le carnet validé ...      → VueCarnet.telecharger

RG10 — un seul carnet par agent, validé par le chef d'unité ; tout ajout
relance la validation (la règle est portée par `CarnetARCEP.ajouterElement`).
RG15 — un agent ne voit et ne complète que son propre carnet.
"""

from __future__ import annotations

from django.core.exceptions import ValidationError as ErreurModele
from django.http import FileResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.comptes.models import LibelleRole
from apps.comptes.permissions import ChefUniteRequis, EstAuthentifieEtActif
from apps.comptes.views import erreur

from .canevas import contenu_carnet, engendrer_pdf
from .models import CarnetARCEP, ElementCarnet
from .serializers import (
    AjoutElementSerializer,
    CarnetARCEPSerializer,
    CarnetDetailSerializer,
    ElementCarnetSerializer,
)

#: Rôles d'encadrement : ils voient les carnets des agents de leur unité.
#: Section 3 — le chef d'unité suit les agents de son unité ; le responsable
#: et le mentor ont besoin de la même liste pour leur propre suivi.
ROLES_ENCADREMENT = (
    LibelleRole.CHEF_UNITE, LibelleRole.RESPONSABLE, LibelleRole.MENTOR,
)


class VueCarnet(viewsets.ReadOnlyModelViewSet):
    """Carnet ARCEP : consultation, consignation, validation, édition."""

    serializer_class = CarnetARCEPSerializer
    permission_classes = [EstAuthentifieEtActif]
    queryset = CarnetARCEP.objects.none()  # remplacé par get_queryset()

    def get_queryset(self):
        utilisateur = self.request.user
        base = CarnetARCEP.objects.select_related(
            'agent__unite', 'chefUnite',
        ).prefetch_related('elements')

        if utilisateur.estAdministrateur:
            qs = base.all()
        elif any(utilisateur.aRole(role) for role in ROLES_ENCADREMENT):
            # Section 3 — le chef d'unité suit « les agents de son unité ».
            # UC23 — le carnet est tenu **par l'agent** : la liste du visa se
            # limite aux comptes qui détiennent ce rôle. Sans ce filtre, le
            # chef y voyait aussi l'administrateur et les autres encadrants
            # de son unité, avec un carnet vide qu'il n'y a rien à viser.
            qs = base.filter(
                agent__unite=utilisateur.unite,
                agent__attributions__role__libelle=LibelleRole.AGENT,
                agent__attributions__active=True,
            ).distinct()
        else:
            # RG15 — l'agent n'accède qu'à son propre carnet.
            return base.filter(agent=utilisateur)

        agent = self.request.query_params.get('agent')
        if agent:
            qs = qs.filter(agent_id=agent)
        valide = self.request.query_params.get('valide')
        if valide in ('true', 'false'):
            qs = qs.filter(valide=(valide == 'true'))
        return qs.order_by('agent__matricule')

    def get_serializer_class(self):
        if self.action in ('retrieve', 'mon_carnet'):
            return CarnetDetailSerializer
        return CarnetARCEPSerializer

    # ── Le carnet de l'agent connecté ───────────────────────────────────────

    @action(detail=False, methods=['get'], url_path='mien')
    def mon_carnet(self, request):
        """
        DS15/DS16 — le carnet de l'agent connecté, ouvert au besoin.

        RG10 — `pourAgent()` garantit l'unicité : il récupère le carnet ou
        l'ouvre, il n'en crée jamais un second.
        """
        carnet = CarnetARCEP.pourAgent(request.user)
        return Response(CarnetDetailSerializer(carnet).data)

    # ── UC23 — Consigner une activité (DS15) ────────────────────────────────

    @action(detail=False, methods=['post'], url_path='elements')
    def ajouter_element(self, request):
        """
        DS15 — ajouterElement(date, nature, description).

        RG15 — l'agent consigne dans son propre carnet. Un encadrant peut
        consigner pour un agent de son unité en passant `agent`.
        """
        formulaire = AjoutElementSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Élément invalide.',
                          details=formulaire.errors)

        carnet, reponse = self._carnet_cible(request)
        if reponse is not None:
            return reponse

        etait_valide = carnet.valide
        donnees = formulaire.validated_data
        element = carnet.ajouterElement(
            date=donnees['date'],
            nature=donnees['nature'],
            description=donnees.get('description', ''),
        )
        duree = donnees.get('dureeHeures') or 0
        if duree:
            element.dureeHeures = duree
            element.save(update_fields=['dureeHeures'])

        carnet.refresh_from_db()
        return Response(
            {
                'element': ElementCarnetSerializer(element).data,
                'carnet': CarnetARCEPSerializer(carnet).data,
                # RG10 — l'interface signale que le visa doit être refait.
                'validationRelancee': etait_valide and not carnet.valide,
            },
            status=status.HTTP_201_CREATED,
        )

    def _carnet_cible(self, request):
        """Le carnet à compléter : le sien, ou celui d'un agent de son unité."""
        agent_demande = request.data.get('agent')
        if not agent_demande or str(agent_demande) == str(request.user.pk):
            return CarnetARCEP.pourAgent(request.user), None

        from apps.comptes.models import Utilisateur

        habilite = request.user.estAdministrateur or any(
            request.user.aRole(role) for role in ROLES_ENCADREMENT
        )
        if not habilite:
            return None, erreur(
                'carnet_etranger',
                "Vous ne pouvez consigner que dans votre propre carnet (RG15).",
                http=status.HTTP_403_FORBIDDEN,
            )

        agent = Utilisateur.objects.filter(pk=agent_demande).first()
        if agent is None:
            return None, erreur('introuvable', 'Agent introuvable.',
                                http=status.HTTP_404_NOT_FOUND)
        if not request.user.estAdministrateur and agent.unite_id != request.user.unite_id:
            return None, erreur(
                'hors_unite',
                "Cet agent n'appartient pas à votre unité.",
                http=status.HTTP_403_FORBIDDEN,
            )
        return CarnetARCEP.pourAgent(agent), None

    # ── UC24 — Consulter puis valider le carnet (DS16) ──────────────────────

    @action(detail=True, methods=['get'], url_path='elements')
    def elements(self, request, pk=None):
        """DS16 — getElements() : les éléments consignés."""
        carnet = self.get_object()
        elements = carnet.getElements()
        return Response({
            'count': elements.count(),
            'results': ElementCarnetSerializer(elements, many=True).data,
        })

    @action(detail=True, methods=['get'], url_path='contenu')
    def contenu(self, request, pk=None):
        """Aperçu du carnet, identique à ce que montre le PDF."""
        return Response(contenu_carnet(self.get_object()))

    @action(detail=True, methods=['post'], url_path='valider',
            permission_classes=[ChefUniteRequis])
    def valider(self, request, pk=None):
        """
        DS16 — valider(chefUnite, date).

        RG10 — seul le chef d'unité valide, et uniquement pour un agent de son
        unité. La validation est relancée par tout ajout ultérieur.
        """
        carnet = self.get_object()

        if (not request.user.estAdministrateur
                and carnet.agent.unite_id != request.user.unite_id):
            return erreur(
                'hors_unite',
                "Vous ne validez que les carnets des agents de votre unité.",
                http=status.HTTP_403_FORBIDDEN,
            )

        try:
            carnet.valider(chefUnite=request.user)
        except ErreurModele as exception:
            return erreur('validation_refusee', ' '.join(exception.messages))

        return Response(CarnetDetailSerializer(carnet).data)

    # ── Édition du carnet validé ────────────────────────────────────────────

    @action(detail=True, methods=['get'], url_path='telecharger')
    def telecharger(self, request, pk=None):
        """
        UC24 — téléchargement du carnet **validé**, pour impression et
        signature manuscrite.

        Même règle que RG17 pour les documents : un carnet non validé n'est
        pas téléchargeable. Le PDF est édité à la demande : le carnet n'est
        pas stocké sous forme de fichier.
        """
        carnet = self.get_object()
        if not carnet.valide:
            return erreur(
                'carnet_non_valide',
                "Ce carnet n'est pas validé : seul un carnet validé par le "
                "chef d'unité peut être téléchargé.",
                http=status.HTTP_403_FORBIDDEN,
            )

        nom, contenu = engendrer_pdf(carnet)
        return FileResponse(
            contenu.open('rb'), as_attachment=True, filename=nom,
            content_type='application/pdf',
        )


class VueElementCarnet(viewsets.ModelViewSet):
    """
    Éléments du carnet, pour la correction d'une saisie.

    Un élément consigné dans un carnet **validé** n'est plus modifiable : il
    faudrait sinon changer le contenu d'un carnet déjà visé. L'agent ajoute un
    nouvel élément, ce qui relance la validation (RG10).
    """

    serializer_class = ElementCarnetSerializer
    permission_classes = [EstAuthentifieEtActif]
    queryset = ElementCarnet.objects.none()  # remplacé par get_queryset()
    http_method_names = ['get', 'put', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        utilisateur = self.request.user
        base = ElementCarnet.objects.select_related('carnet__agent__unite')

        if utilisateur.estAdministrateur:
            qs = base.all()
        elif any(utilisateur.aRole(role) for role in ROLES_ENCADREMENT):
            qs = base.filter(carnet__agent__unite=utilisateur.unite)
        else:
            qs = base.filter(carnet__agent=utilisateur)

        carnet = self.request.query_params.get('carnet')
        if carnet:
            qs = qs.filter(carnet_id=carnet)
        agent = self.request.query_params.get('agent')
        if agent:
            qs = qs.filter(carnet__agent_id=agent)
        return qs.order_by('-date', '-id')

    def _refuser_si_vise(self, element):
        if element.carnet.valide:
            return erreur(
                'carnet_valide',
                "Ce carnet est validé : un élément visé par le chef d'unité "
                "n'est plus modifiable. Ajoutez un nouvel élément, ce qui "
                "relancera la validation (RG10).",
                http=status.HTTP_403_FORBIDDEN,
            )
        if not (self.request.user.estAdministrateur
                or element.carnet.agent == self.request.user):
            return erreur(
                'carnet_etranger',
                "Vous ne modifiez que les éléments de votre propre carnet (RG15).",
                http=status.HTTP_403_FORBIDDEN,
            )
        return None

    def update(self, request, *args, **kwargs):
        refus = self._refuser_si_vise(self.get_object())
        return refus or super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        refus = self._refuser_si_vise(self.get_object())
        return refus or super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        refus = self._refuser_si_vise(self.get_object())
        return refus or super().destroy(request, *args, **kwargs)
