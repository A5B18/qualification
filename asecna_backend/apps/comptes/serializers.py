"""
Sérialiseurs de l'application « comptes ».

Les sérialiseurs sont l'un des trois endroits où une règle de gestion peut être
appliquée côté serveur (modèle, sérialiseur ou vue API). Ici : RG13 (unité
obligatoire) et RG22 (au moins un rôle, cumul autorisé).
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import (
    AttributionRole,
    JournalConnexion,
    LibelleRole,
    Role,
    Unite,
    Utilisateur,
)


# =============================================================================
# Unite (UC4)
# =============================================================================

class UniteSerializer(serializers.ModelSerializer):
    nombreAgents = serializers.SerializerMethodField()

    class Meta:
        model = Unite
        fields = [
            'id', 'code', 'libelle',
            'localisation', 'pays', 'description', 'active',
            'nombreAgents',
        ]

    def get_nombreAgents(self, obj) -> int:
        return obj.utilisateurs.count()


# =============================================================================
# Role (UC3)
# =============================================================================

class RoleSerializer(serializers.ModelSerializer):
    intitule = serializers.CharField(source='get_libelle_display', read_only=True)

    class Meta:
        model = Role
        fields = ['id', 'libelle', 'intitule']


# =============================================================================
# Utilisateur (UC2, UC3)
# =============================================================================

class UtilisateurSerializer(serializers.ModelSerializer):
    """Lecture : fiche d'un utilisateur."""

    nomComplet = serializers.CharField(read_only=True)
    roles = serializers.SerializerMethodField()
    unite = UniteSerializer(read_only=True)

    class Meta:
        model = Utilisateur
        fields = [
            'id', 'matricule', 'identifiant', 'nom', 'prenom', 'nomComplet',
            'email', 'telephone', 'photo', 'dateRecrutement',
            'actif', 'unite', 'roles', 'dateCreation',
        ]
        read_only_fields = ['id', 'dateCreation']

    def get_roles(self, obj) -> list[str]:
        return obj.getRoles()


class UtilisateurEcritureSerializer(serializers.ModelSerializer):
    """
    Écriture : création et modification d'un compte (UC2) avec ses rôles (UC3).

    Suit DS19 : getUnite(idUnite) → create Utilisateur → attribuerRoles(rôles).
    """

    # RG22 : cumul de rôles ; au moins un rôle est obligatoire.
    roles = serializers.ListField(
        child=serializers.ChoiceField(choices=LibelleRole.choices),
        allow_empty=False,
        write_only=True,
        help_text="Liste des rôles à attribuer (au moins un).",
    )
    # RG13 : l'unité est obligatoire et unique.
    unite = serializers.PrimaryKeyRelatedField(
        queryset=Unite.objects.all(), required=True,
    )
    motDePasse = serializers.CharField(
        write_only=True, required=False, allow_blank=True, style={'input_type': 'password'},
        help_text="Si vide à la création, un mot de passe provisoire est engendré.",
    )
    # L'identifiant de connexion suit la convention « prenom.nom » : il est
    # construit automatiquement et n'a pas à être saisi.
    identifiant = serializers.CharField(
        read_only=True,
        help_text="Construit automatiquement sous la forme « prenom.nom ».",
    )

    class Meta:
        model = Utilisateur
        fields = [
            'id', 'matricule', 'identifiant', 'nom', 'prenom', 'email',
            'telephone', 'dateRecrutement', 'actif', 'unite', 'roles', 'motDePasse',
        ]

    def validate_motDePasse(self, valeur):
        if valeur:
            try:
                validate_password(valeur)
            except DjangoValidationError as erreur:
                raise serializers.ValidationError(list(erreur.messages))
        return valeur

    def create(self, donnees):
        import secrets

        roles = donnees.pop('roles')
        # Mot de passe provisoire engendré si l'administrateur n'en fournit pas.
        motDePasse = donnees.pop('motDePasse', '') or secrets.token_urlsafe(10)

        # L'identifiant n'est pas saisi : create_user() le construit sous la
        # forme « prenom.nom » à partir du prénom et du nom.
        utilisateur = Utilisateur.objects.create_user(
            email=donnees.pop('email'),
            password=motDePasse,
            **donnees,
        )
        auteur = self._auteur()
        utilisateur.attribuerRoles(roles, attribuePar=auteur)
        # Le mot de passe provisoire est renvoyé une seule fois, à la création.
        utilisateur._motDePasseProvisoire = motDePasse
        return utilisateur

    def update(self, instance, donnees):
        roles = donnees.pop('roles', None)
        motDePasse = donnees.pop('motDePasse', None)
        for champ, valeur in donnees.items():
            setattr(instance, champ, valeur)
        if motDePasse:
            instance.set_password(motDePasse)
        instance.save()
        if roles is not None:
            instance.attribuerRoles(roles, attribuePar=self._auteur())
        return instance

    def _auteur(self):
        requete = self.context.get('request')
        return getattr(requete, 'user', None) if requete else None


class MoiSerializer(UtilisateurSerializer):
    """
    Profil de l'utilisateur connecté (`/api/v1/comptes/moi/`).

    Expose en plus les indicateurs dont le tableau de bord a besoin pour
    afficher un bloc par rôle détenu (section 3).
    """

    estAdministrateur = serializers.BooleanField(read_only=True)
    estApprobateur = serializers.BooleanField(read_only=True)

    class Meta(UtilisateurSerializer.Meta):
        fields = UtilisateurSerializer.Meta.fields + [
            'estAdministrateur', 'estApprobateur',
        ]


class ProfilModifiableSerializer(serializers.ModelSerializer):
    """Champs que l'utilisateur peut modifier lui-même."""

    class Meta:
        model = Utilisateur
        fields = ['email', 'telephone', 'photo']


# =============================================================================
# Authentification (UC1, DS01)
# =============================================================================

class ConnexionSerializer(serializers.Serializer):
    """DS01 : saisirIdentifiants(identifiant, motDePasse)."""

    identifiant = serializers.CharField()
    motDePasse = serializers.CharField(style={'input_type': 'password'}, trim_whitespace=False)


class ChangementMotDePasseSerializer(serializers.Serializer):
    ancienMotDePasse = serializers.CharField(style={'input_type': 'password'})
    nouveauMotDePasse = serializers.CharField(style={'input_type': 'password'})

    def validate_nouveauMotDePasse(self, valeur):
        try:
            validate_password(valeur, self.context.get('request').user)
        except DjangoValidationError as erreur:
            raise serializers.ValidationError(list(erreur.messages))
        return valeur


class AttributionRolesSerializer(serializers.Serializer):
    """UC3 — cases à cocher des rôles dans la fiche utilisateur."""

    roles = serializers.ListField(
        child=serializers.ChoiceField(choices=LibelleRole.choices),
        allow_empty=False,
    )


# =============================================================================
# Journal des connexions (UC5)
# =============================================================================

class JournalConnexionSerializer(serializers.ModelSerializer):
    utilisateurMatricule = serializers.CharField(
        source='utilisateur.matricule', read_only=True, default=None,
    )
    utilisateurNom = serializers.CharField(
        source='utilisateur.nomComplet', read_only=True, default=None,
    )

    class Meta:
        model = JournalConnexion
        fields = [
            'id', 'utilisateur', 'utilisateurMatricule', 'utilisateurNom',
            'identifiantSaisi', 'resultat', 'adresseIP', 'navigateur', 'dateHeure',
        ]


class AttributionRoleSerializer(serializers.ModelSerializer):
    """Historique des attributions de rôle (ENF3)."""

    role = RoleSerializer(read_only=True)
    attribuePar = serializers.CharField(source='attribuePar.matricule', read_only=True, default=None)

    class Meta:
        model = AttributionRole
        fields = ['id', 'role', 'attribuePar', 'dateAttribution', 'dateRevocation', 'active']
