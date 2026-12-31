# Application de suivi des agents — unité QIP

Suivi du parcours des agents de l'unité QIP (service MIRE-I), ASECNA Burkina Faso :
période d'essai, mentorat, formations, qualification EAMAC, maintien de
qualification, évaluations en ligne, documents et carnet ARCEP.

> **État : les sept lots sont terminés.** Les vingt-six cas d'utilisation
> (UC1 à UC26) sont réalisés et conformes à la conception : comptes et rôles
> (UC1–UC5), parcours de l'agent (UC6–UC12, UC26), banque de questions et
> génération des évaluations (UC13, UC14), composition et correction
> (UC15–UC18), cours (UC19, UC20), documents (UC21, UC22, UC25) et carnet
> ARCEP (UC23, UC24). Voir [AUDIT.md](AUDIT.md) pour la traçabilité
> règle par règle et les écarts restants.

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
├── parcours/      PeriodeEssai, Mentorat, Formation, Qualification, PieceDossier
├── evaluations/   Question, Proposition, Evaluation, Copie, Reponse, AvisCorrection
├── cours/         supports de cours
├── documents/     documents produits et validés
└── carnet/        carnet ARCEP
```

Un seul modèle **hors diagramme de classes** subsiste dans `parcours` :

| Modèle | Raison | État |
|---|---|---|
| `ProfilAgent` | porte `specialite`, `notes` et l'ancien statut archivé | conservé, décision en attente |

`CatalogueFormation` (l'ancien `Training`) a été supprimé au lot 5, une fois
`cours` détaché : un cours porte désormais un **thème**, et non une formation.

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
compte cumulant deux rôles (RG22). Mot de passe commun : **`password`**.

> Ce mot de passe a été retenu par l'unité pour la démonstration :
> l'application tourne en réseau local et ces comptes ne portent que des
> données fictives. Il est volontairement simple ; un administrateur qui le
> saisirait depuis l'écran UC2 le verrait refusé par les validateurs de
> Django (« mot de passe trop courant »).

| Identifiant | Nom | Rôle(s) |
|---|---|---|
| `alassane.zongo` | Alassane ZONGO | administrateur |
| `fatoumata.kabore` | Fatoumata KABORÉ | agent |
| `issa.sawadogo` | Issa SAWADOGO | mentor |
| `mariam.ouedraogo` | Mariam OUÉDRAOGO | évaluateur |
| `boukary.traore` | Boukary TRAORÉ | instructeur |
| `salimata.compaore` | Salimata COMPAORÉ | chef d'unité |
| `rasmane.nikiema` | Rasmané NIKIEMA | responsable |
| `aminata.sankara` | Aminata SANKARA | **agent + mentor** (RG22) — qualifiée, elle porte l'évaluation de maintien |
| `hamadou.diallo` | Hamadou DIALLO | agent (mentorat terminé et évalué) |

> **Identifiant de connexion** : il est distinct du matricule et suit la
> convention **`prenom.nom`**, en minuscules et sans accents
> (`Rasmané NIKIEMA` → `rasmane.nikiema`). Il est construit automatiquement à
> la création d'un compte ; en cas d'homonymie, un numéro est ajouté
> (`paul.ouedraogo`, `paul.ouedraogo2`).

Ces données sont fictives. Les captures du chapitre 3 ne doivent jamais
montrer de vrais dossiers d'agents.

```bash
python manage.py donnees_demo                   # créer ou compléter le jeu
python manage.py donnees_demo --reinitialiser   # le recréer de zéro
```

Chaque étape de la commande est **idempotente** : une seconde exécution ne
duplique rien, elle complète ce qui manque. C'est ce qui permet de la relancer
après un essai manuel sans tout perdre.

### Ce que le jeu permet d'essayer

Le jeu ne se contente pas de comptes : il place au moins un objet par chemin
fonctionnel, **et un objet qui démontre le refus**, sans quoi une règle comme
RG17 ne se voit pas.

| Écran | Ce qui est en place | Ce que cela démontre |
|---|---|---|
| Documents · Documents à valider | rapport de période d'essai **validé**, rapport de fin de mentorat **validé**, bordereau **en attente**, bordereau **rejeté** avec motif | RG17 : seuls les deux premiers se téléchargent ; les autres sont refusés par le serveur |
| Mon carnet · Carnets à viser | un carnet **validé**, un carnet dont le visa a été relancé par un ajout postérieur | UC24 et RG10 |
| Mes notes · Corrections | une copie **validée** (85/100, avec un avis), une copie **corrigée** en attente de validation | UC16, UC17, UC18 et RG16 : la copie corrigée ne se télécharge qu'une fois validée |
| Cours et supports | quatre supports **avec fichier**, dont un brouillon | UC20 : le téléchargement passe par l'API ; le brouillon est refusé aux agents |
| Mes pièces | quatre pièces, toutes avec un PDF ouvrable | UC26 et RG24 |
| Mon parcours · Périodes d'essai | essai à J-14, essai renouvelé puis concluant, mentorat en cours, mentorat terminé et noté, qualification dont le maintien est dans deux mois, stage en attente de résultat | RG2, RG3, RG5, RG8, RG19, RG20, UC11 |
| Banque de questions · Générer | plus de mille questions sur les trois parties, une évaluation d'essai ouverte de cent questions | RG4, RG11, RG23 |
| Mes évaluations · Composer | l'évaluation de qualification ouverte par le semis, que **Bintou ZERBO (0011)**, **Adama SOMÉ (0010)** et **Karim OUATTARA (0012)** n'ont pas rendue | UC15 et RG18 : composer consomme l'accès, d'où trois agents vierges plutôt qu'un |
| Les cinq écrans cantonnés | une **seconde unité** pourvue, `MIRE-RSI-MTO`, avec son chef, son évaluateur, son instructeur, son mentor, son responsable et cinq agents | le chef de QIP y voit 7 périodes d'essai, celui de RSI/MTO en voit 5, aucune en commun, et l'administrateur les 15 (ENF2) |

Les PDF du jeu (pièces, supports) sont **réellement engendrés** par
`core/pdf.py`, le même module que les rapports et le carnet : le dépôt ne
porte aucun fichier binaire de démonstration, et le fichier téléchargé
s'ouvre vraiment.

### Mise en page des documents officiels

Les canevas de l'unité QIP n'ayant pas été communiqués, la présentation suit
les **conventions de la rédaction administrative** :

- le **timbre** en haut à gauche — logo de l'ASECNA, organisme,
  représentation, service, unité ;
- le **lieu et la date** en haut à droite, en toutes lettres
  (« Ouagadougou, le 18 novembre 2026 ») ;
- la **référence** sous le timbre — « N° ______/ASECNA/RBF/MIRE-I/QIP », le
  numéro restant à porter à la main : il est attribué au registre, pas par
  l'application ;
- le **titre** en capitales entre deux filets, puis l'**objet** ;
- la **suscription** — « À Monsieur le Représentant de l'ASECNA au Burkina
  Faso » — sur le bordereau d'envoi, qui est une pièce adressée ;
- le **bloc de signature** : qualité du signataire, blanc, trait (EF27) ;
- les **ampliations**, et la **pagination** en pied de page.

Le bordereau d'envoi porte en outre son tableau réglementaire à trois
colonnes : *Nombre de pièces*, *Désignation des pièces*, *Observations*.

Les **deux rapports et la copie corrigée** s'ouvrent en outre sur une section
**« Synthèse »** : un commentaire de quelques lignes sur l'agent, **tiré des
données** et sans jugement — l'appréciation reste aux avis qui suivent. La
copie corrigée porte **deux signatures**, celle de l'évaluateur et celle de
l'agent qui en accuse réception.

Tout cela vit dans `core/pdf.py` sous forme de briques ; les trois canevas
(`apps/documents/canevas.py`, `apps/carnet/canevas.py`,
`apps/evaluations/canevas.py`) ne font que les assembler. Dès que les canevas officiels seront fournis, ces trois fichiers
suffisent à la reprise. Verrouillé par `core/tests_pdf.py`.

### Où va chaque rôle

| Rôle | Écrans accessibles |
|---|---|
| agent | Mon parcours · Mes pièces · Mes évaluations · Mes notes · Cours · Mes documents · **Mon carnet ARCEP** |
| mentor | Mes mentorés · Produire un document · Cours |
| évaluateur | Périodes d'essai · Résultats EAMAC · Échéances · Banque de questions · Générer une évaluation · Corrections · Produire un document |
| instructeur | Formations et stages · **Déposer un cours** · Produire un document |
| chef d'unité | Périodes d'essai · Affecter un mentor · Formations · Échéances · Corrections · Documents à valider · **Carnets à viser** |
| responsable | Périodes d'essai · Échéances · Corrections · Documents à valider |
| administrateur | Comptes et dossiers · Unités · Journal des connexions, et tous les écrans ci-dessus |

Le menu n'affiche que les entrées correspondant aux rôles détenus. Ce
filtrage n'est qu'un confort : le contrôle d'accès réel est appliqué par le
serveur (`role_requis()`, ENF2), et vérifié par les tests.

Le rôle dit *ce que* l'on voit ; l'unité dit *de qui*. Un rôle d'encadrement
ne porte que sur **les agents de sa propre unité** — Comptes et dossiers,
Carnets ARCEP, Périodes d'essai, Mentorats, Formations, Pièces du dossier et
Corrections sont tous cantonnés ainsi. RG15 reste prioritaire : un agent
simple ne voit que lui-même. Seul l'administrateur traverse les unités
(ENF2).

Deux précisions sur ce tableau :

- L'entrée « Mes documents » s'intitule **« Documents »** pour tout rôle qui
  voit au-delà de son propre dossier (RG15) : l'écran lui montre alors les
  documents de tous les agents, et le titre doit le dire.
- Pour l'administrateur, la rubrique **Administration** est placée juste après
  « Général » : son menu compte dix-neuf entrées, et elle tombait autrement
  sous la ligne de flottaison.

---

## 5. Tests

```bash
cd asecna_backend
python manage.py test                 # toute la suite
python manage.py test apps.comptes    # les règles du lot 1
```

Les règles de gestion sont vérifiées **au niveau de l'API**, comme le demande
le dossier de développement.

**Lot 1 — `apps/comptes/tests.py`**

| Règle | Classe de test |
|---|---|
| RG12 — toute connexion est journalisée | `TestAuthentification` |
| RG13 — un agent, une seule unité | `TestUniteUnique` |
| RG15 — un agent n'accède qu'à ses données | `TestCloisonnementDesDonnees` |
| RG22 — cumul de rôles | `TestCumulDeRoles` |
| ENF2 — contrôle d'accès par rôle | `TestControleAccesParRole` |

**Lot 2 — `apps/parcours/tests.py`**

| Règle | Classe de test |
|---|---|
| RG1 — période d'essai de 3 mois | `TestDureePeriodeEssai` |
| RG2 — renouvelable une seule fois | `TestRenouvellementPeriodeEssai` |
| RG3 — évaluation à J-14 | `TestAlerteEvaluationEssai` |
| RG5 — mentorat réussi à 70/100 | `TestEvaluationMentorat` |
| RG7 — rupture de contrat | `TestRuptureContrat` |
| RG8 — mentor après un essai concluant | `TestAffectationMentor` |
| RG14 — l'étape se déduit des données | `TestEtapeParcours` |
| RG19 — un seul mentor à la fois | `TestMentorUnique` |
| RG20 — maintien à 2 ans, alerte à 3 mois | `TestEcheanceMaintien` |
| RG24 — fichier de 5 Mo au plus | `TestDepotPieces` |

**Lot 3 — `apps/evaluations/tests.py`**

| Règle | Classe de test |
|---|---|
| RG4 — trois parties de l'évaluation d'essai | `TestTroisPartiesEssai` |
| RG11 — difficulté de 1 à 5 | `TestDifficulteQuestion` |
| RG11 — versions des questions | `TestVersionsQuestion` |
| RG21 — tirage sans remise, banque insuffisante | `TestTirageQuestions` |
| RG18, RG23 — opérations de l'évaluation | `TestOperationsEvaluation` |

**Lot 4 — `apps/evaluations/tests_lot4.py`**

| Règle | Classe de test |
|---|---|
| RG9 — correction automatique des QCM | `CorrectionAutomatiqueTest` |
| RG16 — la note n'est visible qu'après validation | `VisibiliteNoteTest` |
| RG18 — une seule composition par évaluation | `CompositionUniqueTest` |
| RG23 — créneau et sauvegarde périodique | `CreneauCompositionTest` |
| UC16, UC17 — validation et avis de correction | `ValidationCorrectionTest`, `AvisCorrectionTest` |
| T19 à T22 — scénarios d'acceptation | `ScenariosAcceptationTest` |

**Lot 5 — `apps/cours/tests.py`**

| Règle | Classe de test |
|---|---|
| UC19 — dépôt réservé à l'instructeur (ENF2) | `DepotCoursTest` |
| UC20 — regroupement par thème | `ConsultationCoursTest` |
| RG24 — fichier de 5 Mo au plus | `DepotCoursTest` |

**Lot 6 — `apps/documents/tests.py`**

| Règle | Classe de test |
|---|---|
| RG6 — les trois documents suivent un canevas | `ProductionDocumentTest` |
| EF27 — espace de signature dans le PDF | `ProductionDocumentTest` |
| RG17 — téléchargement réservé aux documents validés | `TelechargementDocumentTest` |
| Figure D7 — un rejet exige un motif | `DecisionDocumentTest` |
| T23, T24 — scénarios d'acceptation | `ScenariosAcceptationTest` |

**Lot 7 — `apps/carnet/tests.py`**

| Règle | Classe de test |
|---|---|
| RG10 — un seul carnet par agent | `UniciteCarnetTest` |
| RG10 — **tout ajout relance la validation** | `RelanceValidationTest` |
| UC23 — consignation par l'agent (RG15) | `ApiConsignationTest` |
| UC24 — visa du chef d'unité (ENF2) | `ApiValidationTest` |
| UC24 — édition du carnet validé (EF27) | `TelechargementCarnetTest` |
| T25, T26 — scénarios d'acceptation | `ScenariosAcceptationTest` |

**Exigences non fonctionnelles — `tests/test_exigences_non_fonctionnelles.py`**

| Exigence | Classe de test |
|---|---|
| ENF2 — aucune route d'API ouverte sans session | `ControleAccesGeneralTest` |
| ENF4 — paramètres sensibles hors du code | `ParametresSensiblesTest` |
| ENF5 — temps de réponse avec 100 agents en base | `TempsDeReponseTest` |
| ENF6, ENF7 — journalisation et réglages d'exploitation | `ReglagesExploitationTest` |
| ENF8 — script de sauvegarde planifiée | `SauvegardePlanifieeTest` |

**Contrat d'API — `tests/test_api_contract.py`** : chaque route exposée répond
sans erreur serveur, et chaque rôle atteint les écrans de son menu.

### Mesure détaillée du temps de réponse (ENF5)

```bash
python manage.py mesurer_temps_reponse                      # 100 agents, 5 appels par écran
python manage.py mesurer_temps_reponse --agents 200
python manage.py mesurer_temps_reponse --nettoyer            # retire le jeu de mesure
```

La commande crée une centaine d'agents fictifs (préfixe `PERF-`), chronomètre
les douze écrans les plus chargés et signale ceux qui dépassent 2 000 ms.
Relevé sur le poste de développement avec 101 comptes en base : écran le plus
lent **157 ms** (liste des comptes), tous les autres sous 100 ms.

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

Un script est fourni ; il lit les paramètres de connexion dans `.env`, écrit un
fichier horodaté dans `sauvegardes/` et supprime les sauvegardes de plus de
30 jours.

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File scripts\sauvegarder.ps1
powershell -ExecutionPolicy Bypass -File scripts\sauvegarder.ps1 -Retention 90
```

```bash
# Linux / macOS
./scripts/sauvegarder.sh
./scripts/sauvegarder.sh 90
```

Le mot de passe n'apparaît ni dans le script, ni sur la ligne de commande :
il est passé à `pg_dump` par la variable `PGPASSWORD`.

**Planification (ENF8).** À exécuter une seule fois, pour une sauvegarde
chaque nuit à 1 h :

```powershell
# Windows — invite de commande administrateur
schtasks /Create /SC DAILY /ST 01:00 /TN "QIP - sauvegarde base" ^
  /TR "powershell -ExecutionPolicy Bypass -File C:\chemin\vers\asecna_backend\scripts\sauvegarder.ps1"
```

```bash
# Linux — crontab -e
0 1 * * * /chemin/vers/asecna_backend/scripts/sauvegarder.sh
```

Si `pg_dump` n'est pas dans le `PATH`, le script le cherche dans les
installations PostgreSQL habituelles ; au besoin, indiquez-le :
`-PgDump "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe"`.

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
| `python manage.py donnees_demo --reinitialiser` | recrée le jeu de démonstration |
| `python manage.py soumettre_copies_expirees` | RG23 — soumet les copies dont le créneau est écoulé |
| `python manage.py mesurer_temps_reponse` | ENF5 — mesure le temps de réponse des écrans |
| `python manage.py transferer_donnees <fichier.json>` | **historique** : réinjectait l'export d'avant le lot 1 (voir l'avertissement en tête du fichier) |

`soumettre_copies_expirees` est à planifier comme la sauvegarde — toutes les
dix minutes, par exemple — pour que les copies abandonnées en cours de
composition soient soumises et corrigées sans intervention.

Le jeu de démonstration crée aussi, depuis le lot 2, des situations de
parcours : une période d'essai dont l'évaluation est due dans 7 jours (RG3),
une période renouvelée puis concluante (RG2), un mentorat en cours (RG8,
RG19), une qualification dont le maintien est dû dans deux mois (RG20) et un
stage qualifiant en attente de résultat (UC11).

Depuis le lot 3, il crée aussi la **banque de questions** et une **évaluation
ouverte**, prête pour la composition.

Son créneau part de **l'heure du semis** et court quatorze jours. Les
évaluations semées portaient auparavant des dates fixes, et RG23 ferme la
composition à `dateHeureFin` : quelques semaines plus tard aucune n'était plus
ouverte, et l'écran de composition n'était plus atteignable — relevé le 30
décembre 2026, six évaluations, zéro ouverte, la dernière close depuis le 21.
Relancer `donnees_demo` rouvre un créneau ; la commande ne crée rien s'il en
existe déjà un ouvert qu'un agent peut encore composer.

La banque compte **plus de mille questions actives**, réparties sur les trois
parties de RG4 — environ 250 « généralités ASECNA », 570 « connaissances
techniques » et 200 « unité d'affectation ». Elle n'est pas écrite en dur dans
la commande : elle est engendrée par le paquet
`apps/evaluations/banque_demo/`, un module par partie. Chaque module tient des
*référentiels* — bandes de fréquence de l'Annexe 10 de l'OACI, ports de
l'IANA, couches du modèle OSI, unités du service MIRE, règles de gestion du
dossier — et des *moules* qui en tirent les énoncés dans les deux sens
(« quelle bande pour le VOR ? » et « quel équipement sur cette bande ? »).
**Les distracteurs sont tirés du même référentiel que la bonne réponse**, ce
qui les rend plausibles ; et la construction est **déterministe**, pour que
deux semis donnent la même banque et que les captures du mémoire restent
reproductibles.

L'évaluation d'essai compte **cent questions** (34 / 33 / 33 sur les trois
parties). Ce nombre n'est pas une règle de gestion : le dossier n'en fixe
aucun, RG4 n'impose que la couverture des trois parties. C'est le format
retenu par l'unité, porté par `Command.QUESTIONS_PAR_EVALUATION` côté semis et
par la valeur par défaut de l'écran de génération.

Le semis est **additif** : il complète la banque sans toucher aux questions
déjà présentes, et écarte tout énoncé qui y figure déjà — c'est le garde-fou
décrit dans AUDIT.md, §10.1 écart E4. Il ne complète une évaluation existante
que si elle ne porte encore aucune copie ; sinon il en ouvre une nouvelle,
pour ne pas rendre incomplètes des copies déjà corrigées.

Depuis le lot 7, il crée enfin deux **carnets ARCEP** complémentaires : un
carnet **validé** par le chef d'unité, donc téléchargeable, et un carnet dont
le visa a été **relancé** par une activité consignée après la validation —
c'est la situation qu'illustre RG10.

Ce second cas **se consomme** : viser le carnet épuise la seule matière de
UC24, et la tuile « Carnets à viser » retombe à zéro. Relancer la commande le
rearme — elle consigne une activité de plus, et RG10 fait repasser le carnet
« à viser ». Le carnet déjà validé, lui, n'est pas touché.

Depuis le 31 décembre 2026, il pourvoit enfin une **seconde unité**,
`MIRE-RSI-MTO` : dix comptes fictifs de préfixe `RSI-DEMO-`, un par rôle plus
cinq agents, et la même matière que côté QIP — un essai dans la fenêtre
d'alerte de RG3, un mentorat en cours et un mentorat à noter, une
qualification dont le maintien approche, un stage EAMAC sans résultat, deux
copies, deux carnets et deux pièces. Sans elle, le cantonnement des cinq
écrans ne se verrait pas : il faut deux unités pourvues pour montrer que
chacune ignore l'autre. L'unité RSI/MTO existait déjà, reprise de l'ancienne
base, mais ses six comptes sont désactivés et leurs mots de passe inconnus ;
ils ne sont pas touchés.

---

## 9. Mise en exploitation (ENF7)

L'application tourne sur un **serveur local**, non publiée sur Internet. Nginx
sert les fichiers React compilés et relaie `/api/` vers Gunicorn : React et
l'API partagent ainsi la même origine, condition du fonctionnement de la
session et du jeton CSRF.

```
Navigateur ──HTTP──► Nginx ──┬──► fichiers React compilés (frontend/dist)
                             └──► /api/ ──► Gunicorn ──TCP/IP──► PostgreSQL
```

### 9.1 Compiler l'interface

```bash
cd frontend
npm ci
npm run build          # produit frontend/dist/
```

### 9.2 Démarrer le serveur applicatif

```bash
cd asecna_backend
export DJANGO_SETTINGS_MODULE=config.settings.production   # Windows : set / $env:
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3
```

Sous Windows, Gunicorn n'est pas disponible : utiliser **Waitress**.

```powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.production"
waitress-serve --listen=127.0.0.1:8000 config.wsgi:application
```

### 9.3 Variables d'exploitation (`.env`)

| Variable | Rôle |
|---|---|
| `SECRET_KEY` | clé Django — **valeur aléatoire propre au serveur** |
| `DEBUG` | ignoré en exploitation : `production.py` force `False` |
| `ALLOWED_HOSTS` | noms et adresses du serveur sur le réseau local |
| `CSRF_TRUSTED_ORIGINS` | origines autorisées pour les écritures |
| `COOKIES_SECURISES` | `True` dès que le serveur est servi en HTTPS |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | accès PostgreSQL |

`DEBUG=False`, `ALLOWED_HOSTS` restreint, `X_FRAME_OPTIONS=DENY` et la
journalisation en fichier tournant sont déjà posés par
`config/settings/production.py`. Ces réglages sont vérifiés par
`tests/test_exigences_non_fonctionnelles.py`.

**Passer en HTTPS** se résume à `COOKIES_SECURISES=True` : les cookies
deviennent `Secure` et Django redirige le HTTP vers le HTTPS. L'en-tête
`X-Forwarded-Proto` posé par Nginx (section 9.4) lui évite de boucler.
HSTS reste volontairement désactivé : sur un réseau local au certificat
auto-signé, il changerait un avertissement contournable en porte close le
jour de l'expiration. Le commentaire de `production.py` détaille ce choix.

**Tentatives de connexion.** Au-delà de cinq échecs sur un même compte depuis
une même machine, ou de vingt échecs depuis cette machine tous comptes
confondus, la connexion répond `429` pendant un quart d'heure — le mot de
passe n'est même plus vérifié. Une connexion réussie remet le compteur à
zéro, et les tentatives bloquées apparaissent dans le journal (UC5). Les
plafonds sont dans `apps/comptes/securite.py`, qui explique pourquoi le
verrou porte sur le couple (identifiant, adresse) et non sur l'identifiant
seul.

### 9.4 Exemple de configuration Nginx

```nginx
server {
    listen 80;
    server_name qip.local 192.168.1.50;

    client_max_body_size 6M;        # RG24 — 5 Mo par fichier, plus la marge

    root /srv/qip/frontend/dist;
    index index.html;

    # L'application React : toute route inconnue retombe sur index.html
    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /admin/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }

    location /static/ { alias /srv/qip/asecna_backend/staticfiles/; }

    # Seules les photos de profil sont servies en direct : elles s'affichent
    # sur presque tous les écrans et ne révèlent qu'un portrait. Tout le
    # reste de `media/` passe par l'API, qui contrôle d'abord le droit.
    location /media/utilisateurs/photos/ {
        alias /srv/qip/asecna_backend/media/utilisateurs/photos/;
    }
}
```

Les **fichiers déposés** (`media/`) ne sont pas servis directement par Nginx,
à l'exception des photos de profil : les pièces du dossier, les documents et
les cours passent par une action `telecharger` qui contrôle d'abord le rôle et
le statut (RG15, RG17). C'est pourquoi aucune `location /media/` générale ne
figure ci-dessus.

> **Attention.** Supprimer ce cloisonnement — en ajoutant une
> `location /media/` qui couvre tout — rendrait les certificats médicaux et
> les CV téléchargeables sans session, par une adresse qui se devine : les
> noms de fichiers suivent l'identifiant de l'agent.

### 9.5 À planifier sur le serveur

| Tâche | Fréquence | Commande |
|---|---|---|
| Sauvegarde de la base (ENF8) | quotidienne | `scripts/sauvegarder.ps1 -CopieVers <partage>` ou `.sh <jours> <partage>` |
| Soumission des copies expirées (RG23) | toutes les 10 min | `manage.py soumettre_copies_expirees` |

Le second argument des scripts de sauvegarde recopie le fichier hors de la
machine (partage réseau, disque externe). Il est facultatif, mais une
sauvegarde laissée sur le serveur qui porte la base ne protège que de la
fausse manœuvre, pas de la panne de disque.

---

## 10. La banque de questions (UC13, UC14)

### Ce qui est stocké

```
Question
├── enonce        texte de la question
├── type          generalites | technique | unite   (les trois parties de RG4)
├── difficulte    1 à 5                             (RG11)
├── points        barème de la question
├── active        une question retirée passe à False, elle n'est jamais supprimée
├── version       numéro de version                 (RG11)
├── concepteur    l'évaluateur qui l'a saisie       (PROTECT)
└── propositions  2 à 6 réponses, dont au moins une correcte
      └── Proposition { texte, estCorrecte }
```

La bonne réponse est portée par `Proposition.estCorrecte`. Le sérialiseur du
sujet (`PropositionSujetSerializer`) **omet volontairement ce champ** : l'agent
qui compose reçoit les propositions, jamais la correction.

### Alimentation

L'évaluateur saisit les questions depuis l'écran **Banque de questions**
(`/evaluations/questions`) : énoncé, partie, difficulté, barème, puis les
propositions avec les cases « réponse correcte ». Le serveur refuse une
question sans proposition correcte, ou dont l'énoncé existe déjà à l'identique
parmi les questions actives.

### Versions plutôt que modifications (RG11)

Une question **déjà utilisée** dans une évaluation n'est pas modifiée sur
place : `creerNouvelleVersion()` crée une nouvelle question, incrémente
`version` et désactive l'ancienne. Les copies passées continuent de pointer
vers la version qui a réellement été posée — une note ancienne reste donc
explicable. La réponse de l'API porte `nouvelleVersionCreee` pour que
l'interface l'annonce.

### Tirage d'une évaluation (RG4, RG21)

`Question.selectionner()` tire **sans remise** parmi les questions actives :

- pour une **évaluation de période d'essai**, le tirage est fait partie par
  partie, en nombre égal : RG4 impose les trois parties — généralités,
  technique, unité ;
- le filtre de difficulté est facultatif ;
- si une partie n'a pas assez de questions, le serveur lève
  `BanqueInsuffisante`, répond **400** et **ne crée aucune évaluation** : il
  n'existe jamais d'évaluation incomplète. Le message indique la partie en
  cause et le nombre de questions manquantes.

L'écran **Générer une évaluation** affiche l'état de la banque
(`/evaluations/questions/statistiques/`) avant le tirage, pour que l'évaluateur
sache si le tirage demandé est possible.

### Jeu de démonstration

`python manage.py donnees_demo` propose douze questions réparties sur les trois
parties — huit sont retenues, quatre écartées parce que leur énoncé figurait
déjà en banque — et une évaluation d'essai ouverte de six questions (deux par
partie).

---

## 11. Choix de présentation (interface)

| Outil | Rôle |
|---|---|
| React 19 + TypeScript | structure des écrans |
| Vite 7 | serveur de développement et compilation |
| Tailwind CSS 4 | mise en forme |
| lucide-react | jeu d'icônes |
| recharts | graphiques |

### Le gabarit

Le langage visuel est **adapté de TailAdmin React 2.5.1** (MIT) : surfaces
`rounded-2xl` bordées et sans ombre, barre latérale claire, en-tête à
recherche, carte de métrique, mode clair/sombre à bascule. La notice de
licence est dans [`frontend/NOTICE.md`](frontend/NOTICE.md).

Aucun fichier source de TailAdmin n'est présent dans le dépôt : seul le
dessin est réimplémenté dans `frontend/src/index.css`, et **aucune de ses
dépendances d'exécution n'a été ajoutée**.

### Les couleurs viennent du logo

Elles ne sont pas choisies : elles sont **relevées sur `asecna_logo.png`**.

| Teinte | Relevée sur | Rôle dans l'application |
|---|---|---|
| `#203070` marine | l'anneau du sceau | marque : navigation, actions, liens |
| `#40A0E0` ciel | le ciel du médaillon | information : mentorat, documents |
| `#F0D020` or | les étoiles et la pyramide | alertes : en attente, échéance proche |
| `#908040` kaki | les bandes de terre | formations, stages, cours |

Chaque nuance 600 — celle que portent les boutons à texte blanc — atteint le
rapport de contraste 4,5:1 exigé par WCAG AA. L'or du logo ne contraste qu'à
1,7:1 sur blanc : il ne sert donc jamais de fond à du texte blanc.

### La police est embarquée

**Outfit** est servie depuis `frontend/public/polices/` (47 Ko), et non depuis
Google Fonts : l'application tourne sur un serveur local non publié sur
Internet (ENF7), où un appel sortant échouerait et retarderait l'affichage.

### Composition des écrans

Chaque écran est une page React écrite pour le cas d'utilisation qu'elle sert,
avec une mise en page commune (`components/Layout.tsx`) : barre latérale
groupée par rubrique et filtrée par rôle, en-tête à recherche d'agent,
bascule clair/sombre, menu de compte. Les pages partagent les composants de
`components/ui/` (`PageHeader`, `Button`, `Modal`, `Toast`, `Dropdown`,
`DocumentOfficiel`) et les classes de `index.css` (`.card`, `.btn`, `.badge`,
`.table-admin`, `.form-control`, `.alerte`).

---

## 12. Documents du projet

| Fichier | Contenu |
|---|---|
| [AUDIT.md](AUDIT.md) | état des lieux, conformité RG1–RG24 et UC1–UC26, plan des lots |
| [GUIDE_DE_TESTS.md](GUIDE_DE_TESTS.md) | guide de tests manuels |
| `frontend/src/pages/_a_reprendre_lots_2_a_7/` | pages de l'ancienne application, conservées pour mémoire (exclues de la compilation) |
