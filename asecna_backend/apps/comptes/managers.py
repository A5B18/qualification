"""
Manager du modèle Utilisateur.

L'identifiant de connexion est `identifiant` (USERNAME_FIELD), distinct du
matricule professionnel (diagramme de classes : Utilisateur porte les deux).
"""

from django.contrib.auth.models import BaseUserManager
from django.utils.translation import gettext_lazy as _


class UtilisateurManager(BaseUserManager):
    """Création des utilisateurs et des superutilisateurs."""

    def create_user(self, identifiant: str = '', email: str = '', password: str = None, **extra):
        """
        Crée un utilisateur ordinaire.

        `identifiant` peut être omis : il est alors construit sous la forme
        « prenom.nom » par Utilisateur.save().
        """
        if not identifiant:
            from .utils import construire_identifiant

            identifiant = construire_identifiant(
                extra.get('prenom', ''), extra.get('nom', ''),
            )
        if not email:
            raise ValueError(_("L'adresse électronique est obligatoire."))
        # RG13 : un agent appartient à une seule unité, qui est obligatoire.
        if not extra.get('unite') and not extra.get('unite_id'):
            raise ValueError(_("L'unité d'affectation est obligatoire (RG13)."))

        utilisateur = self.model(
            identifiant=identifiant,
            email=self.normalize_email(email),
            **extra,
        )
        utilisateur.set_password(password)
        utilisateur.save(using=self._db)
        return utilisateur

    def create_superuser(self, identifiant: str = '', email: str = '', password: str = None, **extra):
        """Crée un superutilisateur (accès à l'administration Django)."""
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        extra.setdefault('actif', True)

        if extra.get('is_staff') is not True:
            raise ValueError(_("Un superutilisateur doit avoir is_staff=True."))
        if extra.get('is_superuser') is not True:
            raise ValueError(_("Un superutilisateur doit avoir is_superuser=True."))

        return self.create_user(identifiant, email, password, **extra)

    def get_by_natural_key(self, identifiant: str):
        """Connexion par identifiant."""
        return self.get(identifiant=identifiant)
