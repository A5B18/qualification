"""
Sérialiseurs de l'application « documents » (UC21, UC22, UC25).

RG17 — `televersable` dit si le document peut être téléchargé pour signature.
Figure D7 — un rejet exige un motif.
"""

from django.urls import reverse
from rest_framework import serializers

from .models import Document, StatutDocument, TypeDocument


class DocumentSerializer(serializers.ModelSerializer):
    """Document tel qu'il est listé et consulté."""

    libelleType = serializers.CharField(source='get_type_display', read_only=True)
    libelleStatut = serializers.CharField(source='get_statut_display', read_only=True)
    agentDetail = serializers.SerializerMethodField()
    approbateurDetail = serializers.SerializerMethodField()
    producteurDetail = serializers.SerializerMethodField()
    televersable = serializers.BooleanField(read_only=True)
    sourceLibelle = serializers.SerializerMethodField()
    # Le champ garde son nom, mais plus son contenu : il portait le chemin du
    # fichier sous `/media/`, c'est-à-dire une adresse que rien ne garde — un
    # rapport en attente d'approbation se serait téléchargé sans session, et
    # il nomme l'agent. Il porte désormais l'adresse de l'action
    # `telecharger`, qui vérifie le rôle et le statut (RG17).
    fichier = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            'id', 'type', 'libelleType', 'statut', 'libelleStatut',
            'dateGeneration', 'fichier', 'motifRejet',
            'periodeEssai', 'mentorat', 'formation', 'sourceLibelle',
            'agentDetail', 'approbateur', 'approbateurDetail',
            'producteur', 'producteurDetail', 'dateDecision', 'televersable',
        ]
        # Le statut, la décision et le fichier ne changent que par les
        # opérations du modèle : produireFichier(), valider(), rejeter().
        # `fichier` n'y figure plus : il est déclaré plus haut, et DRF refuse
        # qu'un champ déclaré soit en plus listé ici. Il reste en lecture
        # seule — un SerializerMethodField ne s'écrit pas.
        read_only_fields = [
            'id', 'statut', 'dateGeneration', 'motifRejet',
            'approbateur', 'producteur', 'dateDecision', 'televersable',
        ]

    def get_fichier(self, obj) -> str | None:
        """Adresse de téléchargement contrôlé, ou None tant qu'aucun fichier
        n'a été produit."""
        if not obj.fichier:
            return None
        return reverse('document-telecharger', args=[obj.pk])

    def _resume(self, utilisateur):
        if utilisateur is None:
            return None
        return {
            'id': utilisateur.id,
            'matricule': utilisateur.matricule,
            'nomComplet': utilisateur.nomComplet,
        }

    def get_agentDetail(self, obj) -> dict | None:
        return self._resume(obj.agent)

    def get_approbateurDetail(self, obj) -> dict | None:
        return self._resume(obj.approbateur)

    def get_producteurDetail(self, obj) -> dict | None:
        return self._resume(obj.producteur)

    def get_sourceLibelle(self, obj) -> str:
        source = obj.source
        return str(source) if source is not None else '—'


class ProductionDocumentSerializer(serializers.Serializer):
    """
    DS12 — demanderRapport(idSource) : choix du type et de la source.

    Exactement une source doit être désignée (diagramme de classes).
    """

    type = serializers.ChoiceField(choices=TypeDocument.choices)
    periodeEssai = serializers.IntegerField(required=False, allow_null=True)
    mentorat = serializers.IntegerField(required=False, allow_null=True)
    formation = serializers.IntegerField(required=False, allow_null=True)

    #: Chaque type de document se rattache à une source précise.
    SOURCE_ATTENDUE = {
        TypeDocument.RAPPORT_PERIODE_ESSAI: 'periodeEssai',
        TypeDocument.RAPPORT_MENTORAT: 'mentorat',
        TypeDocument.BORDEREAU_ENVOI: 'formation',
    }

    def validate(self, donnees):
        renseignees = [
            champ for champ in ('periodeEssai', 'mentorat', 'formation')
            if donnees.get(champ)
        ]
        if len(renseignees) != 1:
            raise serializers.ValidationError(
                "Désignez exactement une source : période d'essai, mentorat "
                "ou formation."
            )

        attendue = self.SOURCE_ATTENDUE[donnees['type']]
        if renseignees[0] != attendue:
            libelle = dict(TypeDocument.choices)[donnees['type']]
            raise serializers.ValidationError(
                f"Un « {libelle} » se rattache à une source de type "
                f"« {attendue} », pas « {renseignees[0]} »."
            )
        return donnees


class DecisionDocumentSerializer(serializers.Serializer):
    """DS13 — decider(décision, motif)."""

    decision = serializers.ChoiceField(choices=['valider', 'rejeter'])
    motif = serializers.CharField(required=False, allow_blank=True)

    def validate(self, donnees):
        # Figure D7 — rejeter(motif) [motif renseigné].
        if donnees['decision'] == 'rejeter' and not (donnees.get('motif') or '').strip():
            raise serializers.ValidationError({
                'motif': "Le motif est obligatoire pour rejeter un document.",
            })
        return donnees


def enumerations() -> dict:
    return {
        'typesDocument': [
            {'valeur': v, 'libelle': str(l)} for v, l in TypeDocument.choices
        ],
        'statutsDocument': [
            {'valeur': v, 'libelle': str(l)} for v, l in StatutDocument.choices
        ],
    }
