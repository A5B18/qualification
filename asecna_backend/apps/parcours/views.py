"""
Vues API de l'application « parcours ».

LOT 1 : regroupe les vues de probation, mentoring et training (hors cours).
Leur mise en conformité avec DS02 à DS06 et DS14 relève du lot 2.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone

from apps.comptes.permissions import (
    ApprobateurRequis, EvaluateurRequis, EvaluateurOuInstructeurRequis,
    EvaluateurOuApprobateurRequis,
)
from .models import ProbationPeriod
from .serializers import ProbationPeriodSerializer


class ProbationPeriodViewSet(viewsets.ModelViewSet):
    """
    CRUD des périodes d'essai.

    Permissions :
      - Lecture : agent concerné, chef d'unité, admin
      - Création : chef d'unité ou admin
      - Finaliser avec score : EVALUATEUR (soumet le score, passe à PASSED/FAILED)
      - Valider le score : CHEF_UNITE/APPROBATEUR

    Actions supplémentaires :
      POST .../finalize/  → Évaluateur saisit le score → PASSED ou FAILED
      POST .../due/       → Liste des sessions dont l'évaluation est due (J-14)
    """
    serializer_class = ProbationPeriodSerializer
    # Jamais consulte a l'execution (get_queryset ci-dessous le remplace) ;
    # present pour que drf-spectacular type le parametre de chemin `id`
    # en entier au lieu de le deduire d'un get_queryset() qui echoue
    # hors requete.
    queryset = ProbationPeriod.objects.none()

    def get_queryset(self):
        user = self.request.user
        base = ProbationPeriod.objects.select_related('agent', 'evaluated_by')
        if (user.estAdministrateur or user.aRole('chefUnite')
                or user.estApprobateur or user.aRole('evaluateur')):
            qs = base.all()
        else:
            # Agent : uniquement ses propres périodes
            qs = base.filter(agent=user)
        # Filtres ?agent= / ?probation_status= utilisés par le frontend
        agent_id = self.request.query_params.get('agent')
        if agent_id:
            qs = qs.filter(agent_id=agent_id)
        probation_status = self.request.query_params.get('probation_status')
        if probation_status:
            qs = qs.filter(probation_status=probation_status)
        return qs.order_by('-start_date', '-id')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        if self.action == 'finalize':
            # L'évaluateur saisit le score et finalise
            return [IsAuthenticated(), EvaluateurRequis()]
        if self.action == 'evaluation_due':
            # Alerte J-14 : ouverte aux évaluateurs, chefs d'unité et approbateurs.
            # Avant, cette action retombait sur ApprobateurRequis et renvoyait
            # donc 403 aux EVALUATEURS, alors que le corps de la vue les autorise.
            return [IsAuthenticated(), EvaluateurOuApprobateurRequis()]
        # Création, mise à jour, suppression → chef d'unité ou admin
        return [IsAuthenticated(), ApprobateurRequis()]

    @action(detail=True, methods=['post'], url_path='finalize')
    def finalize(self, request, pk=None):
        """
        EVALUATEUR : saisit le score final et clôture la période d'essai.
        Règles métier :
          - Score >= 70 → PASSED (et met à jour le statut ProfilAgent vers MENTORED)
          - Score < 70  → FAILED (et déclenchement éventuel 2ème tentative ou RETIRED)
        Body : { score, unit_chief_comment, mentor_comment }
        """
        period = self.get_object()

        if period.probation_status != ProbationPeriod.ProbationStatus.IN_PROGRESS:
            return Response(
                {'error': {'code': 'bad_request',
                           'message': 'Seules les périodes en cours peuvent être finalisées.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        score = request.data.get('score')
        if score is None:
            return Response(
                {'error': {'code': 'bad_request', 'message': 'Le score est obligatoire.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            score = float(score)
        except (TypeError, ValueError):
            return Response(
                {'error': {'code': 'bad_request', 'message': 'Le score doit être un nombre.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not (0 <= score <= 100):
            return Response(
                {'error': {'code': 'bad_request', 'message': 'Le score doit être compris entre 0 et 100.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Appliquer les règles métier
        period.score = score
        period.evaluated_by = request.user
        period.actual_end_date = timezone.now().date()
        period.unit_chief_comment = request.data.get('unit_chief_comment', period.unit_chief_comment)
        period.mentor_comment = request.data.get('mentor_comment', period.mentor_comment)

        if score >= ProbationPeriod.PASSING_SCORE:
            # Réussite : 70/100 minimum
            period.probation_status = ProbationPeriod.ProbationStatus.PASSED
            # Mettre à jour le statut de l'agent → en attente de mentorat
            _update_agent_status_after_probation(period.agent, passed=True)
        else:
            period.probation_status = ProbationPeriod.ProbationStatus.FAILED
            if period.is_last_attempt:
                # 2ème tentative échouée → agent non retenu
                _update_agent_status_after_probation(period.agent, passed=False, final=True)

        period.save()
        return Response(ProbationPeriodSerializer(period).data)

    @action(detail=False, methods=['get'], url_path='evaluation-due')
    def evaluation_due(self, request):
        """
        Retourne les périodes d'essai dont l'évaluation est due (à J-14 ou moins).
        Réservé aux EVALUATEURS, CHEF_UNITE et ADMIN.
        """
        if not (request.user.estAdministrateur
                or request.user.aRole('evaluateur')
                or request.user.aRole('chefUnite')):
            return Response({'error': {'code': 'forbidden', 'message': 'Accès refusé.'}},
                            status=status.HTTP_403_FORBIDDEN)

        import datetime
        threshold = datetime.date.today() + datetime.timedelta(days=14)
        due = ProbationPeriod.objects.filter(
            probation_status=ProbationPeriod.ProbationStatus.IN_PROGRESS,
            end_date__lte=threshold,
        ).select_related('agent').order_by('end_date')

        serializer = ProbationPeriodSerializer(due, many=True)
        return Response({'count': due.count(), 'results': serializer.data})


def _update_agent_status_after_probation(agent, passed: bool, final: bool = False):
    """
    Met à jour le statut du parcours agent après la fin de sa période d'essai.
    passed=True → statut MENTORED (début du mentorat)
    passed=False, final=True → statut RETIRED (non retenu)
    """
    from apps.comptes.models import StatutAgent
    try:
        profile = agent.profilAgent
        if passed:
            profile.status = StatutAgent.MENTORED
        elif final:
            profile.status = StatutAgent.RETIRED
        profile.save(update_fields=['status'])
    except Exception:
        pass  # Si pas de profil, on ne bloque pas


# =============================================================================
# Mentorat (anciennement apps.parcours)
# =============================================================================

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from apps.comptes.permissions import MentorRequis, ApprobateurRequis
from .models import MentoringRecord
from .serializers import (
    MentoringRecordSerializer,
    MentoringSubmitSerializer,
    MentoringDecisionSerializer,
)

User = get_user_model()


class MentoringRecordViewSet(viewsets.ModelViewSet):
    """
    CRUD des fiches de mentorat avec actions workflow.

    POST .../submit/  → Soumettre au chef d'unité (mentor)
    POST .../approve/ → Approuver (chef d'unité)
    POST .../reject/  → Rejeter (chef d'unité)
    """
    serializer_class = MentoringRecordSerializer
    # Jamais consulte a l'execution (get_queryset ci-dessous le remplace) ;
    # present pour que drf-spectacular type le parametre de chemin `id`
    # en entier au lieu de le deduire d'un get_queryset() qui echoue
    # hors requete.
    queryset = MentoringRecord.objects.none()

    def get_queryset(self):
        user = self.request.user
        base = MentoringRecord.objects.select_related('agent', 'mentor', 'unit_chief')
        if user.estAdministrateur or user.aRole('chefUnite') or user.estApprobateur:
            qs = base.all()
        elif user.aRole('mentor'):
            qs = base.filter(mentor=user)
        else:
            qs = base.filter(agent=user)
        # Filtres ?agent= / ?mentor= / ?mentoring_status= utilisés par le frontend
        agent_id = self.request.query_params.get('agent')
        if agent_id:
            qs = qs.filter(agent_id=agent_id)
        mentor_id = self.request.query_params.get('mentor')
        if mentor_id:
            qs = qs.filter(mentor_id=mentor_id)
        mentoring_status = self.request.query_params.get('mentoring_status')
        if mentoring_status:
            qs = qs.filter(mentoring_status=mentoring_status)
        return qs.order_by('-created_at', '-id')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        if self.action in ('approve', 'reject'):
            return [IsAuthenticated(), ApprobateurRequis()]
        return [IsAuthenticated(), MentorRequis()]

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Soumettre la fiche au chef d'unité."""
        record = self.get_object()
        serializer = MentoringSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            chief = User.objects.get(pk=serializer.validated_data['unit_chief'])
            record.submit(unit_chief=chief)
            return Response(MentoringRecordSerializer(record).data)
        except User.DoesNotExist:
            return Response({'error': {'code': 'not_found', 'message': 'Chef d\'unité introuvable.'}},
                            status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response({'error': {'code': 'bad_request', 'message': str(e.message)}},
                            status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approuver la fiche (chef d'unité)."""
        record = self.get_object()
        serializer = MentoringDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            record.approve(opinion=serializer.validated_data.get('opinion', ''))
            return Response(MentoringRecordSerializer(record).data)
        except ValidationError as e:
            return Response({'error': {'code': 'bad_request', 'message': str(e.message)}},
                            status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Rejeter la fiche (chef d'unité)."""
        record = self.get_object()
        serializer = MentoringDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            record.reject(opinion=serializer.validated_data.get('opinion', ''))
            return Response(MentoringRecordSerializer(record).data)
        except ValidationError as e:
            return Response({'error': {'code': 'bad_request', 'message': str(e.message)}},
                            status=status.HTTP_400_BAD_REQUEST)


# =============================================================================
# Formations, stages et maintien (anciennement apps.parcours)
# =============================================================================

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
import datetime

from apps.comptes.permissions import (
    InstructeurRequis, AdministrateurRequis, EvaluateurRequis, ApprobateurRequis,
    EvaluateurOuApprobateurRequis,
)
from core.mixins import SoftDeleteMixin
from .models import Specialty, Training, Internship, QualificationMaintenance
from .serializers import (
    SpecialtySerializer, TrainingSerializer,
    InternshipSerializer, QualificationMaintenanceSerializer,
)


class SpecialtyViewSet(viewsets.ModelViewSet):
    """
    Spécialités — gérées par l'admin uniquement, consultables par tous.
    """
    queryset = Specialty.objects.filter(is_active=True).order_by('code')
    serializer_class = SpecialtySerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsAuthenticated(), AdministrateurRequis()]


class TrainingViewSet(viewsets.ModelViewSet):
    """
    Formations (qualifiantes EAMAC, e-learning, ateliers).
    Consultation libre ; création/modification réservée à l'admin.
    """
    queryset = Training.objects.filter(is_active=True).order_by('title')
    serializer_class = TrainingSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsAuthenticated(), AdministrateurRequis()]



class InternshipViewSet(viewsets.ModelViewSet):
    """
    Stages (qualifiants ou non qualifiants).
    Lecture : agent (les siens) + UNIT_CHIEF + ADMIN.
    Création/modification : ADMIN uniquement.
    """
    serializer_class = InternshipSerializer
    # Jamais consulte a l'execution (get_queryset ci-dessous le remplace) ;
    # present pour que drf-spectacular type le parametre de chemin `id`
    # en entier au lieu de le deduire d'un get_queryset() qui echoue
    # hors requete.
    queryset = Internship.objects.none()

    def get_queryset(self):
        user = self.request.user
        base = Internship.objects.select_related('agent', 'training')
        if user.estAdministrateur or user.aRole('chefUnite'):
            qs = base.all()
        else:
            qs = base.filter(agent=user)
        agent_id = self.request.query_params.get('agent')
        if agent_id:
            qs = qs.filter(agent_id=agent_id)
        return qs.order_by('-start_date', '-id')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsAuthenticated(), AdministrateurRequis()]


class QualificationMaintenanceViewSet(viewsets.ModelViewSet):
    """
    Maintien de qualification (tous les 2 ans, score minimum 70/100).

    Workflow :
      1. Admin crée la session de maintien avec due_date
      2. EVALUATEUR finalise avec le score → PASSED ou FAILED
         - FAILED → agent passe automatiquement à SUSPENDED
      3. UNIT_CHIEF peut dispenser (WAIVED)

    Actions :
      POST .../finalize/ → EVALUATEUR saisit le score
      POST .../waive/    → UNIT_CHIEF dispense l'agent
      GET  .../overdue/  → sessions en retard (due_date < aujourd'hui + PENDING)
    """
    serializer_class = QualificationMaintenanceSerializer
    # Jamais utilisé à l'exécution (get_queryset ci-dessous prend le relais),
    # mais permet à drf-spectacular de typer correctement le paramètre `id`
    # du chemin : sans cet attribut, il appelait get_queryset() hors requête,
    # l'appel échouait, et le schéma déclarait `id` comme une chaîne.
    queryset = QualificationMaintenance.objects.none()

    def get_queryset(self):
        user = self.request.user
        base = QualificationMaintenance.objects.select_related('agent', 'training', 'evaluated_by')
        if (user.estAdministrateur or user.aRole('chefUnite')
                or user.estApprobateur or user.aRole('evaluateur')):
            qs = base.all()
        else:
            qs = base.filter(agent=user)
        agent_id = self.request.query_params.get('agent')
        if agent_id:
            qs = qs.filter(agent_id=agent_id)
        maintenance_status = self.request.query_params.get('maintenance_status')
        if maintenance_status:
            qs = qs.filter(maintenance_status=maintenance_status)
        return qs.order_by('-due_date', '-id')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        if self.action in ('finalize',):
            return [IsAuthenticated(), EvaluateurRequis()]
        if self.action in ('waive',):
            return [IsAuthenticated(), ApprobateurRequis()]
        if self.action == 'overdue':
            # Liste des retards : évaluateurs, chefs d'unité et approbateurs.
            # Avant, cette action retombait sur AdministrateurRequis et renvoyait donc
            # 403 aux EVALUATEURS et aux UNIT_CHIEF que la vue autorise pourtant.
            return [IsAuthenticated(), EvaluateurOuApprobateurRequis()]
        return [IsAuthenticated(), AdministrateurRequis()]

    @action(detail=True, methods=['post'], url_path='finalize')
    def finalize(self, request, pk=None):
        """
        EVALUATEUR : enregistre le résultat du contrôle de maintien.
        Body : { score, notes }
        Règle : score >= 70 → PASSED ; score < 70 → FAILED + agent SUSPENDED.
        """
        maintenance = self.get_object()
        if maintenance.maintenance_status not in (
            QualificationMaintenance.MaintenanceStatus.PENDING,
        ):
            return Response(
                {'error': {'code': 'bad_request',
                           'message': 'Seuls les contrôles en attente peuvent être finalisés.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        score = request.data.get('score')
        if score is None:
            return Response(
                {'error': {'code': 'bad_request', 'message': 'Le score est obligatoire.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            score = float(score)
        except (TypeError, ValueError):
            return Response(
                {'error': {'code': 'bad_request', 'message': 'Le score doit être un nombre.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not (0 <= score <= 100):
            return Response(
                {'error': {'code': 'bad_request', 'message': 'Score entre 0 et 100.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        notes = request.data.get('notes', '')
        maintenance.finalize(evaluator=request.user, score=score, notes=notes)
        return Response(self.get_serializer(maintenance).data)

    @action(detail=True, methods=['post'], url_path='waive',
            permission_classes=[IsAuthenticated, ApprobateurRequis])
    def waive(self, request, pk=None):
        """UNIT_CHIEF : dispense l'agent du contrôle (cas exceptionnel)."""
        maintenance = self.get_object()
        if maintenance.maintenance_status != QualificationMaintenance.MaintenanceStatus.PENDING:
            return Response(
                {'error': {'code': 'bad_request', 'message': 'Seuls les contrôles en attente peuvent être dispensés.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from django.utils import timezone
        maintenance.maintenance_status = QualificationMaintenance.MaintenanceStatus.WAIVED
        maintenance.notes = request.data.get('notes', 'Dispensé par le chef d\'unité.')
        maintenance.evaluated_by = request.user
        maintenance.evaluated_at = timezone.now()
        maintenance.save()
        return Response(self.get_serializer(maintenance).data)

    @action(detail=False, methods=['get'], url_path='overdue')
    def overdue(self, request):
        """
        Retourne les contrôles en retard (due_date < aujourd'hui et statut PENDING).
        Réservé aux EVALUATEURS, UNIT_CHIEF et ADMIN.
        """
        if not (request.user.estAdministrateur
                or request.user.aRole('evaluateur')
                or request.user.aRole('chefUnite')):
            return Response({'error': {'code': 'forbidden', 'message': 'Accès refusé.'}},
                            status=status.HTTP_403_FORBIDDEN)

        today = datetime.date.today()
        overdue_qs = QualificationMaintenance.objects.filter(
            maintenance_status=QualificationMaintenance.MaintenanceStatus.PENDING,
            due_date__lt=today,
        ).select_related('agent').order_by('due_date')

        serializer = self.get_serializer(overdue_qs, many=True)
        return Response({'count': overdue_qs.count(), 'results': serializer.data})
