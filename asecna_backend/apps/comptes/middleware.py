"""
Intergiciel de journalisation des actions (ENF3).

Enregistre chaque requête POST/PUT/PATCH/DELETE d'un utilisateur connecté dans
JournalAction. Hors spécification, conservé sur décision : il complète
JournalConnexion pour la traçabilité.

Placé après AuthenticationMiddleware (voir config/settings/base.py).
"""

import json
import logging

logger = logging.getLogger(__name__)


class JournalActionMiddleware:
    """Trace les actions mutantes des utilisateurs connectés."""

    METHODES_ECRITURE = frozenset({'POST', 'PUT', 'PATCH', 'DELETE'})
    CHEMINS_EXCLUS = ('/api/schema/', '/api/docs/', '/api/redoc/', '/static/', '/media/', '/admin/')
    #: Jamais stockés en clair dans le journal.
    CHAMPS_SENSIBLES = (
        'password', 'motDePasse', 'ancienMotDePasse', 'nouveauMotDePasse',
        'password1', 'password2',
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Le corps d'une requête n'est lisible qu'une fois : on le capture avant
        # que la vue ne le consomme.
        corps = self._corps_requete(request)
        reponse = self.get_response(request)

        if (
            request.method in self.METHODES_ECRITURE
            and hasattr(request, 'user')
            and request.user.is_authenticated
            and not any(request.path.startswith(c) for c in self.CHEMINS_EXCLUS)
        ):
            self._journaliser(request, reponse, corps)

        return reponse

    def _corps_requete(self, request):
        """Corps JSON de la requête, expurgé des champs sensibles."""
        if request.method not in self.METHODES_ECRITURE:
            return None
        type_contenu = request.content_type or ''
        if 'application/json' not in type_contenu:
            return None
        try:
            donnees = json.loads(request.body or b'{}')
        except (ValueError, UnicodeDecodeError):
            return None
        if isinstance(donnees, dict):
            for champ in self.CHAMPS_SENSIBLES:
                donnees.pop(champ, None)
        return donnees

    def _journaliser(self, request, reponse, corps):
        try:
            from .models import JournalAction

            JournalAction.objects.create(
                utilisateur=request.user,
                methode=request.method,
                chemin=request.path[:300],
                codeReponse=reponse.status_code,
                adresseIP=self._adresse_ip(request),
                navigateur=request.META.get('HTTP_USER_AGENT', '')[:500],
                donnees=corps,
            )
        except Exception:
            # Un journal raté ne doit jamais faire échouer une requête.
            logger.warning("Impossible de journaliser l'action.", exc_info=True)

    @staticmethod
    def _adresse_ip(request):
        transmise = request.META.get('HTTP_X_FORWARDED_FOR')
        if transmise:
            return transmise.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR') or None
