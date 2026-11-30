"""Sérialiseurs de l'application « cours » (UC19, UC20)."""

from rest_framework import serializers

from .models import Course


class CourseSerializer(serializers.ModelSerializer):
    """Support de cours. Le lot 5 ajoutera le thème et le contrôle de taille (RG24)."""

    formation = serializers.SerializerMethodField()
    instructeur = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_formation(self, obj) -> dict | None:
        if obj.training_id:
            return {'id': obj.training.id, 'intitule': obj.training.title}
        return None

    def get_instructeur(self, obj) -> dict | None:
        if obj.instructor_id:
            return {
                'id': obj.instructor.id,
                'matricule': obj.instructor.matricule,
                'nomComplet': obj.instructor.nomComplet,
            }
        return None
