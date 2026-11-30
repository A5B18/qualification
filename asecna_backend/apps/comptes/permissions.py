"""
Contrôle d'accès par rôle (ENF2).

Le dossier recommande « un décorateur role_requis(*roles) (classe de permission
Django REST Framework) appliqué à chaque vue API ». `role_requis()` est donc une
fabrique : elle produit une classe de permission DRF qui répond 403 lorsque
l'utilisateur ne détient aucun des rôles demandés.

Rappel de la section 3 : « Approbateur » est un rôle abstrait. On l'exprime en
passant ROLES_APPROBATEUR à role_requis(), jamais en le stockant en base.
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import LibelleRole, ROLES_APPROBATEUR


def role_requis(*libelles: str, autoriser_administrateur: bool = True):
    """
    Produit une classe de permission DRF exigeant l'un des rôles donnés.

    Usage dans une vue :
        permission_classes = [role_requis(LibelleRole.EVALUATEUR)]
        permission_classes = [role_requis(*ROLES_APPROBATEUR)]

    :param libelles: valeurs de LibelleRole acceptées
    :param autoriser_administrateur: l'administrateur passe toujours (défaut)
    """
    attendus = tuple(str(libelle) for libelle in libelles)

    class PermissionRole(BasePermission):
        roles_attendus = attendus
        message = "Votre rôle ne vous autorise pas à accéder à cette ressource."

        def has_permission(self, request, view):
            utilisateur = getattr(request, 'user', None)
            if not utilisateur or not utilisateur.is_authenticated:
                return False
            # ENF1/UC1 : un compte désactivé n'accède à rien.
            if not utilisateur.actif:
                return False
            if autoriser_administrateur and utilisateur.estAdministrateur:
                return True
            return any(utilisateur.aRole(libelle) for libelle in self.roles_attendus)

        def has_object_permission(self, request, view, obj):
            return self.has_permission(request, view)

    lisible = '_'.join(attendus) or 'aucun'
    PermissionRole.__name__ = f'RoleRequis_{lisible}'
    PermissionRole.__qualname__ = PermissionRole.__name__
    return PermissionRole


# =============================================================================
# Permissions courantes, nommées pour la lisibilité des vues
# =============================================================================

#: UC2 à UC5 — administration du système.
AdministrateurRequis = role_requis(LibelleRole.ADMINISTRATEUR)

#: Rôle abstrait « Approbateur » : chef d'unité ou responsable (section 3).
ApprobateurRequis = role_requis(*ROLES_APPROBATEUR)

#: UC6 à UC8, UC24 — gestion du parcours par le chef d'unité.
ChefUniteRequis = role_requis(LibelleRole.CHEF_UNITE)

#: UC11, UC13, UC14, UC16 — gestion des évaluations.
EvaluateurRequis = role_requis(LibelleRole.EVALUATEUR)

#: UC10, UC19 — dépôt des cours, enregistrement des formations.
InstructeurRequis = role_requis(LibelleRole.INSTRUCTEUR)

#: UC9 — évaluation du mentorat.
MentorRequis = role_requis(LibelleRole.MENTOR)

# ── Combinaisons utilisées par les vues de suivi ─────────────────────────────

#: Alerte J-14 (RG3) : évaluateur ou chef d'unité.
EvaluateurOuChefUniteRequis = role_requis(
    LibelleRole.EVALUATEUR, LibelleRole.CHEF_UNITE,
)

#: Suivi du parcours : évaluateur ou approbateur (chef d'unité, responsable).
EvaluateurOuApprobateurRequis = role_requis(
    LibelleRole.EVALUATEUR, *ROLES_APPROBATEUR,
)

#: Création d'évaluations et de formations : évaluateur ou instructeur.
EvaluateurOuInstructeurRequis = role_requis(
    LibelleRole.EVALUATEUR, LibelleRole.INSTRUCTEUR,
)


class EstAuthentifieEtActif(BasePermission):
    """Utilisateur connecté dont le compte n'est pas désactivé."""

    message = "Compte désactivé ou session expirée."

    def has_permission(self, request, view):
        utilisateur = getattr(request, 'user', None)
        return bool(utilisateur and utilisateur.is_authenticated and utilisateur.actif)


class EstProprietaireOuHabilite(BasePermission):
    """
    RG15 — un agent n'accède qu'à ses propres données.

    L'objet doit exposer l'agent concerné via l'un des attributs listés dans
    `champs_proprietaire` de la vue (par défaut : `agent`, puis `utilisateur`).
    Les administrateurs et les approbateurs ne sont pas restreints.
    """

    message = "Vous ne pouvez consulter que vos propres données (RG15)."

    def has_object_permission(self, request, view, obj):
        utilisateur = getattr(request, 'user', None)
        if not utilisateur or not utilisateur.is_authenticated:
            return False
        if utilisateur.estAdministrateur or utilisateur.estApprobateur:
            return True
        champs = getattr(view, 'champs_proprietaire', ('agent', 'utilisateur'))
        for champ in champs:
            proprietaire = getattr(obj, champ, None)
            if proprietaire is not None:
                return proprietaire == utilisateur
        return False


class LectureSeule(BasePermission):
    """Autorise uniquement les méthodes sûres (GET, HEAD, OPTIONS)."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS
