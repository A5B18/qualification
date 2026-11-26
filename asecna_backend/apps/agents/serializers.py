"""Serializers pour agents."""

from pathlib import Path

from rest_framework import serializers

from .models import AgentSkill, AgentCertification, PerformanceIndicator


class AttachmentFieldsMixin:
    """
    Décrit la pièce jointe sans exposer son chemin de stockage.

    Le champ `FileField` brut sérialise une URL de média : elle ne fonctionne
    qu'en `DEBUG` et ne contrôle aucun accès. L'interface a besoin de deux
    choses seulement — y a-t-il un fichier, et comment s'appelle-t-il — pour
    décider d'afficher le bouton de téléchargement, qui passe lui par le point
    d'entrée `…/download/` du ViewSet.
    """

    #: Nom du champ fichier sur le modèle.
    attachment_field = 'file'

    def get_has_file(self, obj) -> bool:
        return bool(getattr(obj, self.attachment_field, None))

    def get_file_name(self, obj) -> str | None:
        field = getattr(obj, self.attachment_field, None)
        return Path(field.name).name if field else None


class AgentSkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentSkill
        fields = '__all__'
        read_only_fields = ('id',)


class AgentCertificationSerializer(AttachmentFieldsMixin, serializers.ModelSerializer):
    attachment_field = 'certificate_file'

    has_file = serializers.SerializerMethodField()
    file_name = serializers.SerializerMethodField()

    class Meta:
        model = AgentCertification
        fields = '__all__'
        read_only_fields = ('id', 'created_at')
        extra_kwargs = {
            # Le champ reste accessible en écriture (dépôt du certificat en
            # multipart) mais n'est pas renvoyé en lecture : l'interface lit
            # `has_file` et télécharge par le point d'entrée dédié.
            'certificate_file': {'write_only': True, 'required': False},
        }


class PerformanceIndicatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = PerformanceIndicator
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'evaluator')
