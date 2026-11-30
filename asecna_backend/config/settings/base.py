"""
Réglages communs à tous les environnements.

Ne jamais utiliser ce module directement : passer par `development` ou
`production`.

Conformité au dossier de développement :
  - back-end Django + Django REST Framework, API JSON sous /api/ ;
  - authentification par session Django + jeton CSRF, aucun jeton JWT ;
  - PostgreSQL, paramètres sensibles lus depuis .env ;
  - interface en français, fuseau Africa/Ouagadougou.
"""

from pathlib import Path

from decouple import config

# Racine du projet (asecna_backend/)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-a-changer-en-exploitation')

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

# =============================================================================
# Applications
# =============================================================================
APPLICATIONS_DJANGO = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

APPLICATIONS_TIERCES = [
    'rest_framework',
    'drf_spectacular',
]

# Les six applications de la conception (diagramme de paquetages, figure D1).
# `comptes` ne dépend d'aucune autre ; toutes les autres en dépendent.
APPLICATIONS_PROJET = [
    'apps.comptes',
    'apps.parcours',
    'apps.evaluations',
    'apps.cours',
    'apps.documents',
    'apps.carnet',
]

INSTALLED_APPS = APPLICATIONS_DJANGO + APPLICATIONS_TIERCES + APPLICATIONS_PROJET

# =============================================================================
# Intergiciels
# =============================================================================
# React et l'API sont servis sur la même origine : aucun intergiciel CORS.
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'apps.comptes.middleware.JournalActionMiddleware',  # ENF3
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# =============================================================================
# Base de données — PostgreSQL, paramètres lus depuis .env
# =============================================================================
# USE_SQLITE=True permet une démonstration sur un poste sans serveur
# PostgreSQL. Le développement normal et l'exploitation utilisent PostgreSQL.
UTILISER_SQLITE = config('USE_SQLITE', default=False, cast=bool)

if UTILISER_SQLITE:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': config('DB_NAME', default='asecna_dev'),
            'USER': config('DB_USER', default='postgres'),
            'PASSWORD': config('DB_PASSWORD', default=''),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='5432'),
            'OPTIONS': {'connect_timeout': 10},
        }
    }

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# =============================================================================
# Modèle utilisateur
# =============================================================================
# Un seul modèle utilisateur personnalisé pour tout le projet.
AUTH_USER_MODEL = 'comptes.Utilisateur'

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
]

LOGIN_URL = '/api/v1/comptes/connexion/'

# =============================================================================
# Django REST Framework — session + CSRF, aucun jeton
# =============================================================================
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        # ENF2 : rien n'est accessible sans session ouverte ; chaque vue
        # restreint ensuite par rôle avec role_requis().
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.StandardPagination',
    'PAGE_SIZE': 20,
    'EXCEPTION_HANDLER': 'core.exceptions.custom_exception_handler',
}

# =============================================================================
# Sessions et protection CSRF
# =============================================================================
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
# Session expirée après inactivité (recommandation de sécurité, §7 du dossier).
SESSION_COOKIE_AGE = config('SESSION_COOKIE_AGE', default=8 * 3600, cast=int)
SESSION_SAVE_EVERY_REQUEST = True          # prolonge la session à chaque action
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# React lit le jeton CSRF dans le cookie : il ne doit donc pas être HttpOnly.
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_USE_SESSIONS = False

# =============================================================================
# Documentation de l'API
# =============================================================================
SPECTACULAR_SETTINGS = {
    'TITLE': "API — suivi des agents de l'unité QIP",
    'DESCRIPTION': "API JSON de l'application de suivi des agents (ASECNA, service MIRE-I).",
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

# =============================================================================
# Internationalisation
# =============================================================================
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Ouagadougou'
USE_I18N = True
USE_TZ = True

# =============================================================================
# Fichiers statiques et déposés
# =============================================================================
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

#: RG24 — taille maximale d'un fichier déposé (5 Mo). Appliquée par les
#: validateurs de PieceDossier.fichier et Cours.fichier (lots 2 et 5).
TAILLE_MAX_FICHIER_OCTETS = 5 * 1024 * 1024

# =============================================================================
# Mots de passe
# =============================================================================
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
