"""
Vues API du module « evaluations ».

  UC13 Gérer la banque de questions ... DS07 → VueQuestion
  UC14 Générer une évaluation ......... DS08 → VueEvaluation.generer
  UC15 Composer une évaluation ........ DS09 → VueComposition
  UC16 Valider la correction .......... DS10 → VueCopie.valider
  UC17 Donner un avis ................. DS11 → VueCopie.donner_avis
  UC18 Consulter ses notes ............       → VueCopie (filtrée par agent)
       Télécharger sa copie corrigée .       → VueCopie.telecharger

ENF2 — la banque de questions et la génération sont réservées à l'évaluateur.
RG15 — un agent ne voit que ses propres copies.
"""

from django.core.exceptions import ValidationError as ErreurModele
from django.http import FileResponse
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.comptes.permissions import EstAuthentifieEtActif, EvaluateurRequis
from apps.comptes.views import erreur

from .models import (
    AvisCorrection,
    BanqueInsuffisante,
    Copie,
    Evaluation,
    Question,
    StatutCopie,
)
from .serializers import (
    AvisCorrectionSerializer,
    CopieCorrectionSerializer,
    CopieSerializer,
    EnregistrementReponsesSerializer,
    EvaluationDetailSerializer,
    EvaluationSerializer,
    GenerationEvaluationSerializer,
    QuestionEcritureSerializer,
    QuestionSerializer,
    QuestionSujetSerializer,
    ReponseSujetSerializer,
    ValidationCorrectionSerializer,
    enumerations,
)


# =============================================================================
# UC13 — Gérer la banque de questions (DS07)
# =============================================================================

class VueQuestion(viewsets.ModelViewSet):
    """
    Liste filtrable et formulaire de question (UC13).

    RG11 — modifier une question **déjà utilisée** ne l'écrase pas : une
    nouvelle version est créée et l'ancienne est désactivée. La réponse
    renvoie donc la nouvelle question, avec un `version` incrémenté.
    """

    permission_classes = [EvaluateurRequis]

    def get_queryset(self):
        qs = Question.objects.select_related('concepteur').prefetch_related(
            'propositions', 'evaluations',
        )
        parametres = self.request.query_params

        recherche = parametres.get('recherche')
        if recherche:
            qs = qs.filter(Q(enonce__icontains=recherche))
        if parametres.get('type'):
            qs = qs.filter(type=parametres['type'])
        if parametres.get('difficulte'):
            qs = qs.filter(difficulte=parametres['difficulte'])
        # Par défaut, la banque n'affiche que les questions actives :
        # les versions remplacées restent accessibles via ?active=false.
        actif = parametres.get('active')
        if actif in ('true', 'false'):
            qs = qs.filter(active=(actif == 'true'))
        elif actif != 'toutes':
            qs = qs.filter(active=True)

        return qs.order_by('-dateCreation', '-id')

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return QuestionEcritureSerializer
        return QuestionSerializer

    def create(self, request, *args, **kwargs):
        formulaire = self.get_serializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Question invalide.', details=formulaire.errors)
        question = formulaire.save()
        return Response(
            QuestionSerializer(question).data, status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        """RG11 — crée une nouvelle version si la question a déjà servi."""
        instance = self.get_object()
        etaitUtilisee = instance.estUtilisee

        formulaire = self.get_serializer(
            instance, data=request.data, partial=kwargs.pop('partial', False),
        )
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Question invalide.', details=formulaire.errors)
        question = formulaire.save()

        corps = QuestionSerializer(question).data
        corps['nouvelleVersionCreee'] = etaitUtilisee
        if etaitUtilisee:
            corps['versionPrecedente'] = instance.pk
        return Response(corps)

    def destroy(self, request, *args, **kwargs):
        """
        Une question utilisée ne se supprime pas : elle se désactive, pour que
        les copies déjà composées restent lisibles (RG11).
        """
        question = self.get_object()
        if question.estUtilisee:
            question.active = False
            question.save(update_fields=['active'])
            return Response(QuestionSerializer(question).data)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'], url_path='desactiver')
    def desactiver(self, request, pk=None):
        question = self.get_object()
        question.active = False
        question.save(update_fields=['active'])
        return Response(QuestionSerializer(question).data)

    @action(detail=True, methods=['post'], url_path='reactiver')
    def reactiver(self, request, pk=None):
        question = self.get_object()
        question.active = True
        question.save(update_fields=['active'])
        return Response(QuestionSerializer(question).data)

    @action(detail=True, methods=['get'], url_path='versions')
    def versions(self, request, pk=None):
        """Toutes les versions d'une même question, pour la traçabilité (RG11)."""
        question = self.get_object()
        famille = Question.objects.filter(
            enonce=question.enonce,
        ).order_by('version') if question.version == 1 else Question.objects.filter(
            Q(pk=question.pk) | Q(enonce=question.enonce),
        ).order_by('version')
        return Response(QuestionSerializer(famille, many=True).data)

    @action(detail=False, methods=['get'], url_path='statistiques')
    def statistiques(self, request):
        """
        État de la banque, par type et par difficulté.

        Sert à l'écran UC14 : l'évaluateur voit immédiatement si la banque
        suffit pour le tirage qu'il envisage (RG21).
        """
        actives = Question.objects.filter(active=True)
        parType = {}
        for typeQuestion, libelle in Question._meta.get_field('type').choices:
            parType[typeQuestion] = {
                'libelle': str(libelle),
                'total': actives.filter(type=typeQuestion).count(),
            }
        parDifficulte = {
            niveau: actives.filter(difficulte=niveau).count() for niveau in range(1, 6)
        }
        return Response({
            'totalActives': actives.count(),
            'totalInactives': Question.objects.filter(active=False).count(),
            'parType': parType,
            'parDifficulte': parDifficulte,
        })


# =============================================================================
# UC14 — Générer une évaluation (DS08)
# =============================================================================

class VueEvaluation(viewsets.ModelViewSet):
    """
    Génération et consultation des évaluations.

    RG21 — le tirage est sans remise, et une banque insuffisante donne une
    erreur explicite plutôt qu'une évaluation incomplète.
    RG4 — une évaluation d'essai couvre les trois parties.
    """

    def get_queryset(self):
        qs = Evaluation.objects.select_related('concepteur').prefetch_related('questions')
        parametres = self.request.query_params
        if parametres.get('type'):
            qs = qs.filter(type=parametres['type'])
        return qs.order_by('-dateHeureDebut')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return EvaluationDetailSerializer
        return EvaluationSerializer

    def get_permissions(self):
        # `ouverte` renseigne l'agent sur l'accessibilité de l'évaluation
        # (RG23) et sur le fait qu'il ait déjà composé (RG18) : il doit donc
        # pouvoir l'appeler. Le sujet lui-même (`questions`) reste réservé à
        # l'évaluateur ; la composition est l'objet du lot 4.
        if self.action in ('list', 'retrieve', 'ouverte'):
            return [EstAuthentifieEtActif()]
        return [EvaluateurRequis()]

    @action(detail=False, methods=['post'], url_path='generer')
    def generer(self, request):
        """
        DS08 — parametrer(…) → selectionner(…) → create Evaluation
        → ajouterQuestions(liste).
        """
        formulaire = GenerationEvaluationSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Paramètres invalides.',
                          details=formulaire.errors)

        parametres = formulaire.validated_data

        # RG21 — le tirage précède la création : si la banque est insuffisante,
        # aucune évaluation vide n'est laissée en base.
        try:
            questions = Question.selectionner(
                typeEvaluation=parametres['type'],
                nombreQuestions=parametres['nombreQuestions'],
                difficulte=parametres.get('difficulte'),
            )
        except BanqueInsuffisante as exception:
            return erreur('banque_insuffisante', ' '.join(exception.messages))
        except ErreurModele as exception:
            return erreur('tirage_impossible', ' '.join(exception.messages))

        evaluation = Evaluation.objects.create(
            type=parametres['type'],
            intitule=parametres.get('intitule', ''),
            dateHeureDebut=parametres['dateHeureDebut'],
            dateHeureFin=parametres['dateHeureFin'],
            # RG23 — la durée de l'épreuve est celle du créneau que
            # l'évaluateur vient de régler. Elle était fixée à soixante
            # minutes quoi qu'il arrive, et personne ne la lisait : le
            # décompte de l'écran de composition et la soumission d'office
            # se règlent tous deux sur `dateHeureFin`. Un champ qui ment
            # est pire qu'un champ absent.
            dureeMinutes=max(1, int((
                parametres['dateHeureFin'] - parametres['dateHeureDebut']
            ).total_seconds() // 60)),
            concepteur=request.user,
        )
        evaluation.ajouterQuestions(questions)

        return Response(
            EvaluationDetailSerializer(evaluation).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['get'], url_path='questions')
    def questions_de_levaluation(self, request, pk=None):
        """DS09 — getQuestions() : sujet présenté à l'agent (lot 4)."""
        evaluation = self.get_object()
        return Response(QuestionSerializer(evaluation.getQuestions(), many=True).data)

    @action(detail=True, methods=['get'], url_path='ouverte')
    def ouverte(self, request, pk=None):
        """RG23 — l'évaluation est-elle accessible en ce moment ?"""
        evaluation = self.get_object()
        return Response({
            'ouverte': evaluation.estOuverte(),
            'etat': evaluation.libelleEtat,
            'dateHeureDebut': evaluation.dateHeureDebut,
            'dateHeureFin': evaluation.dateHeureFin,
            # RG18 — l'agent a-t-il déjà composé ?
            'dejaCompose': evaluation.aDejaCompose(request.user),
        })


# =============================================================================
# UC15 — Composer une évaluation (DS09)
# =============================================================================

def soumettre_copies_expirees(evaluation=None):
    """
    RG23 — soumission automatique à l'heure de fin.

    Toute copie encore en cours de composition sur une évaluation dont le
    créneau est passé est soumise, puis corrigée automatiquement. La fonction
    est appelée paresseusement à chaque accès au module, et par la commande
    `soumettre_copies_expirees` que le planificateur du serveur lance
    régulièrement.
    """
    copies = Copie.objects.filter(
        statut=StatutCopie.EN_COURS,
        evaluation__dateHeureFin__lt=timezone.now(),
    ).select_related('evaluation')
    if evaluation is not None:
        copies = copies.filter(evaluation=evaluation)

    soumises = 0
    for copie in copies:
        try:
            copie.soumettre(automatique=True)
            soumises += 1
        except ErreurModele:
            continue
    return soumises


# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema_view(
    get=extend_schema(responses={200: OpenApiTypes.OBJECT}),
    post=extend_schema(request=OpenApiTypes.OBJECT,
                       responses={200: OpenApiTypes.OBJECT}),
    put=extend_schema(request=OpenApiTypes.OBJECT,
                      responses={200: OpenApiTypes.OBJECT}),
)
class VueComposition(APIView):
    """
    DS09 — Composer une évaluation.

    ouvrirEvaluation(idEvaluation) → verifierAcces(agent) → getQuestions()
    → soumettre(réponses) → create Copie → corrigerAutomatiquement().

    RG23 — l'accès est refusé hors du créneau d'ouverture.
    RG18 — l'accès est refusé si l'agent a déjà composé.
    """

    permission_classes = [EstAuthentifieEtActif]

    def get(self, request, evaluation_id):
        """Ouvre le sujet, ou explique le refus (DS09, fragment alt)."""
        evaluation = self._evaluation(evaluation_id)
        if evaluation is None:
            return erreur('introuvable', 'Évaluation introuvable.',
                          http=status.HTTP_404_NOT_FOUND)

        soumettre_copies_expirees(evaluation)
        refus = self._verifier_acces(evaluation, request.user)
        if refus is not None:
            return refus

        copie = self._copie_en_cours(evaluation, request.user)
        return Response({
            'evaluation': EvaluationSerializer(evaluation).data,
            'copie': CopieSerializer(copie).data,
            'questions': QuestionSujetSerializer(
                evaluation.getQuestions(), many=True,
            ).data,
            'reponses': ReponseSujetSerializer(
                copie.reponses.prefetch_related('propositions'), many=True,
            ).data,
            # Le compte à rebours de l'écran s'aligne sur l'heure de fin.
            'dateHeureFin': evaluation.dateHeureFin,
            'secondesRestantes': max(
                0, int((evaluation.dateHeureFin - timezone.now()).total_seconds()),
            ),
        })

    def post(self, request, evaluation_id):
        """RG23 — sauvegarde périodique des réponses."""
        evaluation = self._evaluation(evaluation_id)
        if evaluation is None:
            return erreur('introuvable', 'Évaluation introuvable.',
                          http=status.HTTP_404_NOT_FOUND)

        soumettre_copies_expirees(evaluation)
        refus = self._verifier_acces(evaluation, request.user)
        if refus is not None:
            return refus

        formulaire = EnregistrementReponsesSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Réponses invalides.',
                          details=formulaire.errors)

        copie = self._copie_en_cours(evaluation, request.user)
        try:
            enregistrees = copie.enregistrerReponses(formulaire.validated_data['reponses'])
        except ErreurModele as exception:
            return erreur('enregistrement_refuse', ' '.join(exception.messages))
        return Response({'reponsesEnregistrees': enregistrees})

    # ── Soumission ──────────────────────────────────────────────────────────

    def put(self, request, evaluation_id):
        """
        DS09 — soumettre(réponses) : enregistre une dernière fois puis soumet.
        La correction automatique suit immédiatement (figure D6).
        """
        evaluation = self._evaluation(evaluation_id)
        if evaluation is None:
            return erreur('introuvable', 'Évaluation introuvable.',
                          http=status.HTTP_404_NOT_FOUND)

        copie = Copie.objects.filter(evaluation=evaluation, agent=request.user).first()
        if copie is None:
            return erreur('aucune_copie', "Aucune composition en cours.")
        if copie.statut != StatutCopie.EN_COURS:
            return erreur(
                'deja_soumise',
                "Cette évaluation a déjà été composée.",
            )

        # Les dernières réponses accompagnent souvent la soumission.
        if request.data.get('reponses'):
            formulaire = EnregistrementReponsesSerializer(data=request.data)
            if formulaire.is_valid():
                copie.enregistrerReponses(formulaire.validated_data['reponses'])

        try:
            copie.soumettre()
        except ErreurModele as exception:
            return erreur('soumission_refusee', ' '.join(exception.messages))

        return Response({
            'copie': CopieSerializer(copie).data,
            # RG16 — la note provisoire n'est pas communiquée à l'agent.
            'message': "Copie soumise. Votre note vous sera communiquée "
                       "après validation par l'évaluateur.",
        })

    # ── Utilitaires ─────────────────────────────────────────────────────────

    @staticmethod
    def _evaluation(evaluation_id):
        return Evaluation.objects.filter(pk=evaluation_id).first()

    @staticmethod
    def _verifier_acces(evaluation, agent):
        """DS09 — verifierAcces(agent) : RG23 puis RG18."""
        if not evaluation.estOuverte():
            return erreur(
                'hors_horaire',
                f"L'évaluation n'est pas accessible : elle est "
                f"{evaluation.libelleEtat.lower()}.",
                http=status.HTTP_403_FORBIDDEN,
            )
        copie = Copie.objects.filter(evaluation=evaluation, agent=agent).first()
        if copie is not None and copie.statut != StatutCopie.EN_COURS:
            return erreur(
                'deja_composee',
                "Vous avez déjà composé cette évaluation.",
                http=status.HTTP_403_FORBIDDEN,
            )
        return None

    @staticmethod
    def _copie_en_cours(evaluation, agent):
        copie, _creee = Copie.objects.get_or_create(evaluation=evaluation, agent=agent)
        return copie


# =============================================================================
# UC16 / UC17 / UC18 — Copies, validation et avis (DS10, DS11)
# =============================================================================

class VueCopie(viewsets.ReadOnlyModelViewSet):
    """
    Consultation des copies (UC18 pour l'agent), validation de la correction
    (UC16, évaluateur) et avis sur une correction (UC17, approbateur).

    RG15 — un agent ne voit que ses propres copies.
    RG16 — le sérialiseur de l'agent masque la note tant que la copie n'est
    pas validée.
    """

    permission_classes = [EstAuthentifieEtActif]
    # Jamais consulte a l'execution (get_queryset le remplace) ; present
    # pour que le schema OpenAPI type le parametre de chemin `id` en
    # entier, au lieu de le deduire d'un get_queryset() qui echoue hors
    # requete.
    queryset = Copie.objects.none()

    def get_queryset(self):
        soumettre_copies_expirees()
        utilisateur = self.request.user
        base = Copie.objects.select_related(
            'evaluation', 'agent', 'correcteur',
        ).prefetch_related('avis')

        if self._voit_toutes_les_copies(utilisateur):
            # L'évaluateur corrige les copies **de son unité** : même
            # cantonnement que les écrans « Comptes et dossiers », « Carnets
            # ARCEP » et, depuis le 31 décembre 2026, « Périodes d'essai »,
            # « Mentorats » et « Formations ». L'administrateur voit tout
            # (ENF2).
            qs = base.all() if utilisateur.estAdministrateur else base.filter(
                agent__unite=utilisateur.unite,
            )
            agent = self.request.query_params.get('agent')
            if agent:
                qs = qs.filter(agent_id=agent)
        else:
            # RG15 — l'agent n'accède qu'à ses propres copies.
            qs = base.filter(agent=utilisateur)

        statut = self.request.query_params.get('statut')
        if statut:
            qs = qs.filter(statut=statut)
        evaluation = self.request.query_params.get('evaluation')
        if evaluation:
            qs = qs.filter(evaluation_id=evaluation)
        return qs.order_by('-dateSoumission', '-dateDebut')

    @staticmethod
    def _voit_toutes_les_copies(utilisateur) -> bool:
        # Hors requête (génération du schéma OpenAPI), aucun utilisateur n'est
        # authentifié : on retient alors le sérialiseur le plus restreint.
        if not getattr(utilisateur, 'is_authenticated', False):
            return False
        return (
            utilisateur.estAdministrateur
            or utilisateur.estApprobateur
            or utilisateur.aRole('evaluateur')
        )

    def get_serializer_class(self):
        if self._voit_toutes_les_copies(getattr(self.request, 'user', None)):
            return CopieCorrectionSerializer
        # RG16 — l'agent ne voit ni la note provisoire, ni la note finale
        # avant validation.
        return CopieSerializer

    # ── UC16 — Valider la correction (DS10) ─────────────────────────────────

    @action(detail=True, methods=['get'], url_path='details')
    def details(self, request, pk=None):
        """DS10 — getDetails() : réponses et note provisoire."""
        copie = self.get_object()
        if not self._voit_toutes_les_copies(request.user):
            return erreur(
                'acces_refuse',
                "Le détail d'une copie est réservé au correcteur.",
                http=status.HTTP_403_FORBIDDEN,
            )
        return Response(copie.getDetails())

    @action(detail=True, methods=['post'], url_path='valider',
            permission_classes=[EvaluateurRequis])
    def valider(self, request, pk=None):
        """
        DS10 — validerCorrection(idCopie, note) → valider(note, évaluateur)
        → calculerResultat().
        """
        copie = self.get_object()
        formulaire = ValidationCorrectionSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Note invalide.', details=formulaire.errors)

        try:
            copie.valider(
                note=formulaire.validated_data.get('note'),
                evaluateur=request.user,
            )
        except ErreurModele as exception:
            return erreur('validation_refusee', ' '.join(exception.messages))

        return Response(CopieCorrectionSerializer(copie).data)

    @action(detail=True, methods=['post'], url_path='corriger',
            permission_classes=[EvaluateurRequis])
    def corriger(self, request, pk=None):
        """Relance la correction automatique d'une copie soumise."""
        copie = self.get_object()
        try:
            note = copie.corrigerAutomatiquement()
        except ErreurModele as exception:
            return erreur('correction_refusee', ' '.join(exception.messages))
        return Response({
            'noteProvisoire': note,
            'copie': CopieCorrectionSerializer(copie).data,
        })

    # ── UC17 — Donner un avis (DS11) ────────────────────────────────────────

    @action(detail=True, methods=['get', 'post'], url_path='avis',
            permission_classes=[EstAuthentifieEtActif])
    def avis(self, request, pk=None):
        """
        DS11 — donnerAvis(idCopie, commentaire).

        L'avis est consultatif : il ne change ni la note, ni le statut.
        """
        copie = self.get_object()

        if request.method == 'GET':
            # L'agent peut lire les avis portés sur sa propre copie, mais le
            # sérialiseur en retire le nom de l'approbateur : l'avis éclaire la
            # note, il ne désigne pas qui l'a portée.
            return Response(
                AvisCorrectionSerializer(
                    copie.avis.all(), many=True,
                    context={'request': request, 'view': self},
                ).data
            )

        if not (request.user.estApprobateur or request.user.estAdministrateur):
            return erreur(
                'acces_refuse',
                "Seul un approbateur (chef d'unité ou responsable) peut "
                "donner un avis sur une correction.",
                http=status.HTTP_403_FORBIDDEN,
            )

        formulaire = AvisCorrectionSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', 'Avis invalide.', details=formulaire.errors)

        avis = AvisCorrection.objects.create(
            copie=copie,
            approbateur=request.user,
            commentaire=formulaire.validated_data['commentaire'],
        )
        return Response(
            AvisCorrectionSerializer(
                avis, context={'request': request, 'view': self},
            ).data,
            status=status.HTTP_201_CREATED,
        )

    # ── UC18 — Consulter ses notes ──────────────────────────────────────────

    @action(detail=False, methods=['get'], url_path='mes-notes')
    def mes_notes(self, request):
        """
        UC18 — liste des copies **validées** de l'agent.

        RG16 — seules les copies validées portent une note communicable.
        """
        soumettre_copies_expirees()
        copies = Copie.objects.filter(
            agent=request.user, statut=StatutCopie.VALIDEE,
        ).select_related('evaluation').order_by('-dateSoumission')
        return Response({
            'count': copies.count(),
            'results': CopieSerializer(copies, many=True).data,
        })

    @action(detail=True, methods=['get'], url_path='telecharger')
    def telecharger(self, request, pk=None):
        """
        UC18 — téléchargement de la **copie corrigée**, pour impression et
        signature (EF27).

        Même règle que RG17 pour les documents : une copie qui n'est pas
        validée n'est pas téléchargeable — avant la validation la note n'est
        pas définitive (RG16). La copie n'est pas stockée sous forme de
        fichier : le PDF est édité à la demande.

        RG15 — `get_queryset()` limite déjà l'agent à ses propres copies :
        une copie qui n'est pas la sienne répond 404.

        **Deux éditions.** L'agent reçoit sa note et, question par question, le
        numéro et la marque disant si sa réponse était juste — sans les
        énoncés, sans les réponses attendues et sans le nom de qui a corrigé.
        Le correcteur, l'approbateur et l'administrateur reçoivent l'édition
        complète, celle qui va au dossier.
        """
        from .canevas import engendrer_pdf

        copie = self.get_object()

        if not copie.telechargeable:
            return erreur(
                'copie_non_validee',
                f"Cette copie est « {copie.get_statut_display().lower()} » : "
                f"seule une copie dont la correction est validée peut être "
                f"téléchargée.",
                http=status.HTTP_403_FORBIDDEN,
            )

        nom, contenu = engendrer_pdf(
            copie, pour_agent=not self._voit_toutes_les_copies(request.user),
        )
        return FileResponse(
            contenu.open('rb'), as_attachment=True,
            filename=nom, content_type='application/pdf',
        )


# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema(responses={200: OpenApiTypes.OBJECT})
class VueEnumerationsEvaluations(APIView):
    """Valeurs des listes déroulantes du module."""

    permission_classes = [EstAuthentifieEtActif]

    def get(self, request):
        return Response(enumerations())
