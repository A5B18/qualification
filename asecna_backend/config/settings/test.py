"""
Settings de test — étendent le développement.

Activer avec : DJANGO_SETTINGS_MODULE=config.settings.test

Pourquoi un module dédié (convention Django) plutôt que de réutiliser
`development` :

  - le hachage des mots de passe passe en MD5. PBKDF2 est conçu pour être
    lent ; chaque classe de test crée une dizaine de comptes, et le hachage
    représentait l'essentiel de la durée de la suite ;
  - la barre de débogage et la journalisation bavarde sont retirées ;
  - la journalisation est réduite aux erreurs : la sortie des tests redevient
    lisible, et les avertissements attendus (403, 400 métier) ne la noient
    plus.

Aucun réglage fonctionnel n'est modifié : les tests exercent les mêmes
validateurs, les mêmes permissions et les mêmes règles métier.
"""

from .development import *  # noqa: F401,F403
from decouple import config  # noqa

# Le lanceur de tests force DEBUG=False ; on le pose ici aussi pour que les
# commandes lancées avec ces settings (`manage.py check`) voient la même
# configuration. Sans cela, `config/urls.py` branchait la barre de débogage
# alors que ce module l'a retirée de INSTALLED_APPS, et `check` s'arrêtait sur
# « Model class debug_toolbar.models.HistoryEntry doesn't declare an explicit
# app_label ».
DEBUG = False

# Hachage rapide — réservé aux tests, jamais à un environnement servi.
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

# La base de test est celle du projet : PostgreSQL. Django crée et détruit
# `test_<DB_NAME>` autour de la suite, ce qui ne touche pas la base de
# développement.
#
# La suite tournait sur SQLite en mémoire — plus rapide, mais elle validait
# alors un moteur que personne ne sert : une contrainte nommée, un `DISTINCT
# ON`, une collation ou un `JSONB` se comportent autrement, et le test passait
# au vert sur du code que PostgreSQL refuse. Un test vert qui ne prouve rien
# coûte plus cher que quelques secondes.
#
# Pour la boucle courte, `--keepdb` évite de recréer le schéma à chaque
# lancement :
#
#     manage.py test --settings=config.settings.test --keepdb
#
# `TEST_SQLITE=True` reste disponible pour un poste sans serveur PostgreSQL.
if config('TEST_SQLITE', default=False, cast=bool):  # noqa: F405
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': ':memory:',
        }
    }

# La barre de débogage n'a pas de sens hors navigateur et ajoute un middleware
# à chaque requête de test.
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'debug_toolbar']  # noqa: F405
MIDDLEWARE = [m for m in MIDDLEWARE  # noqa: F405
              if 'debug_toolbar' not in m]

# Les quotas de connexion sont desactives : la suite enchaine des dizaines
# d'authentifications depuis la meme adresse, et un test ne doit pas echouer
# parce qu'un autre a consomme le quota. Le quota lui-meme est verifie par un
# test dedie, qui reactive un taux explicite (`override_settings`).
REST_FRAMEWORK = {  # noqa: F405
    **REST_FRAMEWORK,  # noqa: F405
    'DEFAULT_THROTTLE_RATES': {'login': None, 'password_change': None},
}

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'ERROR'},
    'loggers': {
        # `django.request` journalise en WARNING chaque 4xx. Les tests en
        # provoquent volontairement (403 attendus, 400 metier) : sans cette
        # ligne, la sortie de la suite est noyee sous des avertissements qui
        # signalent en realite des assertions reussies.
        'django': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
        'apps': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
    },
}
