"""
Settings de développement — étend base.py.
Activer avec : DJANGO_SETTINGS_MODULE=config.settings.development
"""

from .base import *  # noqa
from decouple import config  # noqa

DEBUG = True

# En développement, on allow tous les origines CORS pour le frontend React local
CORS_ALLOW_ALL_ORIGINS = True

# =============================================================================
# Base de données
#
# PostgreSQL, comme en production : la configuration de `base.py` s'applique
# telle quelle, et les variables DB_* du `.env` suffisent.
#
# Le développement tournait auparavant sur SQLite par défaut. C'est commode,
# mais les deux moteurs ne sont pas d'accord sur ce qui compte ici : SQLite
# ne vérifie pas les clés étrangères de la même manière, accepte des
# `DISTINCT` que PostgreSQL refuse, compare les chaînes sans tenir compte de
# la collation et n'a ni type `JSONB` ni contraintes nommées. Un écart ne se
# voyait donc qu'une fois en production — l'endroit le plus coûteux pour
# l'apprendre.
#
# `USE_SQLITE=True` dans le `.env` retombe sur SQLite, pour une démonstration
# sur un poste où aucun serveur n'est installé.
USE_SQLITE = config('USE_SQLITE', default=False, cast=bool)  # noqa

if USE_SQLITE:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
# =============================================================================

# =============================================================================
# Journalisation
#
# Le journal SQL est desormais optionnel (`LOG_SQL=True` dans .env). Il etait
# actif en permanence : chaque requete de chaque page imprimait son SQL, la
# console devenait illisible, et la suite de tests passait l'essentiel de son
# temps a formater des messages de journal.
# =============================================================================
LOG_SQL = config('LOG_SQL', default=False, cast=bool)  # noqa

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {module} — {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {'handlers': ['console'], 'level': 'INFO'},
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'DEBUG' if LOG_SQL else 'WARNING',
            'propagate': False,
        },
        'apps': {'handlers': ['console'], 'level': 'DEBUG'},
    },
}

# Email en console en développement
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Debug toolbar (optionnel)
try:
    import debug_toolbar  # noqa
    INSTALLED_APPS += ['debug_toolbar']
    MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
    INTERNAL_IPS = ['127.0.0.1']
except ImportError:
    pass
