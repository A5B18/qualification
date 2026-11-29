.PHONY: help install shell run migrations migrate superuser test test-keepdb coverage check fixtures demo createdb clean

SETTINGS = config.settings.development
# Les tests ont leur propre module de settings (hachage rapide, pas de barre
# de debogage, journalisation reduite). Ils tournent sur PostgreSQL, comme le
# developpement et la production : une base de test sur un autre moteur
# validait du code que le moteur servi refuse.
TEST_SETTINGS = config.settings.test
PYTHON   = .\venv\Scripts\python
PIP      = .\venv\Scripts\pip

help:
	@echo "Commandes disponibles (sans Docker) :"
	@echo "  install     Installe les dependances de developpement"
	@echo "  createdb    Cree la base PostgreSQL de developpement"
	@echo "  run         Lance le serveur (PostgreSQL, DEBUG=True)"
	@echo "  migrations  Genere les fichiers de migration"
	@echo "  migrate     Applique les migrations"
	@echo "  superuser   Cree un superutilisateur admin"
	@echo "  fixtures    Charge les donnees initiales (unites, specialites)"
	@echo "  demo        Charge le jeu de donnees de demonstration"
	@echo "  test        Lance tous les tests unitaires"
	@echo "  test-keepdb Idem, en gardant la base de test (boucle courte)"
	@echo "  coverage    Lance les tests avec mesure de couverture"
	@echo "  check       Verifie le projet, les migrations et le schema OpenAPI"
	@echo "  shell       Lance le shell Django interactif"
	@echo "  clean       Supprime les fichiers __pycache__ et .pyc"

install:
	$(PIP) install -r requirements\development.txt

run:
	$(PYTHON) manage.py runserver --settings=$(SETTINGS)

# La base n'existe pas au premier demarrage : `migrate` echouerait sur
# « database "asecna_dev" does not exist ». On la cree par le serveur, sans
# client psql a installer.
createdb:
	$(PYTHON) manage.py creer_base --settings=$(SETTINGS)

migrations:
	$(PYTHON) manage.py makemigrations --settings=$(SETTINGS)

migrate:
	$(PYTHON) manage.py migrate --settings=$(SETTINGS)

superuser:
	$(PYTHON) manage.py createsuperuser --settings=$(SETTINGS)

fixtures:
	$(PYTHON) manage.py loaddata fixtures/initial_data.json --settings=$(SETTINGS)

# `scripts/create_demo_data.py` etait l'ancien script autonome : il ne
# couvrait plus tous les modules et n'etait pas idempotent. La commande
# de gestion `seed_demo` l'a remplace (c'est elle que documentent le
# README et le guide de tests).
demo:
	$(PYTHON) manage.py seed_demo --settings=$(SETTINGS)

test:
	$(PYTHON) manage.py test --settings=$(TEST_SETTINGS) --verbosity=2

# Boucle courte : la base de test est conservee d'un lancement a l'autre, ce
# qui epargne la creation du schema (une trentaine de migrations).
test-keepdb:
	$(PYTHON) manage.py test --settings=$(TEST_SETTINGS) --keepdb --verbosity=2

coverage:
	$(PYTHON) -m coverage run manage.py test --settings=$(TEST_SETTINGS)
	$(PYTHON) -m coverage report
	$(PYTHON) -m coverage html

check:
	$(PYTHON) manage.py check --settings=$(SETTINGS)
	$(PYTHON) manage.py makemigrations --check --dry-run --settings=$(SETTINGS)
	$(PYTHON) manage.py spectacular --file schema.yml --fail-on-warn --settings=$(SETTINGS)

shell:
	$(PYTHON) manage.py shell --settings=$(SETTINGS)

clean:
	for /d /r . %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d"
	del /s /q *.pyc 2>nul || true
