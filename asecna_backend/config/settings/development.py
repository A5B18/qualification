"""
Réglages de développement — étendent base.py.

Activation : DJANGO_SETTINGS_MODULE=config.settings.development (valeur par
défaut de manage.py).

React tourne derrière le serveur de développement Vite, qui relaie /api/ vers
Django : les deux sont donc vus par le navigateur sur la **même origine**,
conformément au dossier. Aucun réglage CORS n'est nécessaire.
"""

from decouple import config  # noqa: F401

from .base import *  # noqa: F401,F403

DEBUG = True

# Le serveur Vite relaie les requêtes : son origine doit être acceptée par la
# protection CSRF de Django.
CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS',
    default='http://localhost:5173,http://127.0.0.1:5173',
).split(',')

# Journalisation : LOG_SQL=True pour imprimer chaque requête SQL.
JOURNALISER_SQL = config('LOG_SQL', default=False, cast=bool)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'detaille': {
            'format': '[{levelname}] {asctime} {module} — {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'detaille'},
    },
    'loggers': {
        'django': {'handlers': ['console'], 'level': 'INFO'},
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'DEBUG' if JOURNALISER_SQL else 'WARNING',
            'propagate': False,
        },
        'apps': {'handlers': ['console'], 'level': 'DEBUG'},
    },
}

# Courriels affichés dans la console (l'envoi de courriels est hors périmètre).
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
