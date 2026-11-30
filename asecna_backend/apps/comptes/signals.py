"""
Signaux de l'application « comptes ».

RG12 — Toute connexion est journalisée.
L'authentification se fait par session Django : `django.contrib.auth.login()`
émet `user_logged_in`, et un échec d'authentification émet `user_login_failed`.
Les deux alimentent JournalConnexion.
"""

import logging

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

logger = logging.getLogger(__name__)


def adresse_ip(request):
    """Adresse IP de l'appelant, en tenant compte d'un éventuel proxy."""
    if request is None:
        return None
    transmise = request.META.get('HTTP_X_FORWARDED_FOR')
    if transmise:
        return transmise.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR') or None


def navigateur(request):
    """Chaîne d'identification du navigateur, tronquée."""
    if request is None:
        return ''
    return request.META.get('HTTP_USER_AGENT', '')[:500]


@receiver(user_logged_in)
def journaliser_connexion_reussie(sender, request, user, **kwargs):
    """RG12 — enregistre une connexion réussie."""
    from .models import JournalConnexion, ResultatConnexion

    try:
        JournalConnexion.objects.create(
            utilisateur=user,
            identifiantSaisi=user.identifiant,
            resultat=ResultatConnexion.SUCCES,
            adresseIP=adresse_ip(request),
            navigateur=navigateur(request),
        )
    except Exception:
        # La journalisation ne doit jamais empêcher une connexion légitime.
        logger.warning("Impossible de journaliser la connexion réussie.", exc_info=True)


@receiver(user_login_failed)
def journaliser_connexion_echouee(sender, credentials, request=None, **kwargs):
    """RG12 — enregistre une tentative de connexion échouée."""
    from .models import JournalConnexion, ResultatConnexion

    try:
        identifiants = credentials or {}
        saisi = (
            identifiants.get('identifiant')
            or identifiants.get('username')
            or ''
        )
        JournalConnexion.objects.create(
            utilisateur=None,
            identifiantSaisi=str(saisi)[:50],
            resultat=ResultatConnexion.ECHEC,
            adresseIP=adresse_ip(request),
            navigateur=navigateur(request),
        )
    except Exception:
        logger.warning("Impossible de journaliser l'échec de connexion.", exc_info=True)
