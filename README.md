# Application de suivi des agents — unité QIP

Suivi du parcours des agents de l'unité QIP (service MIRE-I), ASECNA Burkina Faso :
période d'essai, mentorat, formations, qualification EAMAC, maintien de
qualification, évaluations en ligne, documents et carnet ARCEP.

> **État : lot 1 terminé.** Le socle et le module « comptes » (UC1 à UC5) sont
> conformes à la conception. Les lots 2 à 7 restent à faire — voir
> [AUDIT.md](AUDIT.md) pour l'état des lieux et le plan.

---

## 1. Architecture

| Couche | Technologie | Rôle dans les diagrammes de séquence |
|---|---|---|
| Interface | React 19 + Vite + TypeScript | ligne de vie « boundary » |
| Serveur | Django 5.2 + Django REST Framework | ligne de vie « control » |
| Données | PostgreSQL 18 | ligne de vie « entity » |

Le back-end **expose une API JSON sous `/api/` et ne produit aucune page HTML**.
Le front-end est une application monopage qui passe uniquement par cette API.
Les deux sont servis sur la **même origine** : c'est la condition pour que le
cookie de session et le jeton CSRF circulent normalement.

**Authentification : session Django + jeton CSRF.** Le projet n'utilise aucun
jeton JWT.

### Applications Django (figure D1)

```
apps/
├── comptes/       Utilisateur, Role, Unite, JournalConnexion   (ne dépend d'aucune autre)
├── parcours/      période d'essai, mentorat, formations, maintien
├── evaluations/   questions, évaluations, copies, corrections
├── cours/         supports de cours
├── documents/     documents produits et validés
└── carnet/        carnet ARCEP
```

---

## 2. Prérequis

- **Python 3.12 ou plus** (développé et testé sous 3.14)
- **PostgreSQL 17 ou 18**
- **Node.js 20 ou plus** (développé sous 24)

---

## 3. Installation

### 3.1 Base de données

```sql
CREATE DATABASE asecna_qip;
```

### 3.2 Back-end

```bash
cd asecna_backend

python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # Linux / macOS

pip install -r requirements/development.txt
```

Créer le fichier `.env` à partir de `.env.example` :

```ini
# Base de données
DB_NAME=asecna_qip
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe
DB_HOST=localhost
DB_PORT=5432

# True seulement pour une démonstration sur un poste sans PostgreSQL
USE_SQLITE=False

# Django — remplacer par une valeur aléatoire en exploitation
SECRET_KEY=django-insecure-dev-asecna-local
ALLOWED_HOSTS=localhost,127.0.0.1
```

> ⚠️ `.env` n'est pas versionné : il contient le mot de passe de la base.
> `SECRET_KEY` et `DB_PASSWORD` ne doivent jamais figurer dans le code.

Appliquer les migrations et créer le jeu de démonstration :

```bash
python manage.py migrate
python manage.py donnees_demo
python manage.py runserver
```

L'API répond sur `http://127.0.0.1:8000/api/v1/`, sa documentation sur
`http://127.0.0.1:8000/api/docs/`.

### 3.3 Front-end

```bash
cd frontend
npm install
npm run dev
```

L'application s'ouvre sur `http://localhost:5173`. Le serveur Vite relaie
`/api/` et `/media/` vers Django : **ouvrez toujours l'application sur le port
5173**, jamais directement sur le port 8000, sinon la session et le jeton CSRF
ne fonctionneront pas.

---

## 4. Comptes de démonstration

`python manage.py donnees_demo` crée une unité et un compte par rôle, plus un
compte cumulant deux rôles (RG22). Mot de passe commun : **`Demo2026!QIP`**.

| Identifiant | Nom | Rôle(s) |
|---|---|---|
| `a.zongo` | Alassane ZONGO | administrateur |
| `f.kabore` | Fatoumata KABORÉ | agent |
| `i.sawadogo` | Issa SAWADOGO | mentor |
| `m.ouedraogo` | Mariam OUÉDRAOGO | évaluateur |
| `b.traore` | Boukary TRAORÉ | instructeur |
| `s.compaore` | Salimata COMPAORÉ | chef d'unité |
| `r.nikiema` | Rasmané NIKIEMA | responsable |
| `a.sankara` | Aminata SANKARA | **agent + mentor** (RG22) |

Ces données sont fictives. Les captures du chapitre 3 ne doivent jamais
montrer de vrais dossiers d'agents.

```bash
python manage.py donnees_demo --reinitialiser   # recréer le jeu
```

---

## 5. Tests

```bash
cd asecna_backend
python manage.py test                 # toute la suite
python manage.py test apps.comptes    # les règles du lot 1
```

Les règles de gestion sont vérifiées **au niveau de l'API**, comme le demande
le dossier de développement.

| Règle | Où elle est testée |
|---|---|
| RG12 — toute connexion est journalisée | `apps/comptes/tests.py::TestAuthentification` |
| RG13 — un agent, une seule unité | `apps/comptes/tests.py::TestUniteUnique` |
| RG15 — un agent n'accède qu'à ses données | `apps/comptes/tests.py::TestCloisonnementDesDonnees` |
| RG22 — cumul de rôles | `apps/comptes/tests.py::TestCumulDeRoles` |
| ENF2 — contrôle d'accès par rôle | `apps/comptes/tests.py::TestControleAccesParRole` |

---

## 6. Rôles et permissions

Sept rôles concrets sont stockés dans la table `Role` ; un utilisateur peut en
cumuler plusieurs (RG22).

« **Approbateur** » est un rôle **abstrait** : le chef d'unité et le
responsable en héritent tous les droits. Il n'est jamais stocké en base ; il
s'exprime par `role_requis(*ROLES_APPROBATEUR)`.

Chaque vue API déclare ses rôles via `apps.comptes.permissions.role_requis()`,
qui répond 403 lorsque l'utilisateur ne détient aucun des rôles attendus (ENF2).

```python
from apps.comptes.permissions import role_requis
from apps.comptes.models import LibelleRole

class VueExemple(APIView):
    permission_classes = [role_requis(LibelleRole.EVALUATEUR)]
```

---

## 7. Sauvegarde et restauration (ENF8)

### Sauvegarder

```bash
pg_dump -h localhost -U postgres -d asecna_qip -F p -f sauvegardes/asecna_qip_$(date +%Y%m%d).sql
```

À planifier quotidiennement (tâche planifiée Windows ou `cron`).
Un script de sauvegarde complet sera fourni au lot 7.

### Restaurer

```bash
createdb -h localhost -U postgres asecna_qip_restaure
psql -h localhost -U postgres -d asecna_qip_restaure -f sauvegardes/asecna_qip_20261130.sql
```

### Sauvegardes du lot 1

Le dossier `asecna_backend/sauvegardes/` contient l'état d'avant la
restructuration :

- `asecna_dev_avant_lot1_*.sql` — dump PostgreSQL complet ;
- `db_sqlite3_avant_lot1_*.sqlite3` — copie de la base SQLite ;
- `donnees_avant_lot1.json` — export des 310 objets applicatifs.

La base `asecna_dev` **n'a pas été modifiée** : elle reste disponible telle
quelle. La nouvelle base est `asecna_qip`.

---

## 8. Commandes de gestion

| Commande | Rôle |
|---|---|
| `python manage.py donnees_demo` | jeu de données de démonstration |
| `python manage.py transferer_donnees <fichier.json>` | réinjecte l'export d'avant le lot 1 dans les six applications |

---

## 9. Mise en exploitation (aperçu — détaillé au lot 7)

ENF7 : l'application tourne sur un serveur local, non publiée sur Internet.

```
Navigateur ──HTTP──► Nginx ──┬──► fichiers React compilés (frontend/dist)
                             └──► /api/ ──► Gunicorn ──TCP/IP──► PostgreSQL
```

```bash
export DJANGO_SETTINGS_MODULE=config.settings.production
python manage.py collectstatic
gunicorn config.wsgi:application --bind 127.0.0.1:8000
```

`DEBUG=False` et `ALLOWED_HOSTS` limité au réseau local sont déjà posés par
`config/settings/production.py`.

---

## 10. Documents du projet

| Fichier | Contenu |
|---|---|
| [AUDIT.md](AUDIT.md) | état des lieux, conformité RG1–RG24 et UC1–UC26, plan des lots |
| [GUIDE_DE_TESTS.md](GUIDE_DE_TESTS.md) | guide de tests manuels |
| `frontend/src/pages/_a_reprendre_lots_2_a_7/` | pages de l'ancienne application, à reprendre lot par lot |
