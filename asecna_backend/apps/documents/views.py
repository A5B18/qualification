"""
Vues API de l'application « documents ».

  UC21 Générer un document ........... DS12 → VueDocument.produire
  UC22 Valider un document ........... DS13 → VueDocument.decider
  UC25 Télécharger un document validé .      → VueDocument.telecharger

RG17 — un document n'est téléchargeable que s'il est validé. Le fichier n'est
jamais servi par l'URL des médias : il passe par cette vue, qui contrôle
d'abord le statut et le rôle.
"""

from django.core.exceptions import ValidationError as ErreurModele
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.comptes.models import LibelleRole
from apps.comptes.permissions import (
    ApprobateurRequis,
    EstAuthentifieEtActif,
    role_requis,
)
from apps.comptes.views import erreur
from apps.parcours.models import Formation, Mentorat, PeriodeEssai

from .models import Document, StatutDocument
from .serializers import (
    DecisionDocumentSerializer,
    DocumentSerializer,
    ProductionDocumentSerializer,
    enumerations,
)

#: Section 3 — mentor, évaluateur et instructeur produisent les documents.
ProducteurRequis = role_requis(
    LibelleRole.MENTOR, LibelleRole.EVALUATEUR, LibelleRole.INSTRUCTEUR,
)


class VueDocument(viewsets.ReadOnlyModelViewSet):
    """Production, validation et téléchargement des documents."""

    serializer_class = DocumentSerializer
    permission_classes = [EstAuthentifieEtActif]
    # Jamais consulte a l'execution (get_queryset le remplace) ; present
    # pour que le schema OpenAPI type le parametre de chemin `id` en
    # entier, au lieu de le deduire d'un get_queryset() qui echoue hors
    # requete.
    queryset = Document.objects.none()

    def get_queryset(self):
        utilisateur = self.request.user
        base = Document.objects.select_related(
            'periodeEssai__agent', 'mentorat__mentore', 'formation__agent',
            'approbateur', 'producteur',
        )

        if (utilisateur.estAdministrateur or utilisateur.estApprobateur
                or any(utilisateur.aRole(r) for r in (
                    LibelleRole.MENTOR, LibelleRole.EVALUATEUR, LibelleRole.INSTRUCTEUR))):
            qs = base.all()
        else:
            # RG15 — l'agent ne voit que les documents qui le concernent.
            from django.db.models import Q
            qs = base.filter(
                Q(periodeEssai__agent=utilisateur)
                | Q(mentorat__mentore=utilisateur)
                | Q(formation__agent=utilisateur)
            )

        statut = self.request.query_params.get('statut')
        if statut:
            qs = qs.filter(statut=statut)
        type_document = self.request.query_params.get('type')
        if type_document:
            qs = qs.filter(type=type_document)
        return qs.order_by('-dateGeneration')

    # ── UC21 — Produire un document (DS12) ──────────────────────────────────

    @action(detail=False, methods=['post'], url_path='produire',
            permission_classes=[ProducteurRequis])
    def produire(self, request):
        """
        DS12 — getDonnees() → create Document → produireFichier().

        Le document naît « en attente » de validation (figure D7).
        """
        formulaire = ProductionDocumentSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Demande invalide.',
                          details=formulaire.errors)

        parametres = formulaire.validated_data
        sources = {}
        if parametres.get('periodeEssai'):
            source = PeriodeEssai.objects.filter(pk=parametres['periodeEssai']).first()
            sources['periodeEssai'] = source
        elif parametres.get('mentorat'):
            source = Mentorat.objects.filter(pk=parametres['mentorat']).first()
            sources['mentorat'] = source
        else:
            source = Formation.objects.filter(pk=parametres['formation']).first()
            sources['formation'] = source

        if source is None:
            return erreur('introuvable', 'Source introuvable.',
                          http=status.HTTP_404_NOT_FOUND)

        document = Document(type=parametres['type'], producteur=request.user, **sources)
        try:
            document.full_clean(exclude=['fichier'])
            document.save()
            document.produireFichier()
        except ErreurModele as exception:
            return erreur('production_refusee', ' '.join(
                exception.messages if hasattr(exception, 'messages') else [str(exception)]
            ))

        return Response(
            DocumentSerializer(document).data, status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'], url_path='regenerer',
            permission_classes=[ProducteurRequis])
    def regenerer(self, request, pk=None):
        """
        Régénère le PDF après correction des données source.

        Figure D7 — un document rejeté n'est pas corrigé : on en génère un
        nouveau. Cette action le fait sur place lorsque le document est encore
        en attente ; un document validé est intouchable.
        """
        document = self.get_object()
        try:
            document.produireFichier()
        except ErreurModele as exception:
            return erreur('regeneration_refusee', ' '.join(exception.messages))
        return Response(DocumentSerializer(document).data)

    # ── UC22 — Valider ou rejeter (DS13) ────────────────────────────────────

    @action(detail=True, methods=['get'], url_path='contenu')
    def contenu(self, request, pk=None):
        """DS13 — getContenu() : aperçu avant décision."""
        return Response(self.get_object().getContenu())

    @action(detail=True, methods=['post'], url_path='decider',
            permission_classes=[ApprobateurRequis])
    def decider(self, request, pk=None):
        """DS13 — traiterDecision(idDocument, décision, motif)."""
        document = self.get_object()
        formulaire = DecisionDocumentSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Décision invalide.',
                          details=formulaire.errors)

        try:
            if formulaire.validated_data['decision'] == 'valider':
                document.valider(approbateur=request.user)
            else:
                document.rejeter(
                    motif=formulaire.validated_data['motif'],
                    approbateur=request.user,
                )
        except ErreurModele as exception:
            return erreur('decision_refusee', ' '.join(exception.messages))

        return Response(DocumentSerializer(document).data)

    # ── UC25 — Télécharger un document validé (RG17) ────────────────────────

    @action(detail=True, methods=['get'], url_path='telecharger')
    def telecharger(self, request, pk=None):
        """
        RG17 — le téléchargement est refusé si le document n'est pas validé.

        Le fichier n'est pas servi par MEDIA_URL : il transite par cette vue,
        qui contrôle le statut puis le droit d'accès.
        """
        document = self.get_object()

        if document.statut != StatutDocument.VALIDE:
            return erreur(
                'document_non_valide',
                f"Ce document est « {document.get_statut_display().lower()} » : "
                f"seul un document validé peut être téléchargé pour signature (RG17).",
                http=status.HTTP_403_FORBIDDEN,
            )
        if not document.fichier:
            return erreur('fichier_absent', "Le fichier PDF est introuvable.",
                          http=status.HTTP_404_NOT_FOUND)

        return FileResponse(
            document.fichier.open('rb'),
            as_attachment=True,
            filename=document.fichier.name.rsplit('/', 1)[-1],
            content_type='application/pdf',
        )


# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema(responses={200: OpenApiTypes.OBJECT})
class VueEnumerationsDocuments(APIView):
    """Valeurs des listes déroulantes du module."""

    permission_classes = [EstAuthentifieEtActif]

    def get(self, request):
        return Response(enumerations())
