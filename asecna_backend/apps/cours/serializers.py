"""
Sérialiseurs de l'application « cours » (UC19, UC20).

RG24 — la taille du fichier est contrôlée par le validateur du modèle ; le
message d'erreur remonte ici en 400.
"""

from rest_framework import serializers

from .models import Cours


class CoursSerializer(serializers.ModelSerializer):
    """Support de cours, tel qu'il est listé et téléchargé (UC20)."""

    instructeurDetail = serializers.SerializerMethodField()
    nomFichier = serializers.CharField(read_only=True)
    tailleFichier = serializers.IntegerField(read_only=True)
    # UC20 — l'écran n'offre le bouton que si le serveur a un fichier à servir.
    telechargeable = serializers.BooleanField(read_only=True)

    class Meta:
        model = Cours
        fields = [
            'id', 'titre', 'theme', 'fichier', 'nomFichier', 'tailleFichier',
            'telechargeable', 'contenu', 'ordre', 'publie',
            'instructeur', 'instructeurDetail', 'datePublication',
        ]
        read_only_fields = ['id', 'instructeur', 'datePublication']

    def get_instructeurDetail(self, obj) -> dict | None:
        if obj.instructeur_id is None:
            return None
        return {
            'id': obj.instructeur.id,
            'matricule': obj.instructeur.matricule,
            'nomComplet': obj.instructeur.nomComplet,
        }

    def validate_theme(self, valeur):
        valeur = (valeur or '').strip()
        if not valeur:
            raise serializers.ValidationError(
                "Le thème est obligatoire : il sert au regroupement des cours (UC20)."
            )
        return valeur
