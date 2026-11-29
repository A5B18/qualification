"""
Création de la base de données de développement.

`migrate` échoue au premier démarrage tant que la base n'existe pas :
« database "asecna_dev" does not exist ». La créer demandait jusqu'ici un
client `psql` — que l'installateur Windows de PostgreSQL ne met pas dans le
PATH — ou pgAdmin. Cette commande s'en passe : elle se connecte à la base
d'administration `postgres` avec les identifiants du projet, et y crée la
base nommée par `DB_NAME`.

    manage.py creer_base --settings=config.settings.development

Elle est idempotente : si la base existe, elle le dit et s'arrête.

Le pilote est appelé directement plutôt qu'au travers d'une connexion
Django : `CREATE DATABASE` ne peut pas s'exécuter dans une transaction, et
Django n'expose pas d'API publique pour créer une base — son propre lanceur
de tests passe par un helper privé (`connection._nodb_cursor()`) dont nous ne
voulons pas dépendre.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Crée la base de données PostgreSQL du projet si elle n'existe pas."

    def add_arguments(self, parser):
        parser.add_argument(
            '--database', default='default',
            help="Alias de la connexion à créer (défaut : « default »).",
        )

    def handle(self, *args, **options):
        import psycopg

        alias = options['database']
        try:
            reglages = settings.DATABASES[alias]
        except KeyError:
            raise CommandError(f"Aucune connexion « {alias} » dans DATABASES.")

        if 'postgresql' not in reglages['ENGINE']:
            raise CommandError(
                f"La connexion « {alias} » n'est pas PostgreSQL "
                f"({reglages['ENGINE']}) : aucune base à créer."
            )

        nom = reglages['NAME']
        if not nom:
            raise CommandError('DB_NAME est vide : rien à créer.')

        try:
            with psycopg.connect(
                host=reglages['HOST'] or 'localhost',
                port=reglages['PORT'] or 5432,
                user=reglages['USER'],
                password=reglages['PASSWORD'],
                dbname='postgres',
                connect_timeout=reglages.get('OPTIONS', {}).get('connect_timeout', 10),
                autocommit=True,
            ) as connexion:
                existe = connexion.execute(
                    'SELECT 1 FROM pg_database WHERE datname = %s', [nom]
                ).fetchone()
                if existe:
                    self.stdout.write(f'La base « {nom} » existe déjà.')
                    return
                # Un identifiant ne peut pas être passé en paramètre lié ; il
                # vient des réglages, pas d'une saisie, et on le cite.
                connexion.execute(
                    psycopg.sql.SQL('CREATE DATABASE {}').format(
                        psycopg.sql.Identifier(nom)
                    )
                )
        except psycopg.OperationalError as erreur:
            raise CommandError(
                f"Connexion au serveur PostgreSQL impossible : "
                f"{str(erreur).strip()}\n"
                f"Vérifiez DB_USER, DB_PASSWORD, DB_HOST et DB_PORT dans le .env "
                f"(serveur visé : {reglages['USER']}@{reglages['HOST']}:{reglages['PORT']})."
            ) from erreur
        except psycopg.Error as erreur:
            raise CommandError(f"Création de « {nom} » impossible : {erreur}") from erreur

        self.stdout.write(self.style.SUCCESS(
            f'Base « {nom} » créée. Appliquez les migrations :\n'
            '  manage.py migrate --settings=config.settings.development'
        ))
