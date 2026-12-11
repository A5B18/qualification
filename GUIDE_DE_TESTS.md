# Guide de tests manuels — suivi des agents, unité QIP

Ce guide permet de vérifier **tous les écrans** de l'application à la main,
cas d'utilisation par cas d'utilisation. Chaque scénario indique le compte à
utiliser, ce qu'il faut faire, et le résultat attendu.

Le jeu de démonstration est conçu pour que **chaque scénario trouve déjà de
quoi être testé** : aucune saisie préalable n'est nécessaire.

> Ce guide reflète l'état après les sept lots de restructuration. Les comptes
> se connectent désormais avec un **identifiant `prenom.nom`**, et non avec le
> matricule ; l'interface est le dossier `frontend/`.

---

## Sommaire

1. [Préparation](#1-préparation)
2. [Comptes de démonstration](#2-comptes-de-démonstration)
3. [Tests automatisés](#3-tests-automatisés)
4. [Parcours manuel, écran par écran](#4-parcours-manuel-écran-par-écran)
5. [Les règles de gestion à vérifier de visu](#5-les-règles-de-gestion-à-vérifier-de-visu)
6. [Cloisonnement et contrôle d'accès](#6-cloisonnement-et-contrôle-daccès)
7. [L'API par Swagger](#7-lapi-par-swagger)
8. [Fiche de suivi](#8-fiche-de-suivi)

---

## 1. Préparation

### 1.1 Lancer le serveur

```powershell
cd asecna_backend
.\venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py donnees_demo --reinitialiser
python manage.py runserver
```

`donnees_demo` affiche en fin d'exécution la liste des comptes créés et le
mot de passe commun. `--reinitialiser` recrée le jeu ; sans ce drapeau, la
commande complète l'existant sans créer de doublon.

### 1.2 Lancer l'interface

Dans un **second** terminal :

```powershell
cd frontend
npm install
npm run dev
```

| Interface | Adresse |
|---|---|
| Application React | http://localhost:5173 |
| API Swagger | http://127.0.0.1:8000/api/docs/ |
| API ReDoc | http://127.0.0.1:8000/api/redoc/ |
| Admin Django | http://127.0.0.1:8000/admin/ |

> **Pas de variable d'adresse d'API à renseigner.** React et l'API partagent
> la même origine : en développement, Vite relaie `/api/` vers Django ; en
> exploitation, c'est Nginx. C'est la condition pour que le cookie de session
> et le jeton CSRF circulent — le projet n'utilise **aucun jeton JWT**.

### 1.3 Base de données

L'application tourne sur **PostgreSQL** (base `asecna_qip`), en développement
comme en exploitation. Les paramètres de connexion sont dans
`asecna_backend/.env`, jamais dans le code.

---

## 2. Comptes de démonstration

Mot de passe commun : **`password`**.

| Identifiant | Nom | Rôle(s) | Sert à tester |
|---|---|---|---|
| `alassane.zongo` | Alassane ZONGO | administrateur | UC2 à UC5 |
| `fatoumata.kabore` | Fatoumata KABORÉ | agent | UC15, UC18, UC20, UC23, UC25, UC26 |
| `issa.sawadogo` | Issa SAWADOGO | mentor | UC9, UC21 |
| `mariam.ouedraogo` | Mariam OUÉDRAOGO | évaluateur | UC6, UC7, UC11, UC13, UC14, UC16 |
| `boukary.traore` | Boukary TRAORÉ | instructeur | UC10, UC19 |
| `salimata.compaore` | Salimata COMPAORÉ | chef d'unité | UC8, UC12, UC22, UC24 |
| `rasmane.nikiema` | Rasmané NIKIEMA | responsable | UC17, UC22 |
| `aminata.sankara` | Aminata SANKARA | **agent + mentor** | RG22 — cumul de rôles |
| `hamadou.diallo` | Hamadou DIALLO | agent | UC18 — copie validée ; mentorat terminé, source du rapport |

### Situations déjà en place dans le jeu de démonstration

| Situation | Agent concerné | Règle illustrée |
|---|---|---|
| Période d'essai dont l'évaluation est due dans 7 jours | Fatoumata KABORÉ | RG3 |
| Période renouvelée une fois, puis concluante | Aminata SANKARA | RG2, RG5 |
| Mentorat en cours | Aminata SANKARA | RG8, RG19 |
| Qualification dont le maintien est dû dans 2 mois | Aminata SANKARA | RG20 |
| Stage qualifiant en attente de résultat | Fatoumata KABORÉ | UC11 |
| Mentorat **terminé et noté 84/100** | Hamadou DIALLO | RG5 — source du rapport de fin de mentorat |
| Banque de plus de 1 000 questions sur les 3 parties | — | RG4, RG11 |
| Une **seule** évaluation d'essai ouverte, 100 questions (34 / 33 / 33) | — | RG4, RG23 |
| **Carnet ARCEP validé**, téléchargeable | Aminata SANKARA | RG10, UC24 |
| **Carnet dont le visa a été relancé** par un ajout | Fatoumata KABORÉ | RG10 |
| **Copie validée 85/100**, avec un avis de correction | Hamadou DIALLO | RG16, UC17, UC18 — copie corrigée téléchargeable |
| **Copie corrigée** en attente de validation | Aminata SANKARA | RG16, UC16 — aucune note communiquée à l'agent |
| **Rapport de période d'essai validé**, téléchargeable | Aminata SANKARA | RG17, UC25 |
| **Rapport de fin de mentorat validé**, téléchargeable | Hamadou DIALLO | RG17, UC25 |
| **Bordereau d'envoi en attente** de décision | Aminata SANKARA | UC22 — téléchargement refusé (RG17) |
| **Bordereau d'envoi rejeté** avec motif | Fatoumata KABORÉ | Figure D7 — téléchargement refusé (RG17) |
| Quatre supports de cours **avec fichier**, dont un brouillon | — | UC20 — téléchargement, et refus du brouillon |
| Quatre pièces du dossier, toutes avec un PDF ouvrable | Fatoumata KABORÉ, Hamadou DIALLO | UC26, RG24 |

> Les PDF du jeu sont **réellement engendrés** par `core/pdf.py` : le fichier
> téléchargé s'ouvre vraiment, il ne s'agit pas de coquilles vides. C'est ce
> qui permet de vérifier RG17 et UC20 de bout en bout.

> Les données sont fictives. Les captures du chapitre 3 ne doivent jamais
> montrer de vrais dossiers d'agents.

---

## 3. Tests automatisés

À lancer avant la séance de tests manuels : si la suite passe, les règles de
gestion sont vérifiées au niveau de l'API, et les tests manuels ne portent
plus que sur les écrans.

```powershell
cd asecna_backend
python manage.py test --noinput                  # toute la suite
python manage.py test apps.carnet --noinput      # un seul module
python manage.py test tests.test_exigences_non_fonctionnelles --noinput
```

### Vérifications complémentaires

```powershell
# Cohérence du projet
python manage.py check

# Aucune migration oubliée : doit afficher "No changes detected"
python manage.py makemigrations --check --dry-run

# Schéma OpenAPI : attendu "Errors: 0"
python manage.py spectacular --file schema.yml

# Temps de réponse avec 100 agents en base (ENF5)
python manage.py mesurer_temps_reponse

# L'interface compile sans erreur de typage
cd ..\frontend
npm run build
```

---

## 4. Parcours manuel, écran par écran

### 4.1 Connexion — UC1

Compte : n'importe lequel.

| # | Action | Résultat attendu |
|---|---|---|
| 1 | Ouvrir http://localhost:5173 | Redirection vers l'écran de connexion |
| 2 | Saisir un identifiant inconnu | Message d'erreur, aucune indication sur l'existence du compte |
| 3 | Saisir `fatoumata.kabore` / mot de passe erroné | Message d'erreur ; la tentative est journalisée (RG12) |
| 4 | Saisir `fatoumata.kabore` / `password` | Tableau de bord, nom et rôles affichés en haut à droite |
| 5 | Recharger la page (F5) | Toujours connecté : la session est portée par un cookie |
| 6 | Se déconnecter | Retour à l'écran de connexion ; la touche « retour » ne redonne pas accès |

### 4.2 Administrateur — `alassane.zongo`

| # | Écran | Action | Résultat attendu |
|---|---|---|---|
| 1 | Comptes et dossiers | Consulter la liste | Les 8 comptes de démonstration, avec rôles et unité |
| 2 | Comptes et dossiers | Créer un compte (UC2) | L'identifiant `prenom.nom` est **proposé automatiquement** ; un mot de passe provisoire est affiché |
| 3 | Comptes et dossiers | Créer un second compte avec les mêmes nom et prénom | L'identifiant est numéroté (`paul.ouedraogo2`) |
| 4 | Fiche utilisateur | Cocher deux rôles (UC3) | Les deux rôles apparaissent ; RG22 — le cumul est permis |
| 5 | Fiche utilisateur | Désactiver un compte | Le compte ne peut plus se connecter (ENF1) |
| 6 | Fiche utilisateur | Réinitialiser le mot de passe | Un mot de passe provisoire est affiché une seule fois |
| 7 | Unités (UC4) | Créer une unité, puis tenter de supprimer une unité peuplée | Suppression refusée avec un message clair |
| 8 | Journal des connexions (UC5) | Filtrer sur « échec » | Les tentatives échouées du 4.1 apparaissent, avec l'identifiant saisi et l'adresse IP |

### 4.3 Chef d'unité — `salimata.compaore`

| # | Écran | Action | Résultat attendu |
|---|---|---|---|
| 1 | Tableau de bord | Consulter | Blocs du chef d'unité : essais à évaluer, échéances, carnets à viser |
| 2 | Périodes d'essai (UC6) | Ouvrir une période d'essai | La **date de fin est calculée**, non saisissable (RG1) |
| 3 | Périodes d'essai (UC7) | Renouveler une période non concluante | Renouvellement accepté ; un second est **refusé** (RG2) |
| 4 | Affecter un mentor (UC8) | Choisir un agent dont l'essai est concluant | La liste des mentors disponibles exclut ceux déjà occupés (RG19) |
| 5 | Affecter un mentor | Choisir un agent dont l'essai n'est pas concluant | Refusé : RG8 |
| 6 | Échéances de maintien (UC12) | Consulter | La qualification d'Aminata SANKARA est signalée (échéance dans 2 mois, RG20) |
| 7 | Documents à valider (UC22) | — | Voir 4.7 |
| 8 | Carnets à viser (UC24) | — | Voir 4.8 |
| 9 | Comptes et dossiers | Consulter | **Seuls les agents de son unité** ; aucun bouton de création (lecture seule) |

### 4.4 Évaluateur — `mariam.ouedraogo`

| # | Écran | Action | Résultat attendu |
|---|---|---|---|
| 1 | Banque de questions (UC13) | Consulter | Plus de 1 000 questions actives, réparties sur généralités / technique / unité ; la liste est **paginée** — « 1 – 20 sur 1 018 questions », 51 pages |
| 2 | Banque de questions | Créer une question sans réponse correcte | Refusé |
| 3 | Banque de questions | Créer une question avec une difficulté de 6 | Refusé : RG11 impose 1 à 5 |
| 4 | Banque de questions | Modifier une question **déjà utilisée** | Une **nouvelle version** est créée et l'ancienne désactivée ; le message l'annonce (RG11) |
| 5 | Banque de questions | Saisir deux fois le même énoncé | Refusé : un énoncé actif ne se duplique pas |
| 6 | Générer une évaluation (UC14) | Laisser la valeur par défaut, 100 questions d'essai | Tirage **34 + 33 + 33** sur les trois parties (RG4) |
| 7 | Générer une évaluation | Demander 3 000 questions | Refusé : la banque est insuffisante, **aucune évaluation n'est créée** (RG21) ; le message nomme la partie en cause |
| 8 | Résultats EAMAC (UC11) | Saisir un résultat de stage | La qualification et son échéance de maintien sont créées (RG20) |
| 9 | Corrections (UC16) | — | Voir 4.6 |

### 4.5 Agent — composition et notes

Comptes : `fatoumata.kabore` pour le parcours et les notes, **`aminata.sankara`
pour la composition** : c'est le seul agent du jeu qui n'a pas encore rendu
l'évaluation ouverte, et RG18 interdit de recomposer.

| # | Écran | Action | Résultat attendu |
|---|---|---|---|
| 1 | Mon parcours | Consulter | L'étape du parcours est **déduite des données** (RG14), pas saisie |
| 2 | Mes pièces (UC26) | Déposer un PDF de moins de 5 Mo | Accepté ; la taille s'affiche en Ko tant qu'elle reste sous le mégaoctet |
| 3 | Mes pièces | Déposer un fichier de plus de 5 Mo | Refusé : RG24 |
| 4 | Mes évaluations (UC15) | En `fatoumata.kabore`, regarder l'évaluation ouverte | Mention **« Déjà composée (RG18) »** à la place du bouton : l'écran n'envoie plus l'agent vers un refus |
| 5 | Mes évaluations | **Se connecter en `aminata.sankara`**, ouvrir l'évaluation d'essai de 100 questions | Le sujet s'affiche en **trois parties annoncées** (« GÉNÉRALITÉS ASECNA — 34 QUESTIONS »…) ; **aucune bonne réponse n'est visible** dans la page |
| 6 | Composition | Répondre, attendre quelques secondes | Les réponses sont **sauvegardées automatiquement** (RG23) |
| 7 | Composition | Recharger la page en pleine composition | Les réponses saisies sont retrouvées |
| 8 | Composition | Soumettre | La correction automatique est faite ; **la note n'est pas affichée** (RG16) |
| 8 bis | Mes évaluations | Rouvrir la même évaluation | Refusé : une seule composition (RG18) |
| 9 | Mes notes (UC18) | Consulter | La note n'apparaît **qu'après validation** par l'évaluateur (RG16) ; le bouton « Télécharger la copie » est **inactif** tant que la copie n'est pas validée |
| 10 | Mes notes | Se connecter en `hamadou.diallo`, puis télécharger la copie validée | PDF : note définitive, détail des réponses données et attendues, avis de correction, **espace de signature** (EF27) |

### 4.6 Correction — `mariam.ouedraogo` puis `rasmane.nikiema`

| # | Écran | Action | Résultat attendu |
|---|---|---|---|
| 1 | Corrections (UC16) | Ouvrir la copie soumise au 4.5 | Réponses de l'agent, réponses attendues, **note provisoire** |
| 2 | Corrections | Valider sans changer la note | La note provisoire devient la note finale |
| 3 | Corrections | Valider en corrigeant la note | La note saisie l'emporte ; l'auteur et la date sont conservés |
| 4 | — | Se connecter en `rasmane.nikiema` | — |
| 5 | Corrections (UC17) | Déposer un avis sur la copie | L'avis est enregistré avec son auteur et sa date |
| 6 | — | Se reconnecter en `fatoumata.kabore` | — |
| 7 | Mes notes | Consulter | La note validée est maintenant visible, et la copie corrigée est téléchargeable |
| 8 | Corrections | Ouvrir une copie **validée** | Bouton « Télécharger la copie corrigée » ; sur une copie non validée, l'API répond **403** (RG16) |

### 4.7 Documents — UC21, UC22, UC25

| # | Compte | Écran | Action | Résultat attendu |
|---|---|---|---|---|
| 1 | `mariam.ouedraogo` | Produire un document (UC21) | Choisir « Rapport de période d'essai » et la période de Fatoumata | PDF produit, statut **En attente** |
| 2 | `mariam.ouedraogo` | Produire un document | Choisir « Rapport de mentorat » puis une **période d'essai** comme source | Refusé : chaque type a sa source |
| 3 | `mariam.ouedraogo` | Documents | Tenter de télécharger le document en attente | Aucun bouton ; par l'API, réponse **403** (RG17) |
| 4 | `salimata.compaore` | Documents à valider (UC22) | Ouvrir le document | L'**aperçu du contenu** s'affiche, identique à ce que porte le PDF |
| 5 | `salimata.compaore` | Documents à valider | Rejeter **sans motif** | Refusé : le motif est obligatoire |
| 6 | `salimata.compaore` | Documents à valider | Rejeter avec motif | Statut **Rejeté**, motif conservé ; le document n'est pas corrigeable |
| 7 | `mariam.ouedraogo` | Produire un document | Produire un nouveau document après correction | Nouveau document en attente — un rejet ne se corrige pas, il se refait |
| 8 | `salimata.compaore` | Documents à valider | Valider le nouveau document | Statut **Validé** |
| 9 | `fatoumata.kabore` | Mes documents (UC25) | Télécharger | Le PDF se télécharge ; il comporte un **espace de signature** (EF27) |
| 10 | `hamadou.diallo` | Mes notes → télécharger la copie corrigée | Ouvrir le PDF | Les 100 questions sont **numérotées**, chacune précédée d'un **✓ vert** ou d'un **✗ rouge**, avec la réponse donnée et la réponse attendue ; le titre annonce « 85 justes sur 100 » |

### 4.8 Carnet ARCEP — UC23, UC24

| # | Compte | Écran | Action | Résultat attendu |
|---|---|---|---|---|
| 1 | `aminata.sankara` | Mon carnet ARCEP | Consulter | Carnet **validé**, 3 activités, bouton de téléchargement présent |
| 2 | `aminata.sankara` | Mon carnet ARCEP | Télécharger | PDF : agent, état, visa, tableau des activités, espace de signature |
| 3 | `aminata.sankara` | Mon carnet ARCEP (UC23) | Consigner une activité | **Avertissement affiché** : le visa vient d'être annulé (RG10) ; l'état passe à « Non validé » et le bouton de téléchargement disparaît |
| 4 | `aminata.sankara` | Mon carnet ARCEP | Saisir une activité **datée de demain** | Refusé : une activité ne se consigne pas à l'avance |
| 5 | `fatoumata.kabore` | Mon carnet ARCEP | Consulter | Carnet **non validé** : une activité a été consignée après le visa |
| 6 | `salimata.compaore` | Carnets à viser (UC24) | Consulter la liste | Les carnets des agents **de son unité** ; ceux en attente de visa sont signalés |
| 7 | `salimata.compaore` | Carnets à viser | Ouvrir un carnet, puis le viser | Statut **Validé**, son nom et la date sont enregistrés |
| 8 | `salimata.compaore` | Carnets à viser | Viser un carnet **vide** | Refusé : un carnet sans activité ne se valide pas |
| 9 | `salimata.compaore` | Carnets à viser | Consulter les « visas antérieurs » d'un carnet repris | Les anciennes signatures périodiques sont conservées et consultables |

### 4.9 Cours — UC19, UC20

| # | Compte | Écran | Action | Résultat attendu |
|---|---|---|---|---|
| 1 | `boukary.traore` | Déposer un cours (UC19) | Déposer un PDF avec un thème | Cours publié, visible par les agents |
| 2 | `boukary.traore` | Déposer un cours | Déposer un fichier de plus de 5 Mo | Refusé : RG24 |
| 3 | `boukary.traore` | Déposer un cours | Déposer **sans publier** | Brouillon : l'agent ne le voit pas |
| 4 | `fatoumata.kabore` | Cours et supports (UC20) | Consulter | Les cours **regroupés par thème** ; le brouillon est absent |
| 5 | `fatoumata.kabore` | Cours et supports | Filtrer par thème, puis rechercher | Le filtre et la recherche fonctionnent ensemble |
| 6 | `fatoumata.kabore` | Cours et supports (UC20) | **Télécharger** un support | Le fichier se télécharge ; il passe par l'API, pas par `/media/` |
| 7 | `fatoumata.kabore` | Cours et supports | Regarder un support sans fichier | Pastille « Aucun fichier joint » au lieu du bouton |
| 8 | `fatoumata.kabore` | — | Appeler `/api/v1/cours/{id}/telecharger/` sur le brouillon de Boukary | **404** : un brouillon n'est atteignable que par son instructeur |

### 4.10 Mentor — `issa.sawadogo`

| # | Écran | Action | Résultat attendu |
|---|---|---|---|
| 1 | Mes mentorés (UC9) | Consulter | Le mentorat d'Aminata SANKARA |
| 2 | Mes mentorés | Saisir une note de 65 et une appréciation | Mentorat **non réussi** : le seuil est 70/100 (RG5) |
| 3 | Mes mentorés | Saisir une note de 82 | Mentorat **réussi** |
| 4 | Produire un document | Produire un rapport de mentorat | Document en attente de validation |

---

## 5. Les règles de gestion à vérifier de visu

| Règle | Comment la constater à l'écran |
|---|---|
| RG1 | La date de fin d'une période d'essai est affichée, jamais saisissable : 3 mois après le début |
| RG2 | Le bouton « Renouveler » disparaît après le premier renouvellement |
| RG3 | Le tableau de bord signale les essais dont l'évaluation est due dans 14 jours |
| RG4 | Une évaluation d'essai présente trois parties en nombre égal |
| RG5 | 69/100 → échec, 70/100 → réussite, partout (essai, mentorat, EAMAC) |
| RG6 | Les trois documents ont un en-tête et une structure communs |
| RG7 | Une période d'essai non concluante après renouvellement permet la rupture |
| RG8 | Aucun mentor n'est affectable à un agent dont l'essai n'est pas concluant |
| RG9 | La note provisoire apparaît dès la soumission, sans intervention humaine |
| **RG10** | **Consigner une activité dans un carnet validé le fait repasser « non validé »** |
| RG11 | Modifier une question utilisée crée une version ; la difficulté reste dans 1–5 |
| RG12 | Toute connexion, réussie ou non, apparaît dans le journal |
| RG13 | Un compte n'a qu'une seule unité |
| RG14 | « Mon parcours » n'a aucun champ d'étape modifiable |
| RG15 | Un agent ne voit que ses propres données |
| RG16 | La note reste masquée jusqu'à la validation |
| RG17 | Le téléchargement d'un document non validé est refusé |
| RG18 | Une évaluation déjà composée ne se rouvre pas |
| RG19 | Un mentor déjà occupé n'apparaît pas dans la liste |
| RG20 | L'échéance de maintien est à 2 ans, l'alerte à 3 mois |
| RG21 | Un tirage impossible ne crée aucune évaluation |
| RG22 | Aminata SANKARA voit à la fois le menu « agent » et le menu « mentor » |
| RG23 | Les réponses sont sauvegardées pendant la composition ; hors créneau, l'accès est refusé |
| RG24 | Un fichier de plus de 5 Mo est refusé, partout |

---

## 6. Cloisonnement et contrôle d'accès

### 6.1 Par l'interface

| # | Action | Résultat attendu |
|---|---|---|
| 1 | Se connecter en agent, regarder le menu | Aucune entrée d'administration, de validation ni de correction |
| 2 | Saisir `/comptes/utilisateurs` dans la barre d'adresse | « Accès refusé » |
| 3 | Saisir `/carnet/a-viser` en tant qu'agent | « Accès refusé » |

### 6.2 Par l'API (le vrai contrôle)

Le filtrage du menu n'est qu'un confort : le serveur refait tous les contrôles
(ENF2). À vérifier avec Swagger, connecté en **agent** :

| Appel | Réponse attendue |
|---|---|
| `GET /api/v1/comptes/utilisateurs/` | **200**, mais une seule fiche : la sienne (RG15) |
| `GET /api/v1/comptes/journal-connexions/` | **403** |
| `POST /api/v1/carnet/carnets/{id}/valider/` | **403** — seul le chef d'unité vise |
| `POST /api/v1/carnet/carnets/elements/` avec `agent` = un collègue | **403** (RG15) |
| `GET /api/v1/documents/{id}/telecharger/` sur un document en attente | **403** (RG17) |
| `GET /api/v1/evaluations/copies/{id}/telecharger/` sur une copie non validée | **403** (RG16) |
| `GET /api/v1/evaluations/copies/{id}/telecharger/` sur la copie d'un collègue | **404** (RG15) |
| `GET /api/v1/cours/{id}/telecharger/` sur un brouillon d'instructeur | **404** |
| `GET /api/v1/evaluations/composition/{id}/` hors créneau | **403** (RG23) |

Connecté en **chef d'unité d'une autre unité** :

| Appel | Réponse attendue |
|---|---|
| `POST /api/v1/carnet/carnets/{id}/valider/` sur un carnet d'une autre unité | **403** ou **404** |

### 6.3 Traçabilité

| # | Action | Résultat attendu |
|---|---|---|
| 1 | Valider un document, puis consulter la liste | L'approbateur et la date de décision sont affichés (ENF3) |
| 2 | Viser un carnet, puis le consulter | Le chef d'unité et la date du visa sont affichés |
| 3 | Valider une copie, puis consulter la correction | Le correcteur et la date sont conservés |

---

## 7. L'API par Swagger

http://127.0.0.1:8000/api/docs/

La session est partagée avec l'application React : il suffit d'être connecté
dans l'interface pour que Swagger appelle l'API sous la même identité.

Pour une écriture (POST, PUT, PATCH, DELETE), Django exige le jeton CSRF.
Swagger l'envoie si le cookie `csrftoken` est posé — ouvrir une fois
`/api/v1/comptes/csrf/` suffit.

| Module | Routes |
|---|---|
| comptes | `/comptes/connexion/`, `/comptes/moi/`, `/comptes/utilisateurs/`, `/comptes/unites/`, `/comptes/journal-connexions/` |
| parcours | `/parcours/periodes-essai/`, `/parcours/mentorats/`, `/parcours/formations/`, `/parcours/qualifications/`, `/parcours/pieces-dossier/`, `/parcours/resume/` |
| evaluations | `/evaluations/questions/`, `/evaluations/evaluations/`, `/evaluations/composition/{id}/`, `/evaluations/copies/`, `/evaluations/copies/{id}/telecharger/` |
| cours | `/cours/`, `/cours/par-theme/`, `/cours/themes/`, `/cours/{id}/telecharger/` |
| documents | `/documents/`, `/documents/produire/`, `/documents/{id}/decider/`, `/documents/{id}/telecharger/` |
| carnet | `/carnet/carnets/`, `/carnet/carnets/mien/`, `/carnet/carnets/elements/`, `/carnet/carnets/{id}/valider/`, `/carnet/carnets/{id}/telecharger/` |

---

## 8. Fiche de suivi

À imprimer et à remplir pendant la séance.

| § | Scénario | Compte | Attendu | Constaté | OK |
|---|---|---|---|---|---|
| 4.1 | Connexion, session, déconnexion | tous | | | ☐ |
| 4.2 | Administration des comptes, unités, journal | `alassane.zongo` | UC2–UC5 | | ☐ |
| 4.3 | Périodes d'essai, mentor, échéances | `salimata.compaore` | UC6–UC8, UC12 | | ☐ |
| 4.4 | Banque de questions, génération, EAMAC | `mariam.ouedraogo` | UC11, UC13, UC14 | | ☐ |
| 4.5 | Composition, pièces, notes | `fatoumata.kabore` | UC15, UC18, UC26 | | ☐ |
| 4.6 | Correction et avis | évaluateur, responsable | UC16, UC17 | | ☐ |
| 4.7 | Documents : produire, valider, télécharger | 3 comptes | UC21, UC22, UC25 | | ☐ |
| 4.8 | Carnet ARCEP : consigner, viser, télécharger | 3 comptes | UC23, UC24 | | ☐ |
| 4.9 | Cours : déposer, consulter | instructeur, agent | UC19, UC20 | | ☐ |
| 4.10 | Évaluation du mentorat | `issa.sawadogo` | UC9 | | ☐ |
| 5 | Les 24 règles de gestion | — | RG1–RG24 | | ☐ |
| 6 | Cloisonnement et traçabilité | — | ENF2, ENF3, RG15 | | ☐ |
| 7 | API par Swagger | — | — | | ☐ |

**Date de la séance** : ............................
**Testeur** : ............................................

---

## Limite connue

La **mise en page des PDF** (rapports, bordereau, carnet) est **provisoire** :
les canevas officiels de l'unité QIP n'ont pas été fournis. Les PDF contiennent
bien les données attendues et un espace de signature (EF27), mais leur
présentation reste à aligner. Voir `AUDIT.md`, §10.1 écart E1.
