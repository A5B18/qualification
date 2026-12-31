"""
Vues API du module « parcours ».

  UC6  Gérer la période d'essai ......... DS02 → VuePeriodeEssai
  UC7  Renouveler la période d'essai .... DS02 → action « renouveler »
  UC8  Affecter un mentor ............... DS03 → VueMentorat.affecter
  UC9  Évaluer le mentorat .............. DS04 → VueMentorat.evaluer
  UC10 Enregistrer formations et stages . DS05 → VueFormation
  UC11 Enregistrer le résultat EAMAC .... DS06 → VueFormation.enregistrer_resultat
  UC12 Suivre les échéances de maintien . DS17 → VueQualification
  UC26 Déposer les pièces du dossier .... DS14 → VuePieceDossier

ENF2 — chaque vue déclare les rôles qui peuvent l'appeler.
RG15 — un agent ne voit que ses propres données.
"""

import os

from django.core.exceptions import ValidationError as ErreurModele
from django.db.models import Q
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.comptes.models import LibelleRole, Utilisateur
from apps.comptes.permissions import (
    ChefUniteRequis,
    EstAuthentifieEtActif,
    EvaluateurRequis,
    InstructeurRequis,
    MentorRequis,
    role_requis,
)
from apps.comptes.views import erreur

from . import services
from .models import (
    Formation,
    Mentorat,
    PeriodeEssai,
    PieceDossier,
    Qualification,
    Specialite,
    TypeFormation,
)
from .serializers import (
    AffectationMentorSerializer,
    CreationPeriodeEssaiSerializer,
    EvaluationMentoratSerializer,
    FormationSerializer,
    MentoratSerializer,
    PeriodeEssaiSerializer,
    PieceDossierSerializer,
    QualificationSerializer,
    ResultatFormationSerializer,
    ResultatPeriodeEssaiSerializer,
    SpecialiteSerializer,
    enumerations,
)

#: Rôles qui suivent le parcours sans le modifier.
LECTEURS_PARCOURS = (
    LibelleRole.CHEF_UNITE, LibelleRole.RESPONSABLE,
    LibelleRole.EVALUATEUR, LibelleRole.INSTRUCTEUR, LibelleRole.MENTOR,
)


def peut_tout_voir(utilisateur) -> bool:
    """Un agent simple ne voit que ses données ; les autres rôles suivent l'unité."""
    return utilisateur.estAdministrateur or any(
        utilisateur.aRole(role) for role in LECTEURS_PARCOURS
    )


def restreindre_a_l_agent(queryset, utilisateur, champ='agent'):
    """RG15 — un agent n'accède qu'à ses propres données."""
    if peut_tout_voir(utilisateur):
        return queryset
    return queryset.filter(**{champ: utilisateur})


def restreindre_a_l_unite(queryset, utilisateur, champ='agent'):
    """
    Section 3 — « le chef d'unité suit les agents de son unité ». Les autres
    rôles d'encadrement ont besoin de la même liste pour désigner un agent
    (UC6, UC8, UC10, UC11) : ils restent cantonnés à leur propre unité, comme
    sur les écrans « Comptes et dossiers » et « Carnets ARCEP », qui le font
    depuis la décision E5.

    Sans ce cantonnement, le chef de l'unité QIP voyait douze périodes d'essai
    là où son unité en compte sept, et agissait sur des agents qui ne sont pas
    les siens.

    RG15 reste prioritaire : un agent simple ne voit que ses propres données.
    ENF2 : l'administrateur voit tout.
    """
    if utilisateur.estAdministrateur:
        return queryset
    if peut_tout_voir(utilisateur):
        return queryset.filter(**{f'{champ}__unite': utilisateur.unite})
    return queryset.filter(**{champ: utilisateur})


# =============================================================================
# UC6 / UC7 — Période d'essai (DS02)
# =============================================================================

class VuePeriodeEssai(viewsets.ModelViewSet):
    """
    Fiche de la période d'essai : dates, résultat, rupture (UC6), et bouton
    « Renouveler » visible seulement si RG2 le permet (UC7).
    """

    serializer_class = PeriodeEssaiSerializer
    queryset = PeriodeEssai.objects.none()

    def get_queryset(self):
        qs = PeriodeEssai.objects.select_related('agent', 'agent__unite', 'evaluePar')
        qs = restreindre_a_l_unite(qs, self.request.user)
        agent = self.request.query_params.get('agent')
        if agent:
            qs = qs.filter(agent_id=agent)
        return qs.order_by('-dateDebut')

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'a_evaluer'):
            return [EstAuthentifieEtActif()]
        # UC6, UC7 — gestion réservée au chef d'unité (section 3).
        return [ChefUniteRequis()]

    def get_serializer_class(self):
        if self.action == 'create':
            return CreationPeriodeEssaiSerializer
        return PeriodeEssaiSerializer

    def create(self, request, *args, **kwargs):
        """DS02 — creerPeriodeEssai(idAgent, dateDebut). RG1 calcule la fin."""
        formulaire = CreationPeriodeEssaiSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Données invalides.', details=formulaire.errors)
        periode = formulaire.save()
        return Response(
            PeriodeEssaiSerializer(periode).data, status=status.HTTP_201_CREATED,
        )

    # ── UC7 — Renouveler (RG2) ──────────────────────────────────────────────

    @action(detail=True, methods=['post'], url_path='renouveler')
    def renouveler(self, request, pk=None):
        """DS02 — renouveler() : refus si RG2 ou RG7 l'interdisent."""
        periode = self.get_object()
        try:
            periode.renouveler()
        except ErreurModele as exception:
            return erreur('renouvellement_refuse', ' '.join(exception.messages))
        return Response(PeriodeEssaiSerializer(periode).data)

    # ── RG7 — Rompre le contrat ─────────────────────────────────────────────

    @action(detail=True, methods=['post'], url_path='rompre')
    def rompre(self, request, pk=None):
        """RG7 — l'agent rompt son contrat pendant l'essai."""
        periode = self.get_object()
        try:
            periode.rompre()
        except ErreurModele as exception:
            return erreur('rupture_refusee', ' '.join(exception.messages))
        return Response(PeriodeEssaiSerializer(periode).data)

    # ── Clôture de la période ───────────────────────────────────────────────

    @action(detail=True, methods=['post'], url_path='enregistrer-resultat')
    def enregistrer_resultat(self, request, pk=None):
        """Figure D5 — [note ≥ 70/100] → concluante (RG5)."""
        periode = self.get_object()
        formulaire = ResultatPeriodeEssaiSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Données invalides.', details=formulaire.errors)
        try:
            periode.enregistrerResultat(
                note=formulaire.validated_data['note'],
                evaluateur=request.user,
                avisChefUnite=formulaire.validated_data.get('avisChefUnite', ''),
                avisMentor=formulaire.validated_data.get('avisMentor', ''),
            )
        except ErreurModele as exception:
            return erreur('cloture_refusee', ' '.join(exception.messages))
        return Response(PeriodeEssaiSerializer(periode).data)

    # ── RG3 — Alerte à J-14 ─────────────────────────────────────────────────

    @action(detail=False, methods=['get'], url_path='a-evaluer')
    def a_evaluer(self, request):
        """
        RG3 — périodes d'essai dont l'évaluation est due (à J-14 ou moins).
        Alimente le tableau de bord du chef d'unité.
        """
        utilisateur = request.user
        unite = None if utilisateur.estAdministrateur else utilisateur.unite
        periodes = services.essais_a_evaluer(unite)
        donnees = PeriodeEssaiSerializer(periodes, many=True).data
        return Response({'count': len(donnees), 'results': donnees})


# =============================================================================
# UC8 / UC9 — Mentorat (DS03, DS04)
# =============================================================================

class VueMentorat(viewsets.ModelViewSet):
    """
    Affectation d'un mentor (UC8, chef d'unité) et évaluation du mentorat
    (UC9, mentor).
    """

    serializer_class = MentoratSerializer
    queryset = Mentorat.objects.none()

    def get_queryset(self):
        utilisateur = self.request.user
        qs = Mentorat.objects.select_related(
            'mentore', 'mentore__unite', 'mentor', 'chefUnite',
        )
        if not peut_tout_voir(utilisateur):
            # RG15 — l'agent ne voit que ses propres mentorats.
            qs = qs.filter(mentore=utilisateur)
        elif utilisateur.aRole(LibelleRole.MENTOR) and not (
            utilisateur.estAdministrateur or utilisateur.estApprobateur
        ):
            # Un mentor voit ses mentorés, et ses propres mentorats.
            qs = qs.filter(Q(mentor=utilisateur) | Q(mentore=utilisateur))
        elif not utilisateur.estAdministrateur:
            # Les autres rôles d'encadrement suivent leur unité, comme sur les
            # écrans « Comptes et dossiers » et « Carnets ARCEP ».
            qs = qs.filter(mentore__unite=utilisateur.unite)
        agent = self.request.query_params.get('agent')
        if agent:
            qs = qs.filter(mentore_id=agent)
        return qs.order_by('-dateDebut')

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'mentors_disponibles'):
            return [EstAuthentifieEtActif()]
        if self.action == 'evaluer':
            # UC9 — l'évaluation du mentorat est le fait du mentor.
            return [MentorRequis()]
        # UC8 — l'affectation est le fait du chef d'unité.
        return [ChefUniteRequis()]

    # ── UC8 — Affecter un mentor (DS03) ─────────────────────────────────────

    @action(detail=False, methods=['get'], url_path='mentors-disponibles')
    def mentors_disponibles(self, request):
        """DS03 — listerParRole("Mentor") : les mentors de l'unité."""
        utilisateur = request.user
        unite = None if utilisateur.estAdministrateur else utilisateur.unite
        mentors = Utilisateur.listerParRole(LibelleRole.MENTOR, unite=unite)
        return Response([
            {
                'id': mentor.id,
                'matricule': mentor.matricule,
                'nomComplet': mentor.nomComplet,
                'unite': mentor.unite.code if mentor.unite_id else None,
            }
            for mentor in mentors
        ])

    @action(detail=False, methods=['post'], url_path='affecter')
    def affecter(self, request):
        """
        DS03 — affecterMentor(idAgent, idMentor, dateDebut).

        RG8 — refus si l'agent n'a aucune période d'essai concluante.
        RG19 — refus s'il a déjà un mentorat en cours.
        """
        agent_id = request.data.get('agent')
        formulaire = AffectationMentorSerializer(data=request.data)
        if not agent_id or not formulaire.is_valid():
            return erreur(
                'donnees_invalides', "Agent, mentor, date de début et objectifs sont requis.",
                details=formulaire.errors,
            )

        agent = Utilisateur.objects.filter(pk=agent_id).first()
        mentor = Utilisateur.objects.filter(pk=formulaire.validated_data['mentor']).first()
        if agent is None or mentor is None:
            return erreur('introuvable', 'Agent ou mentor introuvable.',
                          http=status.HTTP_404_NOT_FOUND)
        if not mentor.aRole(LibelleRole.MENTOR):
            return erreur('role_invalide', "L'utilisateur choisi n'a pas le rôle Mentor.")

        mentorat = Mentorat(
            mentore=agent,
            mentor=mentor,
            dateDebut=formulaire.validated_data['dateDebut'],
            objectifs=formulaire.validated_data['objectifs'],
            chefUnite=request.user,
        )
        try:
            mentorat.save()   # save() appelle clean() : RG8 et RG19
        except ErreurModele as exception:
            return erreur('affectation_refusee', ' '.join(exception.messages))
        return Response(
            MentoratSerializer(mentorat).data, status=status.HTTP_201_CREATED,
        )

    # ── UC9 — Évaluer le mentorat (DS04) ────────────────────────────────────

    @action(detail=True, methods=['post'], url_path='evaluer')
    def evaluer(self, request, pk=None):
        """DS04 — enregistrerEvaluation(note, appréciation) → calculerResultat()."""
        mentorat = self.get_object()
        if mentorat.mentor_id != request.user.pk and not request.user.estAdministrateur:
            return erreur(
                'acces_refuse', "Seul le mentor désigné peut évaluer ce mentorat.",
                http=status.HTTP_403_FORBIDDEN,
            )
        formulaire = EvaluationMentoratSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Données invalides.', details=formulaire.errors)
        try:
            mentorat.enregistrerEvaluation(
                note=formulaire.validated_data['note'],
                appreciation=formulaire.validated_data.get('appreciation', ''),
            )
        except ErreurModele as exception:
            return erreur('evaluation_refusee', ' '.join(exception.messages))
        return Response(MentoratSerializer(mentorat).data)

    @action(detail=True, methods=['get'], url_path='details')
    def details(self, request, pk=None):
        """DS04 — getDetails()."""
        return Response(self.get_object().getDetails())


# =============================================================================
# UC10 / UC11 — Formations, stages et qualification (DS05, DS06)
# =============================================================================

class VueFormation(viewsets.ModelViewSet):
    """
    Liste et formulaire des formations d'un agent (UC10), et enregistrement
    du résultat de qualification EAMAC (UC11).
    """

    serializer_class = FormationSerializer
    queryset = Formation.objects.none()

    def get_queryset(self):
        qs = Formation.objects.select_related(
            'agent', 'agent__unite', 'specialite',
        ).prefetch_related('qualification')
        qs = restreindre_a_l_unite(qs, self.request.user)
        agent = self.request.query_params.get('agent')
        if agent:
            qs = qs.filter(agent_id=agent)
        type_formation = self.request.query_params.get('type')
        if type_formation:
            qs = qs.filter(type=type_formation)
        return qs.order_by('-dateDebut')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [EstAuthentifieEtActif()]
        if self.action == 'enregistrer_resultat':
            # UC11 — le résultat EAMAC est enregistré par l'évaluateur.
            return [EvaluateurRequis()]
        # UC10 — formations et stages sont enregistrés par l'instructeur.
        return [InstructeurRequis()]

    # ── UC11 — Résultat EAMAC (DS06) ────────────────────────────────────────

    @action(detail=True, methods=['post'], url_path='enregistrer-resultat')
    def enregistrer_resultat(self, request, pk=None):
        """
        DS06 — enregistrerResultat(résultat) ; si admis et formation
        qualifiante, création de la Qualification et calcul de l'échéance de
        maintien (RG20).
        """
        formation = self.get_object()
        formulaire = ResultatFormationSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Données invalides.', details=formulaire.errors)

        admis = formulaire.validated_data['resultat']
        formation.enregistrerResultat(admis)

        corps = {'formation': FormationSerializer(formation).data, 'qualification': None}

        if not admis:
            return Response(corps)

        if not formation.estQualifiante:
            # RG9 — une formation de maintien réussie repousse l'échéance.
            if formation.type == TypeFormation.MAINTIEN:
                qualification = (
                    Qualification.objects
                    .filter(formation__agent=formation.agent)
                    .order_by('-dateEcheanceMaintien')
                    .first()
                )
                if qualification is not None:
                    qualification.enregistrerMaintien(
                        formulaire.validated_data.get('dateObtention') or formation.dateFin
                    )
                    corps['qualification'] = QualificationSerializer(qualification).data
            return Response(corps)

        # Formation qualifiante admise → création de la qualification (RG20).
        dateObtention = (
            formulaire.validated_data.get('dateObtention')
            or formation.dateFin
        )
        qualification, _creee = Qualification.objects.get_or_create(
            formation=formation,
            defaults={'dateObtention': dateObtention},
        )
        if not _creee:
            qualification.dateObtention = dateObtention
            qualification.calculerEcheanceMaintien()
            qualification.save()
        corps['qualification'] = QualificationSerializer(qualification).data
        return Response(corps)


class VueQualification(viewsets.ReadOnlyModelViewSet):
    """
    UC12 — Suivre les échéances de maintien (DS17).

    listerParUnite(unité) → trierParEcheance() → liste des échéances.
    """

    serializer_class = QualificationSerializer
    # Jamais consulte a l'execution (get_queryset le remplace) ; present
    # pour que le schema OpenAPI type le parametre de chemin `id` en
    # entier, au lieu de le deduire d'un get_queryset() qui echoue hors
    # requete.
    queryset = Qualification.objects.none()

    def get_queryset(self):
        utilisateur = self.request.user
        if peut_tout_voir(utilisateur):
            unite = None if utilisateur.estAdministrateur else utilisateur.unite
            return Qualification.listerParUnite(unite)
        # RG15 — l'agent ne voit que sa propre qualification.
        return Qualification.listerParUnite().filter(formation__agent=utilisateur)

    def get_permissions(self):
        return [EstAuthentifieEtActif()]

    @action(detail=False, methods=['get'], url_path='echeances')
    def echeances(self, request):
        """RG20 — échéances à moins de 3 mois, triées par échéance."""
        utilisateur = request.user
        if peut_tout_voir(utilisateur):
            unite = None if utilisateur.estAdministrateur else utilisateur.unite
            proches = services.maintiens_a_prevoir(unite)
        else:
            # RG15 — un agent ne voit que sa propre échéance. La garde de
            # `get_queryset()` ne s'appliquait pas ici : cette action
            # interroge le service directement, et renvoyait donc à tout
            # agent les échéances de son unité entière.
            proches = services.maintiens_a_prevoir().filter(
                formation__agent=utilisateur,
            )
        donnees = QualificationSerializer(proches, many=True).data
        return Response({'count': len(donnees), 'results': donnees})


# =============================================================================
# UC26 — Pièces du dossier (DS14)
# =============================================================================

class VuePieceDossier(viewsets.ModelViewSet):
    """
    Téléversement et liste des pièces du dossier de l'agent.

    RG24 — un fichier de plus de 5 Mo est refusé.
    RG15 — un agent ne voit et ne dépose que ses propres pièces.
    """

    serializer_class = PieceDossierSerializer
    permission_classes = [EstAuthentifieEtActif]
    queryset = PieceDossier.objects.none()

    def get_queryset(self):
        qs = PieceDossier.objects.select_related('agent', 'agent__unite')
        qs = restreindre_a_l_unite(qs, self.request.user)
        agent = self.request.query_params.get('agent')
        if agent:
            qs = qs.filter(agent_id=agent)
        return qs.order_by('-dateDepot')

    def create(self, request, *args, **kwargs):
        """
        DS14 — deposerPiece(typePiece, fichier) → verifierFichier(fichier).

        L'agent dépose dans son propre dossier ; un administrateur peut
        déposer pour un agent en précisant `agent`.
        """
        formulaire = self.get_serializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('fichier_refuse', 'Dépôt refusé.', details=formulaire.errors)

        agent = request.user
        if request.user.estAdministrateur and request.data.get('agent'):
            agent = Utilisateur.objects.filter(pk=request.data['agent']).first() or request.user

        piece = formulaire.save(agent=agent)
        return Response(
            PieceDossierSerializer(piece).data, status=status.HTTP_201_CREATED,
        )

    # ── Téléchargement contrôlé ──────────────────────────────────────────────

    @action(detail=True, methods=['get'], url_path='telecharger')
    def telecharger(self, request, pk=None):
        """
        Sert la pièce après contrôle d'accès.

        **Pourquoi cette action existe.** Le sérialiseur publiait l'adresse du
        fichier sous `/media/`, et l'écran en faisait un lien direct. Or rien
        ne garde `/media/` : en développement Django le sert à qui le demande,
        sans session ; en exploitation Nginx n'en sert rien du tout, et le
        lien tombait en 404. Un certificat médical ne se range pas derrière
        une adresse devinable — les noms de fichiers suivent l'identifiant de
        l'agent, donc ils se devinent.

        Le contrôle d'accès est celui de `get_queryset()` : RG15 y restreint
        déjà la liste aux pièces que l'appelant a le droit de voir, donc la
        pièce d'un autre agent répond 404 au lieu d'être téléchargeable.
        """
        piece = self.get_object()

        if not piece.fichier:
            return erreur(
                'fichier_absent',
                "Cette pièce n'a pas de fichier joint : il n'y a rien à "
                'télécharger.',
                http=status.HTTP_404_NOT_FOUND,
            )

        return FileResponse(
            piece.fichier.open('rb'), as_attachment=True,
            filename=os.path.basename(piece.fichier.name),
        )

    def destroy(self, request, *args, **kwargs):
        piece = self.get_object()
        # RG15 — on ne supprime que ses propres pièces.
        if piece.agent_id != request.user.pk and not request.user.estAdministrateur:
            return erreur(
                'acces_refuse', "Vous ne pouvez retirer que vos propres pièces.",
                http=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)


# =============================================================================
# Parcours d'un agent, et listes de référence
# =============================================================================

# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema(responses={200: OpenApiTypes.OBJECT})
class VueResumeParcours(APIView):
    """
    Vue d'ensemble du parcours d'un agent (RG14 : l'étape est déduite).
    """

    permission_classes = [EstAuthentifieEtActif]

    def get(self, request, agent_id=None):
        if agent_id is None:
            agent = request.user
        else:
            agent = Utilisateur.objects.filter(pk=agent_id).first()
            if agent is None:
                return erreur('introuvable', 'Agent introuvable.',
                              http=status.HTTP_404_NOT_FOUND)
            # RG15 — un agent ne consulte que son propre parcours.
            if agent.pk != request.user.pk and not peut_tout_voir(request.user):
                return erreur('acces_refuse', "Accès refusé.",
                              http=status.HTTP_403_FORBIDDEN)
        return Response(services.resume_parcours(agent))


# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema(responses={200: OpenApiTypes.OBJECT})
class VueEnumerationsParcours(APIView):
    """Valeurs des listes déroulantes du module."""

    permission_classes = [EstAuthentifieEtActif]

    def get(self, request):
        return Response(enumerations())


class VueSpecialite(viewsets.ModelViewSet):
    """Spécialités — hors spécification, conservées (AUDIT.md §5)."""

    serializer_class = SpecialiteSerializer
    queryset = Specialite.objects.all().order_by('code')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [EstAuthentifieEtActif()]
        return [role_requis(LibelleRole.ADMINISTRATEUR, LibelleRole.INSTRUCTEUR)()]
