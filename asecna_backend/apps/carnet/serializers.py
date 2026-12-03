"""
Serializers de l'application « carnet ».

Règles appliquées ici :
  RG10 — un seul carnet par agent ; la validation est relancée par tout ajout ;
         seul le chef d'unité valide (contrôle dans la vue, ENF2).
  RG15 — un agent ne consigne que dans son propre carnet (contrôle dans la vue).
"""

from __future__ import annotations

from django.utils import timezone
from rest_framework import serializers

from .models import CarnetARCEP, ElementCarnet


def _personne(utilisateur) -> dict | None:
    """Représentation courte d'un utilisateur."""
    if utilisateur is None:
        return None
    return {
        'id': utilisateur.id,
        'matricule': utilisateur.matricule,
        'nom': utilisateur.nom,
        'prenom': utilisateur.prenom,
        'nomComplet': utilisateur.nomComplet,
    }


class ElementCarnetSerializer(serializers.ModelSerializer):
    """Élément consigné dans le carnet (DS15)."""

    class Meta:
        model = ElementCarnet
        fields = [
            'id', 'carnet', 'date', 'nature', 'description', 'dureeHeures',
            'dateCreation',
        ]
        read_only_fields = ['id', 'dateCreation']

    def validate_date(self, valeur):
        """Un élément ne se consigne pas à l'avance."""
        if valeur > timezone.localdate():
            raise serializers.ValidationError(
                "La date d'un élément du carnet ne peut pas être dans le futur."
            )
        return valeur

    def validate_nature(self, valeur):
        if not (valeur or '').strip():
            raise serializers.ValidationError("La nature de l'activité est obligatoire.")
        return valeur.strip()


class AjoutElementSerializer(serializers.Serializer):
    """
    DS15 — ajouterElement(date, nature, description).

    Le carnet n'est pas transmis : c'est celui de l'agent connecté (RG15), ou
    celui désigné par `agent` lorsque l'auteur est habilité.
    """

    date = serializers.DateField()
    nature = serializers.CharField(max_length=120)
    description = serializers.CharField(allow_blank=True, required=False, default='')
    dureeHeures = serializers.DecimalField(
        max_digits=4, decimal_places=1, required=False, default=0,
    )

    def validate_date(self, valeur):
        if valeur > timezone.localdate():
            raise serializers.ValidationError(
                "La date d'un élément du carnet ne peut pas être dans le futur."
            )
        return valeur

    def validate_nature(self, valeur):
        if not valeur.strip():
            raise serializers.ValidationError("La nature de l'activité est obligatoire.")
        return valeur.strip()


class CarnetARCEPSerializer(serializers.ModelSerializer):
    """Carnet ARCEP d'un agent, avec son état de validation (RG10)."""

    agentDetail = serializers.SerializerMethodField()
    chefUniteDetail = serializers.SerializerMethodField()
    libelleEtat = serializers.CharField(read_only=True)
    nombreElements = serializers.IntegerField(read_only=True)
    televersable = serializers.BooleanField(read_only=True)
    totalHeures = serializers.SerializerMethodField()

    class Meta:
        model = CarnetARCEP
        fields = [
            'id', 'agent', 'agentDetail', 'dateOuverture',
            'valide', 'libelleEtat', 'dateValidation',
            'chefUnite', 'chefUniteDetail',
            'nombreElements', 'totalHeures', 'televersable', 'actif',
            'archiveSignatures',
        ]
        read_only_fields = [
            'id', 'dateOuverture', 'valide', 'dateValidation', 'chefUnite',
            'archiveSignatures',
        ]

    def get_agentDetail(self, obj) -> dict | None:
        return _personne(obj.agent)

    def get_chefUniteDetail(self, obj) -> dict | None:
        return _personne(obj.chefUnite)

    def get_totalHeures(self, obj) -> float:
        """Hors conception, conservé de l'existant : total des heures consignées."""
        from django.db.models import Sum

        total = obj.elements.aggregate(total=Sum('dureeHeures'))['total']
        return float(total or 0)


class CarnetDetailSerializer(CarnetARCEPSerializer):
    """DS16 — getElements() : le carnet et ses éléments en une seule réponse."""

    elements = ElementCarnetSerializer(many=True, read_only=True)

    class Meta(CarnetARCEPSerializer.Meta):
        fields = CarnetARCEPSerializer.Meta.fields + ['elements']
