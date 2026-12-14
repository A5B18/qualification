"""
Réglages d'exploitation — étendent base.py.

ENF7 : l'application tourne sur un serveur local, non publiée sur Internet.
Nginx sert les fichiers React compilés et relaie /api/ vers Gunicorn : React et
l'API partagent donc la même origine.
"""

from decouple import config

from .base import *  # noqa: F401,F403

DEBUG = False

# ENF7 — restreindre aux hôtes du réseau local.
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='').split(',') \
    if config('CSRF_TRUSTED_ORIGINS', default='') else []

# ── Sécurité ────────────────────────────────────────────────────────────────
# Le serveur est en réseau local : HTTPS n'est pas toujours disponible.
# Poser COOKIES_SECURISES=True dès que le serveur est servi en HTTPS.
COOKIES_SECURISES = config('COOKIES_SECURISES', default=False, cast=bool)

SESSION_COOKIE_SECURE = COOKIES_SECURISES
CSRF_COOKIE_SECURE = COOKIES_SECURISES
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Derrière Nginx, c'est le relais qui parle HTTPS au navigateur : Django ne
# voit, lui, qu'une requête en clair sur 127.0.0.1. Sans cet en-tête, il
# croirait la connexion non chiffrée et la redirection ci-dessous tournerait
# en boucle. L'exemple de configuration du README pose bien
# `X-Forwarded-Proto` (section 9.4).
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Rediriger vers HTTPS dès que le serveur en dispose. Tant que
# COOKIES_SECURISES vaut False, la redirection reste désactivée : l'activer
# sans certificat rendrait l'application injoignable.
SECURE_SSL_REDIRECT = COOKIES_SECURISES

# L'adresse d'une page interne n'a pas à partir avec une requête sortante.
SECURE_REFERRER_POLICY = 'same-origin'

# HSTS reste désactivé, volontairement. Il ordonne au navigateur de refuser
# tout retour en HTTP sur cet hôte pendant des mois, sans possibilité de
# passer outre. Sur un réseau local, le certificat est le plus souvent
# auto-signé ou émis par une autorité interne : le jour où il expire, HSTS
# transforme un avertissement contournable en porte close, pour tout le monde
# et sans recours côté serveur. À n'activer qu'avec un certificat reconnu et
# une procédure de renouvellement éprouvée.
SECURE_HSTS_SECONDS = 0

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'detaille': {'format': '[{levelname}] {asctime} {module} — {message}', 'style': '{'},
    },
    'handlers': {
        'fichier': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'application.log',  # noqa: F405
            'maxBytes': 5 * 1024 * 1024,
            'backupCount': 5,
            'formatter': 'detaille',
        },
    },
    'loggers': {
        'django': {'handlers': ['fichier'], 'level': 'WARNING'},
        'apps': {'handlers': ['fichier'], 'level': 'INFO'},
    },
}
