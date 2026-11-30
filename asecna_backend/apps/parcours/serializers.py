"""
Sérialiseurs de l'application « parcours ».

LOT 1 : regroupe les sérialiseurs de probation, mentoring et training.
Leur mise en conformité avec le diagramme de classes relève du lot 2.
"""

from rest_framework import serializers
from .models import ProbationPeriod


class ProbationPeriodSerializer(serializers.ModelSerializer):
    is_last_attempt = serializers.BooleanField(read_only=True)
    is_renewable    = serializers.BooleanField(read_only=True)
    agent_detail    = serializers.SerializerMethodField()
    evaluated_by_detail = serializers.SerializerMethodField()

    class Meta:
        model  = ProbationPeriod
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'finalized_at')

    def get_agent_detail(self, obj) -> dict | None:
        if obj.agent:
            return {
                'id': obj.agent.id,
                'matricule': obj.agent.matricule,
                'prenom': obj.agent.prenom,
                'nom': obj.agent.nom,
            }
        return None

    def get_evaluated_by_detail(self, obj) -> dict | None:
        evaluated_by = getattr(obj, 'evaluated_by', None)
        if evaluated_by:
            return {
                'id': evaluated_by.id,
                'prenom': evaluated_by.prenom,
                'nom': evaluated_by.nom,
            }
        return None


# =============================================================================
# Mentorat (anciennement apps.parcours)
# =============================================================================

from rest_framework import serializers
from .models import MentoringRecord


class MentoringRecordSerializer(serializers.ModelSerializer):
    agent_detail     = serializers.SerializerMethodField()
    mentor_detail    = serializers.SerializerMethodField()
    unit_chief_detail = serializers.SerializerMethodField()
    approved_by_detail = serializers.SerializerMethodField()

    class Meta:
        model  = MentoringRecord
        fields = '__all__'
        read_only_fields = (
            'id', 'created_at', 'updated_at', 'submitted_at', 'approved_at',
        )

    def get_agent_detail(self, obj) -> dict | None:
        if obj.agent:
            return {
                'id': obj.agent.id,
                'matricule': obj.agent.matricule,
                'prenom': obj.agent.prenom,
                'nom': obj.agent.nom,
            }
        return None

    def get_mentor_detail(self, obj) -> dict | None:
        if obj.mentor:
            return {
                'id': obj.mentor.id,
                'prenom': obj.mentor.prenom,
                'nom': obj.mentor.nom,
            }
        return None

    def get_unit_chief_detail(self, obj) -> dict | None:
        unit_chief = getattr(obj, 'unit_chief', None)
        if unit_chief:
            return {
                'id': unit_chief.id,
                'prenom': unit_chief.prenom,
                'nom': unit_chief.nom,
            }
        return None

    def get_approved_by_detail(self, obj) -> dict | None:
        approved_by = getattr(obj, 'approved_by', None)
        if approved_by:
            return {
                'id': approved_by.id,
                'prenom': approved_by.prenom,
                'nom': approved_by.nom,
            }
        return None


class MentoringSubmitSerializer(serializers.Serializer):
    """Soumettre une fiche au chef d'unité."""
    unit_chief = serializers.IntegerField(help_text="ID du chef d'unité")


class MentoringDecisionSerializer(serializers.Serializer):
    """Approuver ou rejeter une fiche."""
    opinion = serializers.CharField(required=False, allow_blank=True, default='')


# =============================================================================
# Formations, stages et maintien (anciennement apps.parcours)
# =============================================================================

from rest_framework import serializers
from .models import (
    Specialty, Training, Internship, QualificationMaintenance,
)


class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialty
        fields = '__all__'


class TrainingSerializer(serializers.ModelSerializer):
    specialty_detail = serializers.SerializerMethodField()
    created_by_detail = serializers.SerializerMethodField()

    class Meta:
        model = Training
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'created_by')

    def get_specialty_detail(self, obj) -> dict | None:
        if obj.specialty:
            return {'id': obj.specialty.id, 'code': obj.specialty.code, 'name': obj.specialty.name}
        return None

    def get_created_by_detail(self, obj) -> dict | None:
        created_by = getattr(obj, 'created_by', None)
        if created_by:
            return {'id': created_by.id, 'prenom': created_by.prenom, 'nom': created_by.nom}
        return None



class InternshipSerializer(serializers.ModelSerializer):
    agent_detail    = serializers.SerializerMethodField()
    training_detail = serializers.SerializerMethodField()

    class Meta:
        model = Internship
        fields = '__all__'
        read_only_fields = ('id', 'created_at')

    def get_agent_detail(self, obj) -> dict | None:
        if obj.agent:
            return {
                'id': obj.agent.id,
                'matricule': obj.agent.matricule,
                'prenom': obj.agent.prenom,
                'nom': obj.agent.nom,
            }
        return None

    def get_training_detail(self, obj) -> dict | None:
        if obj.training:
            return {
                'id': obj.training.id,
                'title': obj.training.title,
                'duration_days': obj.training.duration_days,
            }
        return None


class QualificationMaintenanceSerializer(serializers.ModelSerializer):
    """
    Contrôle de maintien de qualification (tous les 2 ans, minimum 70/100).

    Ce serializer était jusqu'ici absent du module : le `get_serializer_class()`
    de `QualificationMaintenanceViewSet` tentait de l'importer dans un
    `try/except ImportError` et retombait donc **systématiquement** sur une
    classe anonyme `_FallbackSerializer`. Conséquences : aucun champ `*_detail`
    exposé (la page Maintien QF affichait des lignes sans identité d'agent) et
    un schéma OpenAPI incorrect (deux composants nommés « _Fallback »).
    """

    agent_detail        = serializers.SerializerMethodField()
    training_detail     = serializers.SerializerMethodField()
    evaluated_by_detail = serializers.SerializerMethodField()
    score_passed        = serializers.BooleanField(read_only=True)
    is_overdue          = serializers.SerializerMethodField()

    class Meta:
        model  = QualificationMaintenance
        fields = '__all__'
        # Le score, l'évaluateur et l'horodatage sont posés par finalize()/waive()
        read_only_fields = (
            'id', 'created_at', 'updated_at', 'evaluated_at', 'evaluated_by',
            'score', 'maintenance_status',
        )

    def get_agent_detail(self, obj) -> dict | None:
        if obj.agent_id and obj.agent:
            return {
                'id': obj.agent.id,
                'matricule': obj.agent.matricule,
                'prenom': obj.agent.prenom,
                'nom': obj.agent.nom,
                'nomComplet': obj.agent.nomComplet,
            }
        return None

    def get_training_detail(self, obj) -> dict | None:
        if obj.training_id and obj.training:
            return {
                'id': obj.training.id,
                'title': obj.training.title,
                'passing_score': obj.training.passing_score,
            }
        return None

    def get_evaluated_by_detail(self, obj) -> dict | None:
        if obj.evaluated_by_id and obj.evaluated_by:
            return {
                'id': obj.evaluated_by.id,
                'matricule': obj.evaluated_by.matricule,
                'prenom': obj.evaluated_by.prenom,
                'nom': obj.evaluated_by.nom,
            }
        return None

    def get_is_overdue(self, obj) -> bool:
        """True si l'échéance est dépassée et le contrôle toujours en attente."""
        import datetime
        return (
            obj.maintenance_status == QualificationMaintenance.MaintenanceStatus.PENDING
            and obj.due_date is not None
            and obj.due_date < datetime.date.today()
        )
