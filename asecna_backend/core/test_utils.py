"""
Fabriques partagées pour les tests.

Depuis le lot 1, la création d'un utilisateur exige un identifiant de connexion
et une unité d'affectation (RG13). Cette fabrique évite de répéter ces détails
dans chaque module de test.
"""

from __future__ import annotations

MOT_DE_PASSE_ESSAI = 'Test123!'


def unite_essai(code: str = 'TEST', libelle: str = "Unité d'essai"):
    """Retourne (ou crée) une unité utilisable par les tests."""
    from apps.comptes.models import Unite

    unite, _ = Unite.objects.get_or_create(code=code, defaults={'libelle': libelle})
    return unite


def creer_roles():
    """S'assure que les 7 rôles concrets de la section 3 existent."""
    from apps.comptes.models import LibelleRole, Role

    for libelle in LibelleRole.values:
        Role.objects.get_or_create(libelle=libelle)


def creer_utilisateur(
    matricule: str,
    email: str | None = None,
    roles=(),
    unite=None,
    admin: bool = False,
    identifiant: str | None = None,
    password: str = MOT_DE_PASSE_ESSAI,
    **extra,
):
    """
    Crée un utilisateur de test complet.

    :param matricule: matricule professionnel
    :param roles: libellés de LibelleRole à attribuer
    :param admin: superutilisateur Django + rôle administrateur
    """
    from apps.comptes.models import Utilisateur

    creer_roles()
    identifiant = identifiant or matricule.lower().replace('/', '-')
    donnees = dict(
        identifiant=identifiant,
        email=email or f'{identifiant}@essai.local',
        password=password,
        matricule=matricule,
        nom=extra.pop('nom', 'ESSAI'),
        prenom=extra.pop('prenom', 'Utilisateur'),
        unite=unite or unite_essai(),
        **extra,
    )
    if admin:
        utilisateur = Utilisateur.objects.create_superuser(**donnees)
        roles = tuple(roles) or ('administrateur',)
    else:
        utilisateur = Utilisateur.objects.create_user(**donnees)

    if roles:
        utilisateur.attribuerRoles(roles)
    return utilisateur
