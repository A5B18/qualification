# AUDIT.md — Lot 0 : audit de l'existant

**Projet** : application de suivi des agents de l'unité QIP (service MIRE-I), ASECNA Burkina Faso
**Branche** : `restructuration` · **Commit de départ** : `0ab6dc6`
**Date** : 30 novembre 2026
**Référence** : dossier de développement, **version révisée** (back-end Django + DRF, front-end React en application monopage).
**Aucun fichier du code n'a été modifié.**

---

## 0. Décisions déjà prises

| Point | Décision | Effet sur le plan |
|---|---|---|
| **Architecture d'interface** | Back-end Django/DRF + front-end React. La spécification révisée l'impose ; l'architecture existante est donc **conforme**. | Aucun gabarit Django à écrire. Le travail porte sur les modèles, les règles, les vues API et l'adaptation des pages React. |
| **Correction des copies** | Passage à la correction automatique. Migration de tout ce qui est convertible, **archivage du texte brut** des anciennes réponses, **rapport des questions non convertibles** à reprendre à la main. | Lots 3 et 4. |
| **Identifiant de connexion** (Question 1) | L'identifiant est **distinct du matricule** et vaut **`prenom.nom`**, en minuscules et sans accents, numéroté en cas d'homonymie. | Appliqué au lot 1 (migration `comptes.0002`). |
| **Applications hors spécification** | `apps.agents` **mise de côté** (code et données conservés, hors applications actives). `apps.workflows` **supprimée**. | Lot 1. |

---

## Synthèse

Le code existant est de bonne facture : 11 applications Django structurées, ~151 tests, des règles métier réellement codées dans les modèles (seuil 70/100, alerte J-14, unicité du mentorat actif), une traçabilité des connexions fonctionnelle, un front-end React déjà organisé avec un module d'appel à l'API unique. **La pile technique est désormais conforme à la spécification.**

Ce qui reste à traiter se répartit en trois catégories :

| Catégorie | Contenu |
|---|---|
| **Alignements d'architecture** (§7.1) | JWT → **session Django + CSRF** (imposé, « n'utilise pas de jetons ») · React et API sur la **même origine** · dossier `frontend/` · une page React **par écran** |
| **Écarts de modèle** (§7.2) | **Correction manuelle → automatique** (modèle `Proposition` absent) · **période d'essai en 2 lignes → 1 ligne** |
| **Règles non appliquées** (§3) | 11 règles absentes, 10 partielles, 3 appliquées |

**Deux défauts de conformité que je signale particulièrement** :

1. **RG18 est annulée** par une contrainte d'unicité conditionnelle : un agent peut recomposer une évaluation après l'avoir soumise.
2. **RG16 est contournable** : un seul champ `score`, renseigné avant validation du chef, donc la note est lisible trop tôt.

---

## 1. Organisation actuelle

### 1.1 Arborescence

```
qualification/
├── asecna_backend/          Django 5.2.19 + DRF 3.18.3 (API JSON)
│   ├── apps/                11 applications
│   ├── config/              settings (base/development/production), urls, wsgi
│   ├── core/                permissions, validators, pagination, exceptions, mixins
│   ├── tests/               test_api_contract.py
│   ├── fixtures/            initial_data.json, transfert-sqlite.json
│   ├── scripts/             create_demo_data.py
│   ├── docker/              docker-compose.yml
│   └── media/               fichiers déposés
└── asecna_frontend/         React 18 + Vite + TypeScript + Tailwind CSS
    ├── src/api/             client.ts (axios + JWT) · index.ts (209 l., tous les endpoints)
    ├── src/store/           AuthContext.tsx · authContextValue.ts
    ├── src/components/      Layout.tsx
    └── src/pages/           11 pages
```

> La spécification demande un dossier nommé **`frontend/`**. L'existant s'appelle `asecna_frontend/` → renommage à prévoir (§7.1).

### 1.2 Applications Django existantes (11) et cible (6)

| Application existante | Modèles | Application cible |
|---|---|---|
| `apps.accounts` | `User`, `UserRole`, `AgentProfile` | `comptes` |
| `apps.units` | `Unit` | `comptes` |
| `apps.audit` | `AuditLog`, `LoginHistory` | `comptes` |
| `apps.probation` | `ProbationPeriod` | `parcours` |
| `apps.mentoring` | `MentoringRecord` | `parcours` |
| `apps.training` | `Specialty`, `Training`, `Course`, `Internship`, `QualificationMaintenance` | éclatée entre `parcours` et `cours` |
| `apps.evaluations` | `Question`, `Exam`, `ExamSession`, `Answer` | `evaluations` |
| `apps.reports` | `Report` | `documents` |
| `apps.arcep` | `ARCEPBook`, `ARCEPEntry`, `ARCEPSignature` | `carnet` |
| `apps.agents` | `AgentSkill`, `AgentCertification`, `PerformanceIndicator` | **mise de côté** (§0) |
| `apps.workflows` | `ApprovalWorkflow` | **supprimée** (§0) |

### 1.3 Vues API et sérialiseurs

Toutes les vues sont des **ViewSets DRF** renvoyant du JSON : ≈ 1 950 lignes sur 11 fichiers `views.py`, avec un `serializers.py` par application. **Cette couche correspond à la ligne de vie « control » des diagrammes de séquence** : elle est conservée et adaptée, pas réécrite.

Points d'entrée (`config/urls.py`) : préfixe **`/api/v1/`** — bien situé sous `/api/`, conforme. Plus `admin/`, et la documentation OpenAPI (`/api/schema/`, `/api/docs/`, `/api/redoc/`) via `drf-spectacular`.

Le découpage des règles est partiellement conforme : une partie est bien dans les modèles (`ProbationPeriod.clean()`, `MentoringRecord.approve()`, `ExamSession.approve()`), mais certaines décisions métier sont écrites directement dans les vues (transitions de statut des rapports dans `apps/reports/views.py`) alors que la spécification les place dans les méthodes de modèle (`Document.valider()`, `Document.rejeter()`).

### 1.4 Côté React : pages, appels à l'API, gestion de la connexion

**Routage** (`src/App.tsx`, React Router) — 11 routes applicatives + connexion + 404 :

| Route | Page | UC couverts |
|---|---|---|
| `/login` | `auth/LoginPage.tsx` | UC1 |
| `/dashboard` | `dashboard/DashboardPage.tsx` | tableau de bord (UC1) |
| `/agents` · `/agents/:id` | `agents/AgentsPage.tsx` · `AgentDetailPage.tsx` | UC2, UC3 |
| `/units` | `units/UnitsPage.tsx` | UC4 |
| `/probation` | `probation/ProbationPage.tsx` | UC6, UC7 |
| `/mentoring` | `mentoring/MentoringPage.tsx` | UC8, UC9 |
| `/training` | `training/TrainingPage.tsx` | UC10, UC19, UC20 |
| `/training/maintenances` | `training/QualificationMaintenancePage.tsx` | UC12 |
| `/evaluations` | `evaluations/EvaluationsPage.tsx` | UC13, UC15, UC16, UC18 |
| `/reports` | `reports/ReportsPage.tsx` | UC22 |
| `/arcep` | `arcep/ARCEPPage.tsx` | UC23, UC24 |

> ⚠️ La spécification demande **une page React par écran** (une par ligne de vie « boundary »). Aujourd'hui **11 pages couvrent 18 cas d'utilisation** : `EvaluationsPage` en porte quatre à elle seule, `TrainingPage` trois. **Ces pages doivent être éclatées** (§7.1).

**Module d'appel à l'API** — l'existant respecte déjà le principe du module unique :

- `src/api/client.ts` : instance axios, `API_BASE = ${VITE_API_BASE_URL}/api/v1`, intercepteurs de requête (injection `Authorization: Bearer`) et de réponse (rafraîchissement automatique du jeton sur 401, mutualisé pour éviter les rafraîchissements concurrents), et `apiErrorMessage()` qui sait lire le format d'erreur normalisé du back-end (`{ error: { code, message, details } }`).
- `src/api/index.ts` (209 lignes) : toutes les fonctions d'appel regroupées par domaine (`authApi`, `unitsApi`, `probationApi`…).

**C'est la bonne structure.** Seul le mécanisme d'authentification change : les intercepteurs JWT sont à remplacer par l'envoi du cookie de session et de l'en-tête `X-CSRFToken`.

**Gestion de la connexion** (`src/store/AuthContext.tsx`) :

- `login()` : `POST /auth/login/` → récupère `access` + `refresh`, les stocke dans **`localStorage`**, puis `GET /auth/me/` pour le profil complet (rôles, statut) également mis en `localStorage`.
- `logout()` : `POST /auth/logout/` pour blacklister le jeton de rafraîchissement, puis purge locale.
- `readStoredSession()` : restaure la session depuis `localStorage` au démarrage.
- `refreshProfile()` : recharge `/auth/me/` après un changement de rôle.

**À refaire entièrement** : avec une session Django, il n'y a plus de jeton à stocker. La session vit dans un cookie `HttpOnly` et l'état React se limite au profil renvoyé par `/auth/me/`.

### 1.5 Configuration : conformité

| Point | Existant | Spécification | Verdict |
|---|---|---|---|
| Back-end | Django 5.2.19 + DRF 3.18.3 | Django + DRF, API JSON | ✅ conforme |
| Préfixe de l'API | `/api/v1/` | sous `/api/` | ✅ conforme |
| Front-end | React 18 + Vite + TypeScript | React, application monopage | ✅ conforme |
| Module d'appel à l'API | `src/api/client.ts` + `index.ts` | module unique | ✅ conforme (à adapter) |
| Base de données | PostgreSQL via `psycopg[binary]` | PostgreSQL + psycopg | ✅ conforme |
| Variables sensibles | `.env` lu par `python-decouple` | `.env` | ✅ conforme |
| `LANGUAGE_CODE` | `fr-fr` | français | ✅ conforme |
| Pagination | `core.pagination.StandardPagination`, `PAGE_SIZE = 20` | pagination (ENF5) | ✅ conforme |
| **Authentification** | **JWT (SimpleJWT + blacklist), jetons en `localStorage`** | **session Django + CSRF, sans jetons** | ❌ **à remplacer** |
| **Origine** | CORS (`CORS_ALLOW_ALL_ORIGINS` en dev), `VITE_API_BASE_URL` vers `http://127.0.0.1:8000` | React et API sur la **même origine** | ❌ à corriger |
| **Dossier front-end** | `asecna_frontend/` | `frontend/` | ⚠️ à renommer |
| **Pages React** | 11 pages pour 18 cas | **une page par écran** | ⚠️ à éclater |
| `TIME_ZONE` | `Africa/Dakar` | **`Africa/Ouagadougou`** | ❌ à corriger |
| Modèle utilisateur | `accounts.User` (unique) | `comptes.Utilisateur` (unique) | ⚠️ à renommer |
| Service des fichiers React compilés | aucun (serveur Vite séparé) | Nginx sert le build, transmet `/api/` à Gunicorn | ❌ à mettre en place |
| Bibliothèque PDF | **aucune** | ReportLab ou WeasyPrint | ❌ à ajouter |

### 1.6 Résidus techniques à nettoyer

- **`asecna_backend/config/`** contient un **second squelette de projet Django complet** et inutilisé : sous-dossiers `accounts/`, `career/`, `core/`, `parameters/`, `reports/`, un `config/config/settings.py`, un `manage.py` et des `migrations/` vides. Seuls `config/settings/`, `config/urls.py`, `config/wsgi.py` et `config/asgi.py` sont réellement utilisés.
- **`apps/training/qualification_maintenance.py`** redéfinit intégralement la classe `QualificationMaintenance` déjà présente dans `apps/training/models.py`, avec le **même `db_table`** et les **mêmes noms d'index**. Le fichier n'est importé nulle part : c'est du code mort qui provoquerait une erreur de démarrage s'il venait à l'être.
- `db.sqlite3` (647 Ko) et `.coverage` sont présents dans le dossier de travail alors que la base cible est PostgreSQL.

---

## 2. Modèle de données : correspondance classe par classe

Légende : ✅ présent et conforme · ⚠️ présent à renommer/adapter · ❌ absent

### Application `comptes`

#### `Unite` → `units.Unit` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `code` | `code` | conserver |
| `libelle` | `name` | **renommer** |
| `getUnite()` | — | **ajouter** |

*Champs existants hors spécification* : `unit_type`, `location`, `country`, `description`, `is_active`, `created_at`, `updated_at`. `unit_type` contient des valeurs du contrôle aérien (TWR, APP, ACC, FIC…) sans rapport avec l'unité QIP → **votre décision** (§5).

#### `Role` → ❌ **absent en tant que table**

Les rôles sont une énumération `FunctionalRole` (TextChoices) + une table de liaison `UserRole`. La spécification demande une **table `Role`** et un **M2M** depuis `Utilisateur`.

Les 7 valeurs existantes correspondent aux 7 rôles spécifiés : `AGENT`, `EVALUATOR`, `INSTRUCTOR`, `MENTOR`, `APPROVER`, `UNIT_CHIEF`, `ADMIN`.

> **Remarque de conception** : la spécification (§3) présente « Approbateur » comme un rôle **abstrait** dont héritent chef d'unité et responsable. Or l'existant stocke `APPROVER` comme un 7ᵉ rôle concret, et la liste des 7 rôles concrets de la §3 comprend « Responsable » — pas « Approbateur ». **Question à trancher** : la table `Role` contient-elle `responsable` (et « approbateur » reste purement abstrait, implémenté comme « chef d'unité OU responsable »), ou conserve-t-on `APPROVER` en base ?

`UserRole` porte en plus `assigned_by`, `assigned_at`, `revoked_at`, `is_active`, `notes` : utile pour la traçabilité (ENF3), conservable comme table intermédiaire du M2M (`through`).

#### `Utilisateur` → `accounts.User` + `accounts.AgentProfile` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `matricule` (unique) | `User.matricule` (unique) | conserver — ⚠️ validateur imposant `ASE-YYYY-NNNN` |
| `nom` | `User.last_name` | **renommer** |
| `prenom` | `User.first_name` | **renommer** |
| `email` | `User.email` | conserver |
| `dateRecrutement` | `AgentProfile.hire_date` | **remonter sur `Utilisateur`** |
| `identifiant` | — | **ajouter** (voir Question 1) |
| `motDePasse` | `User.password` (hérité) | conserver (haché par Django ✅) |
| `actif` | `User.is_active` | **renommer** |
| `unite` : FK `Unite` PROTECT | `AgentProfile.unit` FK PROTECT **`null=True`** | **remonter sur `Utilisateur`** et **rendre non nul** (RG13) |
| `roles` : M2M `Role`, ≥ 1 | via `UserRole` | adapter en M2M + contrainte ≥ 1 |
| `verifierIdentifiants()` | — | **ajouter** |
| `getRoles()` | `get_active_roles()` | **renommer** |
| `attribuerRoles()` | — | **ajouter** |
| `getInformations()` | — | **ajouter** |
| `listerParRole()` | — | **ajouter** |

*Champs existants hors spécification* : `phone`, `photo`, `is_staff`, `date_joined`, et le modèle `AgentProfile` entier (`status`, `specialty`, `qualification_date`, `notes`).

> **Question 1 — `identifiant` vs `matricule`** : la spécification distingue les deux attributs. L'existant utilise le matricule comme identifiant de connexion (`USERNAME_FIELD = 'matricule'`), et la page React envoie bien `{ matricule, password }`. Faut-il (a) ajouter un champ `identifiant` distinct, ou (b) considérer que le matricule **est** l'identifiant ? Votre réponse conditionne l'écran de connexion (DS01).

> **Question 2 — format du matricule** : le validateur impose `ASE-YYYY-NNNN`. Est-ce le format réel des matricules de l'unité QIP ? Sinon il bloquera la saisie des vrais agents.

> **Question 3 — `AgentProfile.status`** : RG14 impose que l'étape du parcours se **déduise des données** (essai, mentorat, qualification) et ne soit jamais portée par un rôle. L'existant stocke un champ `status` (NEW, PROBATION, MENTORED, TRAINEE, QUALIFIED, SUSPENDED, RETIRED). Je propose de le remplacer par une propriété calculée, exposée en lecture seule par le sérialiseur. Confirmez-vous ?

#### `JournalConnexion` → `audit.LoginHistory` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `dateHeure` | `timestamp` | **renommer** |
| `utilisateur` : FK | `user` : FK | **renommer** |

*Champs hors spécification* : `matricule_attempted`, `result` (SUCCESS/FAILURE), `ip_address`, `user_agent`. **Recommandation : les conserver** — ils servent ENF3 et l'écran UC5 (journal filtrable) sans contredire la conception.

Le modèle `AuditLog` (trace de toute requête POST/PUT/PATCH/DELETE) est hors spécification → §5.

---

### Application `parcours`

#### `PieceDossier` → ❌ **absent**

Aucun modèle équivalent. `agents.AgentCertification` porte un `certificate_file` mais sert un autre objet (certifications officielles), il ne peut pas tenir lieu de pièce de dossier. **À créer intégralement** : `typePiece`, `fichier`, `dateDepot`, `agent` FK CASCADE.

#### `PeriodeEssai` → `probation.ProbationPeriod` ⚠️ **(restructuration lourde)**

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `dateDebut` | `start_date` | **renommer** |
| `dateFin` | `end_date` | **renommer** |
| `nombreRenouvellements` (0 ou 1) | `attempt_number` (1 ou 2) | **transformer** — voir ci-dessous |
| `concluante` | déduit de `probation_status` | **ajouter** en booléen |
| `contratRompu` | — | **ajouter** (RG7) |
| `agent` : FK | `agent` : FK | conserver |
| `renouveler()` | propriété `is_renewable` (lecture seule) | **ajouter la méthode** |
| `getDonnees()` | — | **ajouter** |

> ⚠️ **Écart de modélisation du renouvellement.** L'existant crée **deux lignes** (`attempt_number` = 1 puis 2) avec une contrainte `CheckConstraint` et des règles dans `clean()`. La spécification décrit **une seule ligne** dont `nombreRenouvellements` passe de 0 à 1 et dont `dateFin` est repoussée de 3 mois. Les deux traduisent la même règle métier mais sont incompatibles en base : **une migration de données est obligatoire** (R1, §6).

*Champs hors spécification* : `actual_end_date`, `probation_status`, `score`, `unit_chief_comment`, `mentor_comment`, `evaluated_by`.

#### `Mentorat` → `mentoring.MentoringRecord` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `dateDebut` | `start_date` | **renommer** |
| `dateFin` | `end_date` | **renommer** |
| `objectifs` | `objectives` | **renommer** |
| `note` | — | ❌ **ajouter** |
| `appreciation` | `mentor_opinion` | **renommer** |
| `reussi` | — | ❌ **ajouter** |
| `mentore` : FK | `agent` : FK | **renommer** |
| `mentor` : FK | `mentor` : FK | conserver |
| `getDetails()` | — | **ajouter** |
| `enregistrerEvaluation()` | — | **ajouter** |
| `calculerResultat()` | — | **ajouter** (RG5, seuil 70/100) |

**L'absence de `note` est bloquante pour RG5** : le mentorat n'est aujourd'hui évalué que par du texte libre, il n'existe aucune note chiffrée ni aucun calcul de réussite. L'écran UC9 (DS04) attend pourtant un formulaire « note et appréciation, résultat calculé ».

*Champs hors spécification* : `unit_chief`, `mentor_observations`, `unit_chief_opinion`, `mentoring_status` (DRAFT→SUBMITTED→APPROVED/REJECTED/COMPLETED), `submitted_at`, `approved_at`.

#### `Formation` → éclatée sur `training.Training` + `training.Internship` ⚠️ **(restructuration lourde)**

La spécification décrit **un seul modèle `Formation` rattaché à un agent**. L'existant sépare :

- `Training` : catalogue de formations, **sans lien avec un agent**
- `Internship` : stage d'un agent (`agent`, `start_date`, `end_date`, `is_passed`)
- `QualificationMaintenance` : contrôle de maintien
- `Specialty` : spécialité (hors spécification)

| Attribut spécifié | Équivalent existant | Action |
|---|---|---|
| `type` (`TypeFormation`) | `Training.training_type` / `Internship.internship_type` | **fusionner et réaligner les valeurs** |
| `intitule` | `Training.title` | **renommer** |
| `dateDebut` / `dateFin` | `Internship.start_date` / `end_date` | **rapatrier** |
| `resultat` | `Internship.is_passed` | **renommer** |
| `agent` : FK | `Internship.agent` | **rapatrier** |
| `enregistrerResultat()` | — | **ajouter** |

Valeurs d'énumération à réaligner :

| `TypeFormation` spécifié | Valeurs existantes |
|---|---|
| `prequalification` | *(absent)* |
| `stageQualifiant` | `QUALIFYING` |
| `stageNonQualifiant` | `NON_QUALIFYING` |
| `maintien` | *(porté par un modèle distinct)* |
| — | `ELEARNING`, `WORKSHOP` (hors spécification) |

#### `Qualification` → ❌ **absent**

Aucun modèle. Les données sont éparpillées : `AgentProfile.qualification_date` (date d'obtention) et `QualificationMaintenance.due_date` (échéance). **À créer** : `dateObtention`, `dateEcheanceMaintien`, `formation` OneToOne, `calculerEcheanceMaintien()`, `listerParUnite()`.

---

### Application `evaluations`

#### `Question` → `evaluations.Question` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `enonce` | `text` | **renommer** |
| `type` | `question_type` | **renommer** — les 3 valeurs correspondent ✅ |
| `difficulte` (1 à 5) | `difficulty` + validateurs 1–5 | **renommer** ✅ règle déjà appliquée |
| `version` | — | ❌ **ajouter** (RG11) |
| `active` | `is_active` | **renommer** ✅ |
| `ajouterProposition()` | — | **ajouter** |
| `selectionner()` | — | **ajouter** (RG21) |

Les trois valeurs de `question_type` (`GENERAL`, `TECHNICAL`, `UNIT_SPECIFIC`) correspondent exactement aux trois parties de RG4 : généralités ASECNA, connaissances techniques, unité d'affectation. ✅

*Champs hors spécification* : `question_kind` (MCQ/TF/OPEN), `correct_answer`, `options` (JSON), `points`, `training`, `created_by`.

#### `Proposition` → ❌ **absent**

Les propositions sont stockées dans un **`JSONField options`** (liste de chaînes) + un champ texte `correct_answer`. La spécification exige une **table `Proposition`** (`texte`, `estCorrecte`, FK `question` CASCADE, au moins 2 par question).

**Conséquence directe** : sans table `Proposition`, la correction automatique (`Copie.corrigerAutomatiquement()`) est impossible. **Migration de données nécessaire** pour éclater chaque tableau JSON en lignes (R2, §6).

#### `Evaluation` → `evaluations.Exam` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `type` (`TypeEvaluation`) | — | ❌ **ajouter** (essai, mentorat, qualification, maintien) |
| `dateHeureDebut` | `start_datetime` | **renommer** |
| `dateHeureFin` | `end_datetime` | **renommer** |
| `nombreQuestions` | — | **ajouter** |
| `concepteur` : FK | `created_by` | **renommer** |
| `questions` : M2M ≥ 1 | `questions` : M2M | ajouter la contrainte ≥ 1 |
| `ajouterQuestions()` | — | **ajouter** |
| `getQuestions()` | — | **ajouter** |
| `estOuverte()` | — | **ajouter** (RG23) |
| `aDejaCompose()` | — | **ajouter** (RG18) |

*Champs hors spécification* : `title`, `training`, `duration_minutes`, `passing_score`, `exam_status`.

#### `Copie` → `evaluations.ExamSession` ⚠️ **(restructuration lourde)**

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `dateSoumission` | `submitted_at` | **renommer** |
| `noteProvisoire` | `score` (champ unique) | **dédoubler** |
| `noteFinale` | `score` (champ unique) | **dédoubler** |
| `statut` (`soumise`/`corrigee`/`validee`) | `session_status` (6 états) | **réduire à 3 états** |
| `reussi` | `is_passed` | **renommer** |
| `evaluation` / `agent` : FK | `exam` / `agent` : FK | **renommer** |
| `correcteur` : FK nullable | `graded_by` | **renommer** |
| unicité `(evaluation, agent)` | unicité **conditionnelle** à `IN_PROGRESS` | ❌ **rendre inconditionnelle** (RG18) |
| `corrigerAutomatiquement()` | — | ❌ **ajouter** |
| `getDetails()` | — | **ajouter** |
| `valider()` | `approve()` | **renommer** |
| `calculerResultat()` | `compute_score_from_items()` (partiel) | **adapter** (RG5) |

> ⚠️ **Deux défauts de conformité notables :**
>
> 1. **RG18 n'est pas appliquée.** La contrainte d'unicité ne porte que sur les sessions `IN_PROGRESS` : un agent qui a déjà soumis une copie peut en ouvrir une seconde sur la même évaluation.
> 2. **RG16 est contournable.** Un seul champ `score`, renseigné dès `submit_for_approval()`, donc **avant** validation du chef. L'agent peut lire une note qui n'est pas encore définitive. La spécification sépare `noteProvisoire` et `noteFinale` précisément pour l'empêcher — et le sérialiseur devra masquer `noteFinale` tant que le statut n'est pas `validee`.

#### `Reponse` → `evaluations.Answer` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `copie` : FK CASCADE | `session` : FK CASCADE | **renommer** ✅ |
| `question` : FK | `question` : FK | conserver |
| `propositions` : M2M `Proposition` | `response` (texte libre) | ❌ **remplacer** |

*Champs hors spécification* (liés à la correction manuelle) : `evaluator_score`, `is_correct`, `feedback`, `corrected_by`, `corrected_at`.

#### `AvisCorrection` → ❌ **absent**

Aucun modèle. Le plus proche est `ExamSession.rejection_reason` (motif de rejet du chef) ou le modèle générique `workflows.ApprovalWorkflow` (supprimé, §0). **À créer** : `commentaire`, `date`, FK `copie`, FK `approbateur`.

---

### Application `cours`

#### `Cours` → `training.Course` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `titre` | `title` | **renommer** |
| `theme` | — | ❌ **ajouter** (UC20 : liste par thème) |
| `fichier` | `file` | **renommer** — ⚠️ aucun contrôle de taille (RG24) |
| `datePublication` | `created_at` | **renommer** |
| `instructeur` : FK | `instructor` : FK | **renommer** |

*Champs hors spécification* : `training` (FK obligatoire vers le catalogue), `content`, `order`, `is_published`. La spécification place `Cours` dans une application autonome, **sans dépendance à `Formation`**.

---

### Application `documents`

#### `Document` → `reports.Report` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `type` (`TypeDocument`) | `report_type` | **renommer et réaligner** |
| `dateGeneration` | `created_at` | **renommer** |
| `fichier` | `file` | conserver |
| `statut` (`StatutDocument`) | `report_status` | **renommer et réaligner** |
| `motifRejet` | — | ❌ **ajouter** (test T24) |
| `periodeEssai` / `mentorat` / `formation` : FK nullables | — | ❌ **ajouter** (seul `agent` existe) |
| `approbateur` : FK nullable | `approver` | **renommer** |
| `produireFichier()` | — | ❌ **ajouter** (aucune génération PDF) |
| `getContenu()` | — | **ajouter** |
| `valider()` / `rejeter()` | logique écrite dans les actions de vue | **déplacer dans le modèle** |

Valeurs à réaligner :

| `TypeDocument` spécifié | Existant |
|---|---|
| `rapportPeriodeEssai` | `PROBATION` ✅ |
| `rapportMentorat` | `MENTORING` ✅ |
| `bordereauEnvoi` | ❌ **absent** |
| — | `ASSESSMENT` (bilan périodique — hors spécification) |

| `StatutDocument` spécifié | Existant |
|---|---|
| `enAttente` | `DRAFT` + `SUBMITTED` (2 états au lieu d'1) |
| `valide` | `APPROVED` ✅ |
| `rejete` | `REJECTED` ✅ |

**Aucune bibliothèque PDF n'est installée** (ni ReportLab, ni WeasyPrint, ni aucune autre) et aucun code ne génère de PDF. Le champ `file` n'est jamais alimenté automatiquement. Tout le lot 6 est à construire.

---

### Application `carnet`

#### `CarnetARCEP` → `arcep.ARCEPBook` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `dateOuverture` | `opened_at` | **renommer** |
| `valide` | — | ❌ **ajouter** |
| `dateValidation` | — | ❌ **ajouter** |
| `agent` : OneToOne | `agent` : OneToOne | conserver ✅ |
| `chefUnite` : FK nullable | — | ❌ **ajouter** |
| `ajouterElement()` | — | **ajouter** (RG10) |
| `getElements()` | — | **ajouter** |
| `valider()` | — | **ajouter** |

> ⚠️ **Modèle de validation différent.** L'existant valide le carnet par **signatures périodiques** (`ARCEPSignature` : `period_start`, `period_end`, `unit_chief`), une entrée étant « valide » si une signature couvre sa date. La spécification décrit **un indicateur unique sur le carnet** (`valide`, `dateValidation`, `chefUnite`) que tout nouvel élément remet à faux (RG10, figure D8).
>
> **RG10 n'est pas implémentable en l'état** : avec des signatures par période, ajouter une entrée dans une période déjà signée ne relance aucune validation. Le modèle `ARCEPSignature` doit être retiré ou conservé en complément → **votre décision** (§5).

#### `ElementCarnet` → `arcep.ARCEPEntry` ⚠️

| Attribut spécifié | Champ existant | Action |
|---|---|---|
| `date` | `entry_date` | **renommer** |
| `nature` | — | ❌ **ajouter** |
| `description` | `activity` | **renommer** |
| `carnet` : FK CASCADE | `book` : FK CASCADE | **renommer** ✅ |

*Champs hors spécification* : `duration_hours`, `notes`.

---

## 3. Règles de gestion RG1 à RG24

| Réf. | État | Où, dans le code existant |
|---|---|---|
| **RG1** — essai de 3 mois | ⚠️ **partielle** | `apps/probation/models.py` → `clean()` **vérifie** une durée de 80 à 100 jours mais ne **calcule** jamais `dateFin`. La spécification impose `save()` : `dateFin = dateDebut + 3 mois`. |
| **RG2** — renouvelable une fois | ⚠️ **partielle** | `apps/probation/models.py` → `CheckConstraint attempt_number ∈ [1,2]`, règles dans `clean()`, propriété `is_renewable`. Logique correcte mais **modélisation différente** (2 lignes) et **méthode `renouveler()` absente**. |
| **RG3** — évaluation à J-14 | ⚠️ **partielle** | `apps/probation/models.py` → `evaluation_due_date`, `evaluation_is_due`, `days_until_evaluation`. Le calcul existe ✅ mais **aucun bloc du tableau de bord chef d'unité** ne l'affiche. |
| **RG4** — évaluation d'essai en 3 parties | ❌ **absente** | Les 3 types de questions existent (`QuestionType`) mais **aucune génération** ne garantit la présence des trois. |
| **RG5** — réussite à 70/100 | ⚠️ **partielle** | Seuil présent mais **dupliqué en 4 endroits** : `ProbationPeriod.PASSING_SCORE = 70`, `QualificationMaintenance.MAINTENANCE_SCORE = 70`, `Exam.passing_score` (défaut 70), `Training.passing_score` (défaut 70, **80 pour l'EAMAC**). La spécification exige **une constante unique**. De plus **le mentorat n'a pas de note** → règle inapplicable côté `Mentorat`. Le seuil de 80/100 contredit RG5 → **à arbitrer** (§5). |
| **RG6** — rapport d'essai selon canevas | ❌ **absente** | Aucune génération PDF dans le projet. |
| **RG7** — rupture de contrat pendant l'essai | ❌ **absente** | Pas de champ `contratRompu`. Le statut `ABANDONED` existe dans `ProbationStatus` mais n'est ni alimenté ni relié à la non-renouvelabilité. |
| **RG8** — mentor affecté après essai concluant | ❌ **absente** | `apps/mentoring/models.py` → `clean()` ne vérifie **que** que le mentor diffère de l'agent. Aucun contrôle d'une période d'essai concluante. |
| **RG9** — maintien tous les 2 ans | ⚠️ **partielle** | `QualificationMaintenance` existe avec `due_date`, mais la date est **saisie**, jamais calculée. Pas de type de formation `maintien` ni de type d'évaluation `maintien`. |
| **RG10** — carnet unique, validé, relancé à chaque ajout | ⚠️ **partielle** | `ARCEPBook.agent` est bien un OneToOne ✅. Mais la validation passe par `ARCEPSignature` (périodes) : **la relance de validation après ajout n'existe pas**. |
| **RG11** — question typée, difficulté 1–5, versions | ⚠️ **partielle** | `apps/evaluations/models.py` → `MinValueValidator(1)`, `MaxValueValidator(5)` ✅ et `question_type` ✅. **Le versionnement est totalement absent** (ni `version`, ni duplication à la modification). |
| **RG12** — journalisation des connexions | ✅ **appliquée** | `apps/audit/signals.py` → récepteurs `user_logged_in` et `user_login_failed` alimentant `LoginHistory`. ⚠️ **À revérifier après le passage à la session** : ces signaux sont déclenchés par `django.contrib.auth.login()`, ce qui sera le cas avec l'authentification par session. |
| **RG13** — un agent, une seule unité | ⚠️ **partielle** | `AgentProfile.unit` : FK `PROTECT` ✅ mais **`null=True, blank=True`** → un agent peut n'avoir aucune unité. Et le champ est sur le profil, pas sur l'utilisateur. |
| **RG14** — étape ≠ rôle | ⚠️ **partielle** | La séparation conceptuelle est respectée (`AgentStatus` ≠ `FunctionalRole`) ✅, mais l'étape est **stockée** dans `AgentProfile.status` au lieu d'être **déduite** des données. |
| **RG15** — un agent n'accède qu'à ses données | ⚠️ **largement appliquée** | Filtrage par `request.user` dans `get_queryset()` de `accounts`, `agents`, `arcep`, `evaluations`, `mentoring`, `probation`, `reports`, `training`. **Exception : `apps/workflows/views.py` renvoie tous les objets sans filtrage** (application supprimée au lot 1, §0). |
| **RG16** — correction définitive après validation | ⚠️ **partielle** | Le flux `SUBMITTED → PENDING_APPROVAL → GRADED` existe, mais **un seul champ `score`**, renseigné dès `submit_for_approval()` : la note est exposée par l'API avant validation. |
| **RG17** — téléchargement réservé aux documents validés | ❌ **absente** | Aucune vue API de téléchargement. Le champ `file` est servi directement via `MEDIA_URL`, **sans aucun contrôle d'accès ni de statut** — ce qui contredit aussi « fichiers déposés servis uniquement après contrôle d'accès » (§7 du dossier). |
| **RG18** — une évaluation composée une seule fois | ❌ **absente** | `apps/evaluations/models.py` → `UniqueConstraint(fields=['exam','agent'], condition=Q(session_status='IN_PROGRESS'))`. **La condition annule la règle** : après soumission, une seconde session est possible. |
| **RG19** — un seul mentor à la fois | ✅ **appliquée** | `apps/mentoring/models.py` → `UniqueConstraint(fields=['agent'], condition=Q(mentoring_status__in=['DRAFT','SUBMITTED']), name='unique_active_mentoring_per_agent')`. |
| **RG20** — maintien à 2 ans, alerte à 3 mois | ❌ **absente** | `due_date` est saisie à la main. **Aucun calcul `+2 ans`**, **aucune alerte à 3 mois**, pas de `calculerEcheanceMaintien()`. |
| **RG21** — pas de doublon de question | ❌ **absente** | Pas de `Question.selectionner()`, pas de tirage sans remise, pas d'erreur sur banque insuffisante. |
| **RG22** — cumul de rôles | ✅ **appliquée** | `apps/accounts/models.py` → `UserRole` autorise plusieurs rôles actifs ; `has_role()` et `get_active_roles()`. |
| **RG23** — évaluation ouverte entre début et fin, soumission auto | ❌ **absente** | `Exam.start_datetime` / `end_datetime` / `duration_minutes` existent, mais **aucun contrôle** (`estOuverte()` absent), **aucune sauvegarde périodique**, **aucune soumission automatique**. |
| **RG24** — fichier ≤ 5 Mo | ❌ **absente** | **Aucun validateur de taille dans tout le projet.** `core/validators.py` ne contient que `validate_matricule`, `validate_score`, `validate_phone`. |

**Bilan** : 3 règles appliquées (RG12, RG19, RG22) · 10 partiellement appliquées · 11 absentes.

---

## 4. Cas d'utilisation UC1 à UC26 : écrans existants

Les pages React constituent désormais la ligne de vie « boundary » attendue : elles sont **adaptées**, pas réécrites. La colonne « page existante » donne le fichier concerné.

| UC | Intitulé | Page existante | Observations |
|---|---|---|---|
| UC1 | S'authentifier | ⚠️ `auth/LoginPage.tsx` + `dashboard/DashboardPage.tsx` | Connexion **JWT** → à basculer en session + CSRF. **Refus d'un compte désactivé à vérifier** (réponse P2). |
| UC2 | Gérer comptes et dossiers | ⚠️ `agents/AgentsPage.tsx`, `AgentDetailPage.tsx` | Liste et détail présents. Désactivation à vérifier. |
| UC3 | Attribuer les rôles | ⚠️ intégré à `AgentDetailPage.tsx` | API `apps/accounts/views.py:251`. Pas de cases à cocher dédiées (DS19). |
| UC4 | Gérer les unités | ⚠️ `units/UnitsPage.tsx` | `apps/units/views.py` ne fait que 24 lignes (lecture seule probable) : formulaire de création/modification à vérifier. |
| UC5 | Consulter le journal | ❌ **page absente** | L'API existe (`apps/audit/views.py`, `/audit/logins/`), **aucune page React** ne l'affiche. |
| UC6 | Gérer la période d'essai | ⚠️ `probation/ProbationPage.tsx` | À aligner sur DS02. |
| UC7 | Renouveler la période d'essai | ⚠️ même page | Bouton conditionnel (relation « extend ») à vérifier. |
| UC8 | Affecter un mentor | ⚠️ `mentoring/MentoringPage.tsx` | **Sans contrôle RG8.** À séparer de UC9. |
| UC9 | Évaluer le mentorat | ⚠️ même page | **Pas de champ note** (RG5). À séparer de UC8. |
| UC10 | Enregistrer formations et stages | ⚠️ `training/TrainingPage.tsx` | Modèle éclaté (§2). À séparer de UC19/UC20. |
| UC11 | Enregistrer le résultat EAMAC | ❌ **page absente** | Pas de modèle `Qualification`. |
| UC12 | Suivre les échéances de maintien | ⚠️ `training/QualificationMaintenancePage.tsx` | **Sans alerte à 3 mois** (RG20). |
| UC13 | Gérer la banque de questions | ⚠️ `evaluations/EvaluationsPage.tsx` | **Sans versionnement** (RG11), **sans `Proposition`**. |
| UC14 | Générer une évaluation | ❌ **page absente** | Aucun tirage automatique de questions. |
| UC15 | Composer une évaluation | ⚠️ même page | **Sans compte à rebours, sans sauvegarde automatique, sans soumission automatique** (RG23). |
| UC16 | Valider la correction | ⚠️ même page | Correction **manuelle** réponse par réponse. |
| UC17 | Donner un avis | ❌ **page absente** | Modèle `AvisCorrection` absent. |
| UC18 | Consulter ses notes | ⚠️ même page | Filtrage par agent ✅, mais note exposée trop tôt (RG16). |
| UC19 | Déposer un cours | ⚠️ `training/TrainingPage.tsx` | **Sans limite de 5 Mo** (RG24). |
| UC20 | Consulter les cours | ⚠️ même page | **Pas de regroupement par thème** (champ `theme` absent). |
| UC21 | Générer un document | ❌ **page absente** | **Aucune génération PDF.** |
| UC22 | Valider un document | ⚠️ `reports/ReportsPage.tsx` | Actions `approve`/`reject` ✅ mais **motif de rejet non stocké** (T24). |
| UC23 | Renseigner le carnet ARCEP | ⚠️ `arcep/ARCEPPage.tsx` | **Champ `nature` absent.** |
| UC24 | Valider le carnet ARCEP | ⚠️ même page | Par **signatures périodiques**, pas conforme à D8. |
| UC25 | Télécharger un document validé | ❌ **absent** | **Aucun contrôle RG17.** |
| UC26 | Déposer les pièces du dossier | ❌ **page absente** | Modèle `PieceDossier` absent. |

**Bilan** : 18 cas partiellement couverts (à adapter et, pour plusieurs, à éclater en pages distinctes) · 8 cas sans page (UC5, UC11, UC14, UC17, UC21, UC25, UC26 — et la génération documentaire dans son ensemble).

---

## 5. Fonctions existantes absentes de la spécification

Conformément au mode d'emploi, **je ne supprime rien sans votre accord.** Les lignes 1 et 2 sont déjà tranchées (§0).

| # | Élément | Où | Statut / recommandation |
|---|---|---|---|
| 1 | **`apps.agents`** : `AgentSkill`, `AgentCertification`, `PerformanceIndicator` | app entière, 3 modèles + 126 lignes de vues | ✔️ **Décidé** : mise de côté, code et données conservés. |
| 2 | **`apps.workflows`** : `ApprovalWorkflow` générique | app entière | ✔️ **Décidé** : supprimée. |
| 3 | **`audit.AuditLog`** + `AuditMiddleware` | trace chaque POST/PUT/PATCH/DELETE | **Conserver** : sert ENF3 sans contredire la conception. |
| 4 | **`training.Specialty`** | modèle + FK sur `AgentProfile` et `Training` | **Votre décision** : utile si l'unité QIP distingue des spécialités, inutile sinon. |
| 5 | **`arcep.ARCEPSignature`** | validation du carnet par périodes | **Remplacer** par `valide` / `dateValidation` / `chefUnite` (RG10, D8). Les signatures existantes seront converties (R5). |
| 6 | **`accounts.AgentProfile.status`** | 7 statuts de parcours stockés | **Remplacer** par une propriété calculée (RG14) — Question 3. |
| 7 | **`Question.question_kind`** (MCQ/TF/OPEN) et `points` | questions ouvertes et barème | **Supprimer `OPEN`** : incompatible avec la correction automatique. `points` : votre décision (la spécification suppose un barème uniforme). |
| 8 | **Seuil 80/100 pour la qualification EAMAC** | `Training.passing_score` | **Contredit RG5** (70/100 partout). À arbitrer : RG5 s'applique-t-elle aussi à l'EAMAC ? |
| 9 | **Documentation OpenAPI** (`drf-spectacular` : `/api/schema/`, `/api/docs/`, `/api/redoc/`) | `config/urls.py` | **Conserver** — recommandé : l'API est maintenant la couche « control » officielle, sa documentation est un atout pour le chapitre 3. Hors spécification, donc votre décision. |
| 10 | **`django-cors-headers`** | middleware + réglages | **Devient inutile** une fois React et l'API sur la même origine. À retirer au lot 1 (après votre accord). |
| 11 | **Squelette Django mort dans `config/`** | `config/accounts\|career\|core\|parameters\|reports`, `config/config/` | **Supprimer** : jamais chargé, source de confusion. |
| 12 | **`apps/training/qualification_maintenance.py`** | doublon du modèle `QualificationMaintenance` | **Supprimer** : code mort, `db_table` et noms d'index en collision. |
| 13 | **`User.phone`, `User.photo`** | modèle utilisateur | **Conserver** : sans effet sur les règles. |
| 14 | **Docker / docker-compose** | `docker/`, `docker-compose.yml` | **Conserver** : utile, sans incidence sur la conception. |
| 15 | **Tailwind CSS** | `tailwind.config.js`, `postcss.config.js` | **Conserver** : la version révisée du dossier n'impose plus de bibliothèque de mise en page, seulement « React, en français ». |

---

## 6. Risques pour les données déjà saisies

La base de développement contient des données (`db.sqlite3` de 647 Ko, fixtures `initial_data.json` et `transfert-sqlite.json`). Chaque point ci-dessous **exige une migration de données** écrite à la main, pas un simple `makemigrations`.

| Risque | Gravité | Données concernées | Parade |
|---|---|---|---|
| **R1 — Fusion des périodes d'essai** | 🔴 **élevée** | `probation_period` : chaque paire (`attempt_number` 1 et 2) doit devenir **une seule ligne** avec `nombreRenouvellements = 1` et la `dateFin` de la 2ᵉ tentative. Les commentaires et notes de la 1ʳᵉ tentative **seront perdus** si rien n'est prévu. | Migration de données avec archivage préalable en JSON. Décider du sort des champs non repris. |
| **R2 — Éclatement du JSON en `Proposition`** | 🔴 **élevée** | `evaluations_question.options` (JSON) + `correct_answer` (texte) → N lignes `Proposition`. Les questions dont `correct_answer` ne correspond à aucune entrée de `options`, et les questions `OPEN` (sans options), **ne sont pas convertibles automatiquement**. | ✔️ **Décidé** : conversion de tout le convertible + **rapport des questions non convertibles** à reprendre à la main. |
| **R3 — Réponses en texte libre** | 🔴 **élevée** | `evaluations_answer.response` (texte) → M2M `propositions`. Les réponses libres déjà saisies **ne peuvent pas être rattachées** à des propositions. | ✔️ **Décidé** : conserver `response` en champ d'archive. |
| **R4 — Fusion `Training` + `Internship`** | 🟠 **moyenne** | Un `Internship` sans `training` perd son intitulé ; un `Training` sans `Internship` n'a aucun agent et deviendrait une `Formation` orpheline. | Migration avec règle de rattachement explicite + liste des orphelins. |
| **R5 — Signatures ARCEP** | 🟠 **moyenne** | `arcep_signature` (N lignes par carnet) → 3 champs sur `CarnetARCEP`. **Seule la dernière signature survit** ; l'historique est perdu. | Archiver la table avant migration. |
| **R6 — `unite` rendue obligatoire** | 🟠 **moyenne** | Les `AgentProfile` dont `unit` est `NULL` **bloqueront la migration** (RG13). | Recenser les agents sans unité et leur en affecter une avant migration. |
| **R7 — Statut de parcours supprimé** | 🟠 **moyenne** | `AgentProfile.status` saisi à la main peut **diverger** de l'étape déduite des données. | Produire un rapport de divergence avant suppression du champ. |
| **R8 — Note unique dédoublée** | 🟡 **faible** | `ExamSession.score` → `noteProvisoire` + `noteFinale`. | Recopier dans les deux champs pour les copies déjà validées ; dans `noteProvisoire` seul sinon. |
| **R9 — Mentorats sans note** | 🟡 **faible** | `Mentorat.note` et `reussi` sont nouveaux : **aucun mentorat existant n'en aura**. | Laisser à `NULL` et prévoir une ressaisie, ou accepter l'historique incomplet. |
| **R10 — Unicité RG18 rétroactive** | 🟡 **faible** | Rendre `(evaluation, agent)` unique **échouera** si des doublons existent déjà en base. | Détecter et arbitrer les doublons avant la migration. |
| **R11 — Format de matricule** | 🟡 **faible** | Si les vrais matricules QIP ne suivent pas `ASE-YYYY-NNNN`, toute sauvegarde d'utilisateur échouera. | Voir Question 2 (§2). |
| **R12 — Bascule JWT → session** | 🟡 **faible** | Tous les utilisateurs connectés sont **déconnectés** ; les jetons en `localStorage` deviennent inertes. La table `token_blacklist` de SimpleJWT devient inutile. | Purger `localStorage` au premier chargement de la nouvelle version ; décider si les tables de jetons sont supprimées ou laissées en place. |

**Recommandation préalable au lot 1** : `pg_dump` de la base PostgreSQL **et** copie de `db.sqlite3`, avant toute migration. R1, R2 et R3 sont irréversibles.

---

## 7. Ce qui reste à aligner

### 7.1 Alignements d'architecture (imposés par la spécification révisée)

| # | Point | Existant | Cible |
|---|---|---|---|
| **A1** | **Authentification** | JWT SimpleJWT, jetons `access`/`refresh` en `localStorage`, intercepteur axios `Authorization: Bearer`, rafraîchissement automatique sur 401, blacklist à la déconnexion | **Session Django + jeton CSRF.** `DEFAULT_AUTHENTICATION_CLASSES` → `SessionAuthentication` ; `/auth/login/` appelle `django.contrib.auth.login()` ; `src/api/client.ts` envoie `withCredentials: true` et l'en-tête `X-CSRFToken`. Les intercepteurs de rafraîchissement disparaissent. |
| **A2** | **Même origine** | `CORS_ALLOW_ALL_ORIGINS = True` en développement ; `VITE_API_BASE_URL` vers `http://127.0.0.1:8000` (port distinct de Vite) | React et API **sur la même origine** : proxy `/api/` dans `vite.config.ts` en développement ; en exploitation, Nginx sert le build et transmet `/api/` à Gunicorn. `django-cors-headers` devient inutile. **C'est aussi un prérequis technique de A1** : le cookie de session et le jeton CSRF ne traversent pas proprement deux origines. |
| **A3** | **Dossier du front-end** | `asecna_frontend/` | `frontend/` |
| **A4** | **Une page par écran** | 11 pages pour 18 cas (`EvaluationsPage` en porte 4, `TrainingPage` 3) | Une page React par ligne de vie « boundary », plus les 8 pages absentes (§4) |
| **A5** | **Déploiement** | serveur Vite + `runserver`, deux origines | Nginx (fichiers React compilés + proxy `/api/`) devant Gunicorn ; le diagramme de déploiement D2 est à refaire sur ce modèle |

### 7.2 Écarts de modèle (décidés, à exécuter)

**Correction automatique vs correction manuelle.** La spécification décrit `Copie.corrigerAutomatiquement()` produisant une `noteProvisoire` que l'évaluateur vérifie et ajuste avant validation (D6, D34). Cela suppose des `Proposition` avec un indicateur `estCorrecte`. L'existant fait corriger **chaque réponse à la main** (`Answer.apply_correction`), avec des réponses en texte libre. → Créer `Proposition`, remplacer `Answer.response` par un M2M, écrire `corrigerAutomatiquement()`. Les questions de type `OPEN` deviennent incompatibles. Traitement des données : R2 et R3, déjà tranchés.

**Période d'essai : 2 lignes vs 1 ligne.** Même règle métier, modélisation incompatible, migration de données obligatoire (R1).

---

## 8. Plan de restructuration proposé (lots 1 à 7)

### Lot préparatoire (avant le lot 1)

1. `pg_dump` + copie de `db.sqlite3` et des fixtures.
2. Vos réponses aux **Questions 1 à 3** (§2) et aux **arbitrages restants** du §5 (lignes 4, 7, 8, 9, 10).
3. Fourniture du dossier `diagrammes/` : **il est absent du projet** et le prompt principal en fait une partie de la spécification. Les 37 diagrammes figurent dans le dossier PDF, mais j'aurai besoin des images pour coder les écrans.
4. Choix de la bibliothèque PDF (ReportLab ou WeasyPrint).

### Lot 1 — Socle et comptes (UC1 à UC5)

**Back-end**
- Réorganiser 11 applications en 6 : `comptes`, `parcours`, `evaluations`, `cours`, `documents`, `carnet` ; mettre `apps.agents` de côté, supprimer `apps.workflows`.
- Renommer `accounts.User` → `comptes.Utilisateur` ; remonter `unite` et `dateRecrutement` sur l'utilisateur ; rendre `unite` non nulle (R6).
- Créer la table `Role` et le M2M ; conserver `UserRole` comme table intermédiaire.
- Renommer `LoginHistory` → `JournalConnexion` ; vérifier que RG12 fonctionne toujours après la bascule en session.
- **Remplacer JWT par la session Django + CSRF** (A1) ; API de connexion/déconnexion avec refus d'un compte désactivé.
- Renommer la permission DRF en `role_requis` et l'appliquer à **chaque** vue API (ENF2).
- Corriger `TIME_ZONE` → `Africa/Ouagadougou`.
- Supprimer le squelette mort de `config/` et `qualification_maintenance.py` ; retirer `django-cors-headers` (après accord).
- Commande de données de démonstration (une unité, un utilisateur par rôle, un utilisateur avec deux rôles).

**Front-end**
- Renommer `asecna_frontend/` → `frontend/` (A3) ; configurer le proxy `/api/` et servir sur la même origine (A2).
- Réécrire `src/api/client.ts` : `withCredentials`, `X-CSRFToken`, suppression des intercepteurs JWT.
- Réécrire `src/store/AuthContext.tsx` : plus de jetons, session restaurée via `/auth/me/`.
- Page de connexion, tableau de bord par rôle, écrans UC2 à UC5 (dont **UC5, absent**).

**Tests** : RG12, RG13, RG15, RG22, ENF2 — au niveau de l'API.

### Lot 2 — Parcours de l'agent (UC6 à UC11, UC26)

- `PeriodeEssai` : migration 2 lignes → 1 ligne (R1), `renouveler()`, `contratRompu`, calcul de `dateFin` (RG1, RG2, RG7).
- `Mentorat` : ajouter `note`, `reussi`, `calculerResultat()` ; contrôle RG8 à l'affectation ; RG19 déjà en place.
- `Formation` : fusionner `Training` + `Internship` (R4), réaligner `TypeFormation`.
- Créer `Qualification` avec `calculerEcheanceMaintien()` (RG20) et `listerParUnite()` ; alerte à 3 mois.
- Créer `PieceDossier` + validateur de 5 Mo (RG24).
- Pages UC6 à UC11 et UC26 selon DS02 à DS06 et DS14 (UC8 et UC9 séparées ; UC11 et UC26 à créer).
- **Tests** : RG1, RG2, RG3, RG7, RG8, RG19, RG20, RG24.

### Lot 3 — Banque de questions et génération (UC13, UC14)

- `Question` : ajouter `version`, versionnement à la modification (RG11).
- Créer `Proposition` + migration du JSON (R2) et rapport des questions non convertibles.
- `Evaluation` : ajouter `type`, `nombreQuestions`, `estOuverte()`, `aDejaCompose()`.
- `Question.selectionner()` : tirage sans remise, erreur si banque insuffisante (RG21), trois parties pour l'essai (RG4).
- Pages UC13 et UC14 selon DS07 et DS08 (UC14 à créer).
- **Tests** : RG4, RG11, RG21.

### Lot 4 — Composition et correction (UC15 à UC18)

- `Copie` : `noteProvisoire` / `noteFinale` (R8), 3 statuts, unicité inconditionnelle (RG18, R10) ; sérialiseur masquant `noteFinale` hors statut `validee` (RG16).
- `corrigerAutomatiquement()` ; `Reponse` en M2M `Proposition`, `response` conservé en archive (R3).
- Créer `AvisCorrection`.
- Page de composition : compte à rebours, sauvegarde périodique via l'API, soumission automatique à l'heure de fin (RG23).
- Constante de seuil unique à 70 (RG5).
- Pages UC15 à UC18 selon DS09, DS10, DS11 (UC17 à créer).
- **Tests** : RG5, RG15, RG16, RG18, RG23, ENF4.

### Lot 5 — Cours (UC19, UC20)

- Sortir `Cours` de `training` vers l'application `cours` ; ajouter `theme` ; supprimer la FK vers `Formation`.
- Validateur de 5 Mo (RG24) ; dépôt (DS18) et consultation par thème, en pages distinctes de UC10.
- **Tests** : RG24, ENF2.

### Lot 6 — Documents (UC21, UC22, UC25)

- `Report` → `Document` : ajouter `bordereauEnvoi`, `motifRejet`, les FK vers `PeriodeEssai` / `Mentorat` / `Formation` ; déplacer `valider()` / `rejeter()` des vues vers le modèle.
- Installer la bibliothèque PDF ; `produireFichier()` pour les trois types **selon les canevas de l'unité QIP** — ⚠️ **ces canevas ne sont pas encore fournis** (§10 du dossier) : à demander avant ce lot, sinon j'inventerai une mise en page.
- Vue API de téléchargement contrôlée (RG17), fichiers servis uniquement après contrôle d'accès ; espace de signature (EF27).
- Pages UC21, UC22, UC25 selon DS12 et DS13.
- **Tests** : RG6, RG17.

### Lot 7 — Carnet ARCEP, finitions, mise en service (UC23, UC24, ENF)

- `CarnetARCEP` : ajouter `valide`, `dateValidation`, `chefUnite` ; `ajouterElement()` remettant `valide` à faux (RG10) ; migration des signatures (R5).
- `ElementCarnet` : ajouter `nature`.
- Pages UC23 et UC24 selon DS15 et DS16 ; téléchargement du carnet validé.
- Production : `DEBUG = False`, `ALLOWED_HOSTS` réseau local (ENF7), build React servi par Nginx devant Gunicorn (A5), script `pg_dump` planifié (ENF8), README complet.
- Mesure des temps de réponse avec 100 utilisateurs de démonstration (ENF5).
- **Tests** : RG10, ENF5, ENF7, ENF8.

---

## 9. Ce que j'attends de vous avant le lot 1

| # | Point | Référence |
|---|---|---|
| ~~1~~ | ~~**Question 1** : `identifiant` distinct du `matricule` ?~~ — **tranchée** : `prenom.nom` | §0 |
| ~~2~~ | ~~**Question 2** : format réel des matricules QIP ?~~ — **tranchée** : le format `ASE-YYYY-NNNN` est **conservé tel quel** | §2 |
| ~~3~~ | ~~**Question 3** : `AgentProfile.status` remplacé par une propriété calculée ?~~ — **fait au lot 2** : l'étape est déduite par `parcours.services.etape_parcours` (RG14) ; l'ancienne valeur est archivée dans `ProfilAgent.statutArchive` | §2 |
| ~~4~~ | ~~**Rôle « Approbateur »** : concret ou abstrait ?~~ — **tranchée au lot 1** : rôle **abstrait**, exprimé par `role_requis(*ROLES_APPROBATEUR)`, jamais stocké | §2 |
| 5 | **`parcours.Specialite`** : conservée (aucune suppression sans votre accord), mais **hors diagramme de classes** — à trancher | §5 ligne 4 |
| ~~6~~ | ~~**`Question.points`** : barème par question ?~~ — **conservé** : barème par question, valeur par défaut uniforme | §5 ligne 7 |
| ~~7~~ | ~~**Seuil EAMAC** : 70 ou 80 ?~~ — **tranchée au lot 2** : seuil unique **70/100** (RG5), dans `core/constantes.py` | §5 ligne 8 |
| 8 | **Documentation OpenAPI** conservée (`/api/docs/`) ; **`django-cors-headers`** devenu inutile (même origine) — retrait à confirmer | §5 lignes 9 et 10 |
| 9 | **Dossier `diagrammes/`** à copier à la racine du projet | §8 |
| **10** | **Canevas PDF** du rapport d'essai, du bordereau, du rapport de mentorat et du carnet — **toujours attendus**. La mise en page actuelle est **provisoire** (`core/pdf.py`, `apps/documents/canevas.py`, `apps/carnet/canevas.py`) | §8, lots 6 et 7 |
| ~~11~~ | ~~**Sauvegarde** `pg_dump` effectuée~~ — **faite** avant chaque lot (`asecna_backend/sauvegardes/`), et désormais **planifiable** par `scripts/sauvegarder.ps1` (ENF8) | §6 |

---

*Fin du rapport d'audit — lot 0. Aucune modification n'avait été apportée au code à sa rédaction.*

---

## 10. Journal d'exécution des lots

Les sept lots ont été exécutés et validés l'un après l'autre. Ce journal
récapitule ce qui a été fait, et surtout **les écarts** à la spécification —
ce sont eux qui méritent votre relecture.

| Lot | Portée | Tests | État |
|---|---|---|---|
| 1 | Socle, `comptes` (UC1–UC5), six applications, session + CSRF | 39 | terminé |
| 2 | Parcours de l'agent (UC6–UC12, UC26) | 56 | terminé |
| 3 | Banque de questions, génération (UC13, UC14) | 44 | terminé |
| 4 | Composition et correction (UC15–UC18) | 37 | terminé |
| 5 | Cours (UC19, UC20) | 13 | terminé |
| 6 | Documents (UC21, UC22, UC25) | 25 | terminé |
| 7 | Carnet ARCEP (UC23, UC24), exploitation, ENF | 40 + 14 | terminé |

### 10.1 Écarts assumés, à valider

| # | Écart | Pourquoi | Où |
|---|---|---|---|
| E1 | **Mise en page des PDF reprise des usages administratifs** | Les canevas officiels de l'unité QIP n'ont pas été fournis. Le dossier prévient : « sinon il inventera une mise en page ». Elle n'est plus inventée : elle suit les conventions de la rédaction administrative (§10.10). L'écart subsiste tant que les canevas de l'unité ne sont pas communiqués. | `core/pdf.py`, `apps/documents/canevas.py`, `apps/carnet/canevas.py` |
| E2 | **`StatutCopie.EN_COURS`**, 4ᵉ valeur | La conception ne nomme que `soumise`, `corrigee`, `validee`, mais RG23 exige une sauvegarde périodique **avant** la soumission : il faut un état pour la copie en cours. | `apps/evaluations/models.py` |
| E3 | **Reprise du lot 1 par export/réimport** | Le changement d'`AUTH_USER_MODEL` et le déplacement de 17 modèles ne s'expriment pas par une migration automatique sans détruire les tables. Écart de **technique**, pas de modèle : les données sont intégralement conservées. | `transferer_donnees.py` |
| E4 | **Refus de deux questions actives au même énoncé** | Garde-fou ajouté après une anomalie constatée au lot 3 ; la spécification ne l'exige pas. Les versions inactives (RG11) en sont exemptées. | `apps/evaluations/serializers.py` |
| E5 | **Le chef d'unité voit les agents de son unité** | La spécification dit « les agents de son unité » ; la version initiale ne montrait que sa propre fiche. Corrigé, les écritures restant réservées à l'administrateur. | `apps/comptes/views.py` |
| E6 | **Champs hors conception conservés** | Rien n'est supprimé sans votre accord : `ProfilAgent`, `Specialite`, `Cours.contenu/ordre/publie`, `CarnetARCEP.actif`, `ElementCarnet.dureeHeures`, les archives `archiveOrigine` et `archiveSignatures`. | plusieurs modèles |
| E7 | **`core/pdf.py` ajouté** | `carnet` ne doit pas dépendre de `documents` (diagramme de paquetages) : les briques de présentation communes sont donc dans la couche technique `core`. | `core/pdf.py` |

### 10.2 Données reprises, lot par lot

Aucune donnée n'a été perdue. Ce qui ne se convertissait pas a été **archivé**,
jamais effacé :

| Lot | Reprise |
|---|---|
| 1 | 310 objets réinjectés sous les nouveaux modèles, mots de passe et clés primaires préservés |
| 2 | 7 périodes d'essai → 5 (deux renouvellements fusionnés dans `nombreRenouvellements`), 22 formations, 5 qualifications |
| 3 | 20 propositions reconstituées à partir des anciennes réponses ; texte brut non convertible archivé |
| 4 | 6 copies converties, réponses rapprochées des propositions |
| 5 | `Training` supprimé une fois `cours` détaché ; chaque cours a reçu un **thème** |
| 6 | 6 documents rattachés à leur source ; 2 « bilans périodiques » (type absent de la conception) requalifiés en bordereaux d'envoi ; contenu rédigé archivé dans `archiveOrigine` |
| 7 | 13 carnets, 40 éléments ; les 8 signatures périodiques (risque R5) archivées dans `archiveSignatures`. 4 carnets repassent « non validé » : des activités avaient été consignées **après** le dernier visa — c'est exactement RG10 |

### 10.3 Exigences non fonctionnelles

| Exigence | État |
|---|---|
| ENF2 — contrôle d'accès par rôle sur chaque vue | vérifié : aucune route d'API ne répond sans session |
| ENF4 — paramètres sensibles dans `.env` | vérifié par test |
| ENF5 — temps de réponse | mesuré avec 101 comptes : **157 ms** au pire (liste des comptes), seuil retenu 2 000 ms |
| ENF6 — journalisation | fichier tournant, 5 Mo × 5 |
| ENF7 — serveur local, non publié | `DEBUG=False`, `ALLOWED_HOSTS` restreint, en-têtes durcis |
| ENF8 — sauvegarde planifiée | `scripts/sauvegarder.ps1` et `.sh`, planification documentée |
| ENF9 — aucune unité écrite en dur | vérifié : l'unité QIP n'existe que dans le jeu de démonstration |

### 10.5 Habillage de l'interface (après les sept lots)

Le langage visuel a été repris de la branche `modification`, où il avait été
adapté de **TailAdmin React** (MIT). Ce qui a changé :

| Point | Avant | Après |
|---|---|---|
| Couleurs | indigo arbitraire | **relevées sur le logo** : marine `#203070`, ciel `#40A0E0`, or `#F0D020`, kaki `#908040` |
| Contrastes | non vérifiés | chaque nuance 600 à 4,5:1 minimum (WCAG AA) |
| Barre latérale | sombre, plate | claire, groupée par rubrique, logo de l'ASECNA |
| En-têtes d'écran | chacun le sien | `PageHeader` partagé : titre, icône, sous-titre, fil d'Ariane |
| Recherche | absente | champ d'en-tête, branché sur la recherche d'agents, raccourci `/` |
| Mode sombre | absent | à bascule, les 463 gris figés des pages rebranchés sur les jetons |
| Police | système | Outfit **embarquée** (47 Ko), pas d'appel à Google Fonts (ENF7) |
| Impression | aucune règle | feuille A4, le document seul, toujours en clair |

**Un défaut corrigé au passage.** Quatre blocs du tableau de bord menaient à
des routes React inexistantes (`/mon-parcours`, `/mentorats`, `/evaluations`,
`/unite`) : le clic tombait sur la page « introuvable ». Les chemins sont
servis par le back-end, les routes déclarées par le front : rien ne reliait
les deux. `tests/test_api_contract.py` relit désormais `App.tsx` et vérifie
la correspondance.

### 10.6 Téléchargements, jeu de démonstration, couleurs (7 décembre 2026)

Trois points demandés après la revue des écrans.

**1. Les quatre documents sont téléchargeables.**

| Document | Route | Règle appliquée | État |
|---|---|---|---|
| Carnet ARCEP | `GET /carnet/carnets/{id}/telecharger/` | carnet validé seulement (UC24) | existait |
| Rapport de fin d'essai | `GET /documents/{id}/telecharger/` | RG17 | existait |
| Rapport de fin de mentorat | `GET /documents/{id}/telecharger/` | RG17 | existait |
| **Copie corrigée** | `GET /evaluations/copies/{id}/telecharger/` | **RG16** — copie validée seulement | **ajouté** |
| **Support de cours** | `GET /cours/{id}/telecharger/` | brouillon réservé à son instructeur | **ajouté** |

Les deux premiers existaient déjà côté serveur **et** côté écran : ce qui
manquait, c'était un jeu de données qui le démontre (point 2). Les deux
derniers manquaient.

La copie corrigée est éditée **à la demande** par `apps/evaluations/canevas.py`,
sur le modèle du carnet : rien n'est stocké, et l'aperçu de l'écran de
correction et le PDF imprimé viennent tous deux de `getDetails()`.

Le support de cours était jusqu'ici ouvert par un lien direct vers
`MEDIA_URL` — un chemin qui **n'est pas exposé en exploitation** (`config/urls.py`
ne le sert que si `DEBUG`). Le bouton n'aurait donc rien ouvert hors
développement, et il contredisait « fichiers déposés servis uniquement après
contrôle d'accès » (§7 du dossier). Le champ `fichier` reste dans le
sérialiseur — rien n'est supprimé sans votre accord — mais l'écran ne s'en
sert plus.

**2. Le jeu de démonstration couvre tous les chemins.**

`manage.py donnees_demo` place désormais, pour chaque fonctionnalité, **un
objet qui la démontre et un objet qui démontre le refus** : deux documents
validés et deux refusés (en attente, rejeté), une copie validée et une copie
à valider, des supports avec fichier dont un brouillon, des pièces de dossier.
Un neuvième compte (`hamadou.diallo`) porte le mentorat terminé et noté, source
du rapport de fin de mentorat — celui d'Aminata SANKARA reste « en cours »
pour l'écran UC12, et un mentorat en cours ne peut pas être clôturé par un
rapport.

Deux corrections au passage :

- **le défaut qui rendait RG17 indémontrable** : les documents validés repris
  au lot 6 n'avaient pas de fichier (le statut avait été transféré, pas le
  PDF). Le bouton s'affichait, puis le serveur répondait « fichier
  introuvable ». La commande engendre le PDF manquant **sans toucher au
  statut ni à la décision déjà enregistrée** (ENF3) ;
- **chaque étape est devenue idempotente** : elles ne dépendent plus de la
  création des comptes. Auparavant, une seconde exécution ne faisait rien, ce
  qui empêchait de compléter un jeu partiel après un essai manuel.

`tests/test_donnees_demo.py` (13 tests) vérifie le jeu **lui-même** : aucun
document validé sans fichier, les quatre états représentés, et chaque
téléchargement essayé de bout en bout. C'est la seule façon d'empêcher ce
défaut de revenir : la règle, elle, était correctement codée.

**3. L'or et le bleu du logo passent au premier plan.**

Le relevé du logo (10.5) donnait quatre teintes, mais le marine portait tout :
l'or et le ciel ne servaient qu'aux états d'alerte et d'information, et
l'écran se lisait bleu nuit.

| Élément | Avant | Après |
|---|---|---|
| Filet sous la barre du haut | aucun | **or**, sur toute la largeur |
| Bandeau du logo (barre latérale) | trait gris | **or** |
| Entrée de menu active | fond légèrement plus clair | fond clair **+ repère d'or de 3 px**, tuile d'icône en or |
| Tuiles d'icône (menu, en-têtes, métriques) | gris bleuté, icône marine | **ciel**, icône ciel 600 — 4,8:1 |
| Pastilles et bandeaux « information » | marine, presque noir | **ciel** — 7,3:1 |
| Boutons d'accompagnement (`.btn-accent`) | n'existaient pas | **or**, texte marine — 8,0:1 |
| Bannière de la fiche profil | dégradé marine → ciel | même dégradé, **bordure d'or** |
| Cartes d'indicateur du tableau de bord | liseré marine | liseré **ciel** ou or selon le rôle |

Le marine reste la couleur de l'action principale (`.btn-primary`) et du texte
fort : c'est ce qui laisse les deux autres se voir.

Trois défauts corrigés en chemin, tous dans le code touché :

- **`.btn-warning` était en deçà de AA** : blanc sur l'or assombri donnait
  3,2:1. Il porte maintenant du marine sur l'or franc : 8,0:1.
- **Les pastilles et bandeaux étaient illisibles en mode sombre** : ils
  gardaient le texte foncé du mode clair (nuance 700) sur un fond sombre.
  Chaque famille reçoit sa nuance claire, vérifiée de 7,1:1 à 11,3:1.
- **La propriété `teinte` de `StatBox` était sans effet** : le composant
  posait `--small-box-tint`, que la feuille de style ne lit pas (elle lit
  `--teinte-metrique`), et nommait des familles inexistantes (`success`,
  `warning`, `info` au lieu de `succes`, `attente`, `ciel`). Toutes les cartes
  portaient donc le liseré marine par défaut.

### 10.7 Revue visuelle pilotée des écrans (7 décembre 2026)

Chrome a été piloté en CDP (protocole de débogage, sans dépendance ajoutée)
sur la base `asecna_qip` : **67 captures** couvrant les 29 écrans, chaque
écran étant vu par le rôle qui le possède, en clair et en sombre.

**Résultat d'ensemble.** Aucune erreur de console, aucune réponse HTTP ≥ 400
inattendue, aucun écran vide. Les deux 403 relevés sont des refus voulus :
`/comptes/moi/` avant connexion, et l'ouverture d'une évaluation déjà
composée (RG18).

**Neuf défauts trouvés et corrigés.**

| # | Écran | Défaut | Correction |
|---|---|---|---|
| 1 | tous, administrateur | Huit entrées de **son propre menu** menaient à « Accès refusé » : `RouteProtegee` ignorait l'exception que le menu et le serveur (`role_requis(..., autoriser_administrateur=True)`) lui accordent déjà | exception d'administrateur dans `RouteProtegee` (`App.tsx`) |
| 2 | tous, mode sombre | `.btn-primary` : texte blanc sur `#8599cf`, **2,6:1** | texte marine `#0c112a`, **7,2:1** |
| 3 | tous, mode sombre | liens et icônes `text-asecna-600/700` (« Ouvrir », « Régénérer », icônes de carte) : **1,4:1**, illisibles | ciel `#8fcdf2`, **7,4:1** |
| 4 | tous, mode sombre | « Validé » et « Rejeté » se lisaient tous deux **blancs** : la couleur ne distinguait plus les états | nuances 300 : vert **9,1:1**, rouge **7,1:1** |
| 5 | Réglages, mode sombre | le mode **choisi** gardait un fond clair sous un texte clair | la teinte suit le thème |
| 6 | Documents à valider | titre de section en `text-asecna-900` : invisible sur fond sombre | suit `--text-strong` |
| 7 | Mes évaluations | « Composer » proposé sur une évaluation **déjà rendue** : l'agent tombait sur un écran de refus (RG18) | mention « Déjà composée (RG18) » |
| 8 | Mes pièces, Cours | tout fichier de moins de 5 Ko s'affichait « 0.00 Mo » | `utils/fichiers.ts` : « 1,9 Ko », « 2,35 Mo » |
| 9 | Journal des connexions | « 61 enregistrement s » | pluriel recollé |

Les corrections 2 à 4 et 6 tenaient à la même cause : une règle écrite dans
`@layer components` ne passe **jamais** devant une classe utilitaire de
Tailwind, qui vit dans `@layer utilities`, quelle que soit sa spécificité.
Les reprises de contraste sont donc regroupées **hors couche**, en fin de
`index.css`, avec ce rappel en commentaire.

**Deux points de cohérence, dans le prolongement de « l'or et le bleu ».**

- **Le téléchargement est partout en or.** Il se présentait de trois façons :
  bouton or (copie, cours), bouton marine (carnet, mes documents) et simple
  lien souligné (production de documents). Les sept boutons portent
  maintenant `btn-accent` et l'icône de téléchargement. Le marine reste à
  l'action principale du formulaire (Enregistrer, Valider, Produire).
- **Le chef d'unité n'est plus en rouge.** Ses trois tuiles d'indicateurs
  portaient le liseré du refus : « Agents de mon unité : 9 » se lisait comme
  une alerte. Elles passent à l'or, couleur du rôle qui vise et valide.

**Jeu de démonstration.** L'écran de composition (UC15, DS09) n'était plus
atteignable : les trois agents avaient composé l'unique évaluation ouverte, et
RG18 interdit de recomposer. Le semis laisse désormais **Aminata SANKARA
(0008) sans copie** — la copie corrigée en attente de validation est portée
par Fatoumata (0002) — et la copie semée en double sur Aminata a été retirée
de la base active. Les 310 tests passent.

**Ce que la revue avait laissé ouvert** a été repris dans la foulée : voir
§10.8. Seul subsiste le fait que les écrans de liste affichent les comptes
repris de l'ancienne base — question de données, pas de code (§10.4).

### 10.8 Reprise des défauts restants (7 décembre 2026)

Deuxième passe, après la revue du §10.7. Les six points laissés ouverts, plus
les défauts ponctuels inventoriés depuis le 3 décembre. Vérification : 311
tests au vert, `tsc` et `eslint` sans régression, build de production propre,
et 38 captures pilotées en clair et en sombre.

**1. Le tableau de bord n'avait qu'une carte.** Un agent y lisait son rôle et
rien d'autre. Chaque rôle reçoit maintenant ses indicateurs, **demandés par le
navigateur** : la figure D1 interdit à `comptes` de dépendre d'une autre
application, le serveur ne peut donc pas les calculer. Un refus (403) reste
sans effet — la tuile n'apparaît pas. Les règles sont celles des écrans
correspondants : RG23 puis RG18 pour « à composer », RG16 pour les notes,
RG17 pour les téléchargements, RG10 pour les carnets à viser (seuls ceux qui
portent au moins une activité). Chaque indicateur a de plus **sa propre
icône** : les trois cartes partageaient la même, et répétaient le libellé du
rôle, qui ne s'affiche plus que si l'agent en cumule plusieurs (RG22).

**2. « Mes documents » montrait à l'administrateur les documents de tous.** Le
titre devient « Documents », dans l'écran comme dans le menu, dès que le rôle
voit au-delà de son propre dossier (RG15), et le sous-titre le dit.

**3. La liste du visa incluait les comptes sans carnet.** UC23 — le carnet est
tenu **par l'agent** : `get_queryset` ne retient plus que les comptes qui
portent ce rôle. L'administrateur et le chef d'unité, qui s'y affichaient à
« 0 activité », en sortent.

**4. La page 404 était le seul écran sans barre latérale.** La route passe
**dans** la mise en page ; la carte ne prend plus toute la hauteur. Sans
session, `RouteProtegee` mène d'abord à la connexion.

**5. Les nombres étaient en anglais.** « 85.00 », « 66.67 », « 7.5 h » :
`utils/nombres.ts` rend « 85 », « 66,67 », « 7,5 h » sur dix écrans. Les
champs de saisie gardent la forme brute, sans quoi `<input type="number">`
refuserait la virgule.

**6. Le message d'une fiche inexistante était en anglais.** Ouvrir
`/comptes/utilisateurs/999999` affichait « No Utilisateur matches the given
query. » — la phrase non traduite de `get_object_or_404`, qui nommait de plus
la classe Python du modèle. Le gestionnaire d'exceptions rend « Ressource
introuvable. » pour tout `Http404`, en laissant passer un message posé à la
main dans une vue. Verrouillé par `TestMessagesDErreur`.

**7. La rubrique ADMINISTRATION tombait sous la ligne de flottaison.** Depuis
que l'administrateur voit tous les écrans, son menu compte dix-neuf entrées.
Sa rubrique propre remonte juste après « Général ».

**8. Les boutons et les couleurs sont rentrés dans la charte.** Vingt-quatre
attributs `className` empilaient des utilitaires qui redéfinissaient `.btn`
(`text-white px-4 py-2 text-sm font-medium disabled:bg-slate-300`) ; trois
boutons portaient des verts et des rouges bruts de Tailwind, dont les deux de
la fiche utilisateur. Toutes les teintes de l'application passent désormais
par les jetons de la palette, les pastilles d'état par `.badge-*` et les
encarts d'avertissement par `.alerte-*`.

**9. Quatre reprises de contraste en mode sombre**, toutes mesurées au
navigateur plutôt qu'à l'œil :

| Élément | Avant | Après |
|---|---|---|
| `.btn-success` (Viser, Valider) | blanc sur #2dd4bf — **1,8:1** | marine 950 — 10,2:1 |
| `.btn-danger` (Rejeter, Désactiver) | blanc sur #f87171 — **2,7:1** | marine 950 — 6,9:1 |
| `text-refus-700` posé sur la page | #b91c1c — **3,0:1** | nuance 300 — 7,1:1 |
| ligne choisie d'une liste de visa | `bg-asecna-50`, texte clair sur fond clair | teinte du thème + filet |

La nuance 700 reste foncée **lorsqu'elle est posée sur sa propre teinte
claire** (tuiles d'icône, bandeau d'une fenêtre modale) : le fond y reste
clair dans les deux modes. Deux classes passent devant une seule.

**10. Défauts de présentation ponctuels.** Les champs fichier prennent
`form-control` et le bouton natif du sélecteur est habillé ; les filtres des
Corrections et des Formations, posés seuls dans un `<div>`, prenaient toute
la largeur (`.form-control` est en `width: 100%`) et reprennent la barre des
autres écrans de liste ; huit états vides flottaient hors carte (`encadre`) ;
la ligne de dépôt s'aligne enfin, la mention RG24 étant sortie de la grille ;
la colonne « H » du carnet devient « Durée ».

**11. L'aperçu d'un document ne montrait pas ce que le PDF imprime.** Il
parcourait tout `getInformations()` : noms techniques des champs
(`nomComplet`, `dateRecrutement`) et données qui n'ont rien à faire sur un
document officiel — identifiant interne, état du compte, liste des rôles. Il
reprend les quatre lignes libellées du canevas. Les dates y sortaient par
ailleurs en ISO (« 2025-12-02 ») : `core/pdf.ligne()` les met au format
français, ce qui corrige **l'écran et le PDF d'un coup**, pour les quatre
types de document.

**12. Une incohérence du jeu de démonstration.** Le stage qualifiant d'Aminata
SANKARA se terminait dix mois **avant** de commencer : le bordereau d'envoi
affichait la plage à l'envers. Tout se place maintenant avant la date
d'obtention, elle-même calculée pour que le maintien soit en alerte (RG20).

### 10.9 Banque de mille questions et évaluations de cent (7 décembre 2026)

Demande de l'unité : **les évaluations portent cent questions, et la banque en
compte au moins mille**, sur l'informatique, les équipements informatiques de
l'aviation, la maintenance des radios, les généralités ASECNA et les unités du
MIRE.

**La banque : 1 012 questions engendrées, 1 018 actives en base.** Elle vit
dans `apps/evaluations/banque_demo/`, un module par partie de RG4. Écrire mille
questions à la main aurait donné un fichier illisible et invérifiable ; chaque
module tient donc des **référentiels** — faits réels du métier : bandes de
l'Annexe 10 de l'OACI, ports de l'IANA, couches du modèle OSI, codes de réponse
HTTP, instruments de mesure et de météorologie, balisage lumineux, unités du
service MIRE, règles de gestion RG1 à RG24, cas d'utilisation UC1 à UC26 — et
des **moules** qui en tirent les énoncés dans les deux sens. Trois propriétés
sont tenues par construction, et verrouillées par
`apps/evaluations/tests_banque_demo.py` :

- **les distracteurs viennent du même référentiel que la bonne réponse**, ce
  qui les rend plausibles — un QCM dont la bonne réponse est la seule à être
  formulée sérieusement ne mesure rien ;
- **le tirage est déterministe** : même contenu, même ordre, mêmes propositions
  au même rang d'un semis à l'autre, sans quoi une capture du mémoire ne serait
  pas reproductible ;
- **aucun énoncé n'est répété**, et chaque question a exactement une bonne
  réponse parmi au moins deux propositions distinctes.

**Les faits institutionnels ont été vérifiés** auprès de sources publiques
(conventions constitutives, documents de l'OACI) : création par la convention
de Saint-Louis du 12 décembre 1959, convention de Dakar du 25 octobre 1974,
siège à Dakar, dix-huit États membres dont la France, six FIR, environ
16,1 millions de km², trois écoles — EAMAC à Niamey, ERSI à Douala, ERNAM à
Dakar. **La liste nominative des dix-sept États africains n'ayant pas pu être
vérifiée en entier**, seuls les onze membres confirmés par les sources
donnent lieu à un énoncé.

**Un test de langue, et ce qu'il a trouvé.** Des énoncés assemblés par des
moules produisent des fautes d'accord que la relecture ne voit pas à cette
échelle : « de le routeur », « Lorsque une liaison », « la propriété
d'cohérence », « Le mtbf » (`str.capitalize()` abaisse les sigles). Le test
`TestLangue` balaie les mille énoncés et leurs trois mille propositions ; il a
relevé 158 textes fautifs au premier passage, puis 17 après une première
correction. Les contractions sont désormais tenues par des fonctions
(`de_`, `du`, `au`, `que`, `lorsque`, `majuscule`) plutôt que par l'attention
du rédacteur.

**L'évaluation : cent questions, 34 / 33 / 33.** Le dossier ne fixe aucun
nombre — RG4 n'impose que la couverture des trois parties, RG21 que le tirage
soit sans remise. Cent est donc un **format retenu par l'unité**, et non une
règle de gestion : il est porté par `QUESTIONS_PAR_EVALUATION` des deux côtés
et reste modifiable à chaque tirage.

**Quatre défauts que le passage à cette échelle a révélés :**

| Défaut | Pourquoi il ne se voyait pas avant |
|---|---|
| **Quatre listes tronquées en silence** — banque (1 018), journal (151), comptes (32), formations (25) | L'API pagine par vingt et renvoie `count` ; les écrans ne lisaient que `results`. Tant qu'aucune liste ne dépassait vingt lignes, rien ne manquait à l'écran. |
| **Les cent questions sortaient en trois blocs non annoncés** | `selectionner()` mélange le tirage, mais la relation M2M le reperd : `getQuestions()` reprenait l'ordre par défaut du modèle (`-dateCreation`), soit l'ordre du semis. Sur six questions, cela ne se remarquait pas. |
| **Le compte à rebours affichait « 167:41:46 »** | Le créneau de démonstration dure sept jours ; au-delà d'un jour, un nombre d'heures ne se lit plus. |
| **La page de composition fait 21 700 px** | Cent questions sur une page. Mesuré : 101 cartes, 374 propositions, DOM prêt en 269 ms — la tenue est bonne, mais l'épreuve a besoin de repères. |

Les corrections : un composant `Pagination` partagé (la pagination maison du
journal a été reprise dessus) ; `getQuestions()` trie désormais par partie puis
par identifiant, et l'écran de composition annonce chaque partie par un
intertitre — « GÉNÉRALITÉS ASECNA — 34 QUESTIONS » ; le compte à rebours passe
aux jours au-delà de vingt-quatre heures.

**Deux énoncés de la banque existaient déjà dans l'ancienne base** et n'ont
donc pas été recréés : « Un ILS comprend un localizer et un glide path. » et
« Que signifie le sigle ASECNA ? ». Cette dernière, telle qu'elle est en base,
donne la forme courte du nom — « Agence pour la Sécurité de la Navigation
Aérienne » — là où la banque donne le nom complet. Elle n'a pas été modifiée :
c'est une donnée de l'utilisatrice (§10.4, point 6).

### 10.10 Mise en page des documents officiels (9 décembre 2026)

Demande : « pour les fichiers PDF tu peux utiliser des modèles classiques que
l'on peut retrouver sur Google. » Les canevas de l'unité restant indisponibles,
la présentation cesse d'être une invention et reprend les **conventions de la
rédaction administrative**, celles qu'un agent reconnaît sur toute pièce de
service.

**Ce qu'il manquait.** Le document ressemblait à une page web imprimée : pas
de timbre, pas de référence, pas de lieu ni de date, pas d'objet, pas de
destinataire, pas de pagination, et un bloc de signature en forme de grille.
Le bordereau d'envoi n'avait pas la forme réglementaire.

**Ce qui a été posé**, en briques réutilisables dans `core/pdf.py` :

| Bloc | Forme retenue |
|---|---|
| **Timbre** | Logo de l'ASECNA, puis organisme, représentation, service, unité — du plus général au plus précis, en haut à gauche |
| **Lieu et date** | « Ouagadougou, le 18 novembre 2026 », en toutes lettres, en haut à droite ; le premier du mois prend son rang |
| **Référence** | « N° ______/ASECNA/RBF/MIRE-I/QIP », sous le timbre, le numéro laissé à remplir — il est attribué au registre, pas par l'application |
| **Titre** | En capitales, centré entre deux filets marine |
| **Objet** | « Objet : … », en gras près de la marge gauche |
| **Suscription** | « À Monsieur le Représentant de l'ASECNA au Burkina Faso », alignée à droite — sur le bordereau seulement, un rapport versé au dossier n'en porte pas |
| **Signature** | La qualité du signataire annoncée, le blanc, puis le trait ; **insécable** |
| **Ampliations** | En bas à gauche, après la signature |
| **Pied de page** | Filet, timbre abrégé à gauche, « Page x / y » à droite |

Le **bordereau d'envoi** reçoit en outre son tableau réglementaire à trois
colonnes — *Nombre de pièces*, *Désignation des pièces*, *Observations* — la
dernière portant la mention d'acheminement (« Pour attribution »).

**Trois défauts corrigés en chemin**, tous vus en rendant les PDF en image
plutôt qu'en relisant le code :

1. **Le bloc de signature se coupait entre deux pages** : « Le Chef de l'unité
   QIP » restait seul en bas d'une page, le trait seul en haut de la suivante.
   Il est désormais insécable (`KeepTogether`).
2. **Les cellules de tableau débordaient la marge** : une chaîne brute ne se
   replie pas dans un tableau ReportLab. « MIRE-RSI-MTO — RSI/MTO (Réseaux et
   Systèmes d'Information / Météorologie) » sortait de la page. Toutes les
   cellules passent par un `Paragraph`.
3. **Les durées du carnet sortaient en « 4.5 »** — séparateur décimal anglais,
   le même défaut que les écrans avaient connu. Elles donnent « 4,5 h ».

La mise en page a été resserrée jusqu'à ce que les rapports d'une page le
restent : le rapport de période d'essai et le rapport de mentorat tiennent sur
une page, signature comprise. Le bordereau et le carnet en prennent deux, ce
qui est normal — l'un porte un tableau de pièces, l'autre la liste des
activités.

**La mention « mise en page provisoire » a été retirée du pied des documents.**
Elle n'avait plus lieu d'être sur une pièce destinée à être signée, dès lors
que la présentation suit une convention reconnue. L'écart E1 reste ouvert au
dossier.

**Une synthèse sur l'agent ouvre les deux rapports.** Un rapport n'est pas un
formulaire : après l'identification de l'agent, une section « Synthèse » dit
en clair ce qu'il en est — durée de la période d'essai, renouvellement,
note obtenue, issue ; ou pour le mentorat, l'accompagnant, la période, la note
rapportée au seuil de 70 sur 100 (RG5). Le texte est **tiré des données**, il
n'est pas rédigé : l'appréciation personnelle reste aux avis du chef d'unité
et du mentor, qui suivent. Aucune formulation ne s'accorde en genre —
l'application n'enregistre pas le genre de l'agent, et « affecté(e) » n'a pas
sa place sur une pièce officielle.

Deux conséquences assumées : chaque paragraphe est devenu **insécable** (son
intitulé en gras restait orphelin en bas de page), et les deux rapports
prennent maintenant **deux pages** — la synthèse coûte une vingtaine de
millimètres.

Autre défaut corrigé au passage : les notes sortaient « 85.00 / 100 ».
`core/pdf.nombre()` les rend en français — « 85 / 100 » — et `ligne()` traite
désormais les décimaux, comme il traitait déjà les dates.

**La copie corrigée (UC18) a suivi le même chemin.** Elle passait déjà par
`core/pdf.py` et a donc hérité du timbre et du pied de page ; il lui manquait
l'objet, la synthèse, et surtout un bloc de signature honnête — « Visa de
l'évaluateur et accusé de réception de l'agent » tenait sur deux lignes
au-dessus d'un **seul** espace, alors que deux personnes signent. Un bloc à
deux colonnes a été ajouté (`espace_signature_double`) : « L'évaluateur » et
« L'agent (accusé de réception) », chacun avec son trait. Son formatage de
note local a été remplacé par `core/pdf.nombre()`.

**Les intertitres ne restent plus seuls en bas de page.** `TitreSection` porte
`keepWithNext` : « Détail des réponses » se retrouvait sans son tableau, et
« Avis » sans son texte.

Verrouillé par `core/tests_pdf.py` : 17 tests sur les blocs — timbre, lieu et
date, référence, objet, suscription, ampliations, caractère insécable de la
signature, repli des cellules, colonnes du bordereau.

### 10.11 Les repères du dossier sortent de l'application (10 décembre 2026)

Demande : « les intitulés comme RG ne doivent pas être visibles sur l'app. »
RG1, UC14, DS08, ENF5 sont des **repères du dossier de conception**. Ils
servent à la traçabilité — chaque règle, chaque cas d'utilisation, chaque
exigence porte son numéro — mais ils n'ont aucun sens pour un agent qui ouvre
l'écran de son carnet.

**Ce qui a été retiré :**

| Où | Avant | Après |
|---|---|---|
| Écrans | 116 références visibles — sous-titres, messages, états vides, confirmations | 0 |
| Messages du serveur | 40 chaînes renvoyées à l'écran | 0 |
| Documents PDF | la synthèse et la copie citaient leurs règles | 0 |
| Banque de questions | 108 questions portaient sur des numéros | 0 |

**Ce qui n'a pas été touché**, et pourquoi : les **commentaires de code** et
les **docstrings** gardent leurs repères — c'est là qu'ils servent, et un
relecteur du mémoire doit pouvoir remonter de la ligne de code à la règle du
dossier. Les `help_text` et `verbose_name` des modèles aussi : les modifier
engendrerait une migration sans rien changer à ce que voit l'agent. Enfin les
sorties console des commandes d'exploitation (`donnees_demo`,
`mesurer_temps_reponse`) s'adressent au développeur, pas à l'utilisateur.

**La banque de questions a dû être refondue.** Elle comptait 54 questions sur
les numéros de règle et 52 sur ceux des cas d'utilisation : interroger un
agent dessus ne mesurait que sa mémoire d'une numérotation qu'il ne voit nulle
part. Les règles sont désormais évaluées **par leur substance** — « Que
prévoit le règlement de l'unité sur la durée de la période d'essai ? » — et
les questions sur les cas d'utilisation ont disparu. Pour tenir le millier,
deux référentiels ont pris leur place : le **vocabulaire du document
administratif** (timbre, objet, suscription, ampliations — ce que les PDF
portent désormais) et **la qualification et son maintien**. La banque compte
1 003 questions engendrées, 1 008 actives en base.

**Trois pièges rencontrés, qui valent d'être notés :**

1. **Une règle de remise en capitale automatique a fait des dégâts.** En
   retirant « RG1 — » d'un début de phrase, j'ai voulu remettre la capitale :
   la règle a capitalisé une classe CSS (`className="Form-hint"`), une valeur
   de comparaison (`=== 'ContratRompu'`, qui cassait l'affichage de l'étape)
   et des élisions (« le chef d'Unité »). Puis la réparation a elle-même
   débordé sur `=== 'Escape'` et `=== 'INPUT'`. Les deux séries ont été
   reprises à la main, ligne par ligne.
2. **Le semis ignore les énoncés déjà en banque** : une question dont seules
   les *réponses* changeaient gardait ses anciennes propositions. Le semis
   sait maintenant les **resynchroniser** à énoncé inchangé.
3. **L'ordre comptait** pour nettoyer la base : retirer le tirage d'une
   évaluation *avant* de supprimer les questions périmées, sinon le nouveau
   tirage les repêche et les protège de la suppression.

Verrouillé par `TestAucunRepereInterne` dans `apps/evaluations/tests_banque_demo.py`.

### 10.12 La copie corrigée se lit d'un coup d'œil (10 décembre 2026)

Demande : « il doit y avoir les numéros des questions et les réponses et un
signe devant chaque question qui prouve si c'est vrai ou non ; chaque épreuve
a 100 questions. »

**Le tableau des réponses** porte désormais, dans cet ordre : le **numéro**, un
**signe** — ✓ vert ou ✗ rouge —, la **question**, la **réponse donnée** et la
**réponse attendue**. La colonne « Juste : Oui / Non » placée en fin de ligne
obligeait à parcourir toute la largeur de la page pour savoir ce qu'il en
était ; le signe se lit en face du numéro. Le titre de section annonce le
compte — « Détail des réponses — 85 justes sur 100 » — et une légende suit le
tableau.

*Note technique* : ZapfDingbats, la police à symboles des PDF, ne rendait ces
deux caractères qu'en carrés noirs. Helvetica les rend correctement ; c'est
elle qui les porte. Vérifié en rendant une page d'essai en image.

**Une seule épreuve, au format de l'unité.** Le jeu de démonstration portait
deux évaluations d'essai : l'ancienne à six questions, qui tenait les copies
corrigée et validée, et celle de cent questions ouverte le 7 décembre. Le
semis converge maintenant vers **une seule** épreuve de cent questions :
l'évaluation de référence est portée au format, ses copies sont **refaites sur
le nouveau sujet** — des copies ayant répondu à six questions sur cent
rendraient l'écran de correction incompréhensible — et les évaluations
surnuméraires sans copie sont retirées. Les proportions de bonnes réponses
suivent le format : 85 % pour la copie validée, 67 % pour celle en attente.

Le traitement est **confiné au jeu de démonstration** : seules les évaluations
de son concepteur et les copies des comptes `QIP-DEMO` y entrent. Les
évaluations reprises de l'ancienne base ne sont pas touchées — elles comptent
trois ou quatre questions, ce sont vos données (§10.4).

**Un piège d'édition, pour mémoire.** Remplacer une méthode en découpant le
fichier entre deux repères suppose que le second vienne après le premier. Ici
`_creer_copies` précède `_ouvrir_evaluation_essai` : les bornes étaient
inversées et six cents lignes se sont retrouvées en double. Le fichier a été
tronqué du bloc dupliqué, et l'absence de doublon vérifiée méthode par
méthode avant de poursuivre.

### 10.13 Paramétrage, confidentialité de la copie, encre noire (11 décembre 2026)

#### Un écran de paramétrage

Question posée : « le paramétrage côté admin est géré comment ? peut-on
paramétrer l'app ? » Réponse d'alors : non. Les valeurs métier — seuil de
réussite, durée de période d'essai, périodicité du maintien — étaient en dur
dans `core/constantes.py`, et leur révision demandait un redéploiement.

**Six valeurs se règlent désormais depuis l'écran « Paramétrage »**, réservé
à l'administrateur : seuil de réussite, durée de la période d'essai, délai
d'évaluation avant la fin d'essai, périodicité du maintien, alerte avant
échéance, taille maximale des fichiers.

| Pièce | Rôle |
|---|---|
| `core/parametres.py` | le catalogue : libellé, aide, bornes, valeur par défaut |
| `comptes.Parametre` | la valeur réglée, son auteur et sa date |
| `VueParametres` | lecture, réglage par lot, remise à la valeur par défaut |
| `PageParametres.tsx` | l'écran, sous la rubrique Administration |

Ce qui le rend sûr : les bornes sont contrôlées par le serveur ; **un lot est
validé en entier avant d'écrire quoi que ce soit**, sinon le paramétrage
resterait à moitié posé sans le dire ; tant qu'un paramètre n'a pas été
réglé, **aucune ligne n'existe en base** et l'application se comporte comme
avant ; chaque appel est tracé au journal avec son auteur.

**Une exclusion assumée.** `RENOUVELLEMENTS_MAX` reste une constante : il est
inscrit dans une `CheckConstraint` et dans un validateur de champ, donc dans
une migration. Le régler en base laisserait la contrainte PostgreSQL
inchangée, et l'application refuserait une valeur que son propre écran vient
d'autoriser. Un paramètre qui ment est pire qu'une constante ; l'écran le dit
en toutes lettres.

Les vingt et un tests portent moins sur l'écran que sur **l'effet** du
réglage : un seuil à 60 rend réussie une note de 65, une durée à 6 mois
repousse la fin d'essai, une taille à 1 Mo fait refuser un fichier de 2 Mo.

#### La copie n'emporte plus le corrigé

Demande : « l'agent n'a pas besoin de savoir qui a corrigé sa copie, on doit
juste voir le numéro des questions et si c'est ok ou non, sans les énoncés
des questions et leur réponses justes. »

Le même PDF était servi à tous : l'agent repartait avec cent énoncés, cent
réponses attendues et le nom de son correcteur — un corrigé complet de la
banque, à chaque téléchargement.

**Le détail est désormais une grille de numéros et de marques**, pour toutes
les éditions : cent questions en vingt lignes, lues **en colonnes** (1 à 20,
21 à 40, et ainsi de suite) pour suivre l'ordre de l'épreuve sans zigzag. La
copie est passée de huit pages à trois. Le correcteur garde le détail
question par question **à l'écran** : il en a besoin, mais il ne quitte plus
l'application sous forme de fichier.

`pour_agent` ne commande plus que l'identité : l'agent ne voit ni le nom du
correcteur, ni l'avis signé de son approbateur. Le sérialiseur des avis
remplace l'approbateur par `null` quand l'appelant n'est ni évaluateur, ni
approbateur, ni administrateur ; l'écran « Mes notes » affiche le commentaire
sans sa signature.

Dix-neuf tests verrouillent l'ensemble, dont quatre passant par l'API réelle :
un canevas correct ne sert à rien si la vue oublie de lui passer le drapeau.

#### Les pièces sont en noir

Demande : « il ne faut pas mettre la couleur bleu, laisse en noir. »

| | Avant | Maintenant |
|---|---|---|
| Titre, intitulés de section, en-têtes de tableau | bleu marine `#1e3a8a` | **noir** |
| Timbre, lieu et date, libellés de gauche | ardoise `#475569` | gris `#3f3f3f` |
| Filets, fonds d'en-tête | bleutés | gris neutres |

Les gris bleutés ont été neutralisés avec le bleu franc : une pièce de
service se tire au noir, s'imprime au noir et se photocopie au noir. Il ne
reste qu'une hiérarchie de gris, qui survit à la photocopie.

**Les marques ✓ et ✗ gardent le vert et le rouge**, sur votre décision du
11 décembre : elles ne sont pas bleues, et la couleur y renforce le signal.

#### Vérifié au téléchargement des cours, déjà en place

Demande : « les cours déposés par les instructeurs doivent pouvoir être
téléchargés par les agents. » C'était déjà le cas et six tests le
couvrent : un agent télécharge tout support **publié**, un brouillon lui
répond 404, l'instructeur atteint ses propres brouillons. Le fichier ne passe
pas par `MEDIA_URL` — non exposé en exploitation — mais par une vue qui
contrôle l'accès.

#### Deux fautes de méthode, pour mémoire

1. **Un `tsc` qui mentait.** `npx tsc --noEmit | tail -15; echo $?` lit le code
   de sortie de `tail`, pas celui du compilateur : une erreur de syntaxe JSX
   est passée pour un succès. Ne jamais lire `$?` après un tube.
2. **Collision de base de test.** Une suite lancée pendant qu'une autre
   tournait : la première à finir détruit `test_asecna_qip` sous les pieds de
   l'autre, et soixante et une erreurs « la base n'existe pas » font croire à
   une régression. Une suite à la fois.

État après ces travaux : **379 tests, OK** ; `tsc --noEmit` sans erreur ;
contrastes de l'écran de paramétrage mesurés au navigateur, conformes AA en
clair comme en sombre.

### 10.14 Le matricule sort des écrans, le créneau devient lisible (13 décembre 2026)

#### Ce que la page de connexion annonçait

Trois mentions sont tombées. La page disait « Votre identifiant est de la
forme **prénom.nom** », le champ répétait `prenom.nom` en indication, et une
ligne sous le panneau annonçait « Application interne — réseau local, non
publiée sur Internet ». La première et la deuxième donnaient la moitié d'un
couple d'accès à qui n'a pas de compte ; la troisième décrit
l'infrastructure à qui n'a pas à la connaître. Le pied de page commun
portait la même mention de réseau : il se lit désormais « ASECNA · service
MIRE-I ». La mention « application interne » est tombée à son tour le
14 décembre : un pied de page n’a pas à qualifier le périmètre de
l’application à qui est déjà connecté dedans.

Le commentaire de code en tête de `PageConnexion.tsx` garde la description
du format : c'est de la documentation pour qui reprend le fichier, pas un
texte d'écran.

#### Le matricule ne s'affiche plus

Les neuf comptes de démonstration portent des matricules `QIP-DEMO-xxxx`.
Ce préfixe n'est pas décoratif : `donnees_demo.py` s'en sert pour
reconnaître ses propres données, ne pas les créer deux fois et les purger
sans toucher au reste. Il reste donc tel quel — **la syntaxe des matricules
n'a pas changé**. C'est leur affichage qui s'arrête.

Quatorze emplacements sont concernés, tous dans l'interface :

| Écran | Ce qui s'affichait | Ce qui s'affiche |
|---|---|---|
| Barre du haut, menu du compte | matricule · identifiant | identifiant |
| Cellule d'agent des listes | nom, matricule dessous | le nom seul |
| Tableau de bord | matricule · unité | l'unité |
| Fiche d'un compte | matricule · identifiant, puis le matricule sous la photo | l'identifiant |
| Journal, production de documents, affectation, formations, périodes d'essai | `matricule — nom` dans les listes déroulantes | le nom |
| Réglages personnels | ligne « Matricule » | retirée |
| Validation des carnets, des documents, mentorats, formations, périodes d'essai | matricule sous le nom | retiré |

La confirmation de désactivation d'un compte demandait de recopier le
matricule ; elle demande l'identifiant, qui lui reste visible au-dessus du
bouton. Le formulaire de création d'un compte garde son champ
« Matricule » : c'est une saisie, pas un affichage, et sans elle on ne crée
plus de compte.

Deux sources échappaient au code d'affichage, et c'est la vérification
automatique qui les a trouvées, pas la relecture :

1. **Les libellés des documents** venaient des `__str__` des modèles, que le
   sérialiseur expose sous `sourceLibelle`. « Mentorat de QIP-DEMO-0009 par
   QIP-DEMO-0003 » se lit maintenant « Mentorat de Hamadou DIALLO par Issa
   SAWADOGO ». Trois `__str__` touchés — `PeriodeEssai`, `Mentorat`,
   `Formation` : les seuls qui remontent à l'écran. Les autres gardent le
   matricule, car ils ne paraissent que dans l'administration Django, où il
   est le bon repère.
2. **Les noms de fichiers des pièces du dossier** — `cv-QIP-DEMO-0002.pdf`
   — s'affichent dans « Pièces de mon dossier ». Le semis les nomme
   désormais sur l'identifiant, et les trois pièces déjà déposées ont été
   renommées sur place, contenu inchangé.

Au passage, `de_` (l'élision de « de » devant une voyelle) quittait
`core/pdf.py` pour `core/texte.py` : un `__str__` de modèle n'a pas à faire
entrer ReportLab pour écrire « Essai d'Aminata SANKARA ». `core.pdf` la
réexporte, donc rien de ce qui l'importait ne change.

**Les pièces de service gardent le matricule** : il figure dans le corps des
PDF et dans leur nom de fichier. Un rapport de fin de période d'essai
identifie son agent par son matricule — c'est la convention administrative,
et le bloc « Agent concerné » de l'écran de validation la reflète, puisqu'il
donne à lire la pièce soumise au visa.

Vérification : un parcours piloté des vingt-sept routes, sous six comptes
(administrateur, agent, agent cumulant mentor, mentor, évaluateur,
responsable), cherche « QIP-DEMO » dans le texte visible de chaque page.
Aucune occurrence.

#### Le créneau est la durée de l'épreuve

L'évaluateur réglait déjà l'ouverture et la fermeture au tirage, et RG23 ne
dépend que de ces deux heures : l'écran de composition décompte jusqu'à la
fermeture, et `soumettre_copies_expirees` soumet d'office les copies qui la
dépassent. Mais `dureeMinutes` était envoyé **figé à soixante** par un champ
caché du formulaire, et personne ne le lisait. Un champ qui ment est pire
qu'un champ absent : il vaut désormais la durée du créneau, calculée au
serveur, et le champ caché a disparu. Le modèle garde la colonne — elle
résume les deux heures, elle ne les commande pas, et son libellé le dit.

L'écran y gagne ce qui lui manquait : sous la fermeture, une ligne annonce
« Les agents disposeront de 2 h 30 », recalculée à chaque frappe, et passe
au rouge si la fermeture précède l'ouverture. L'usage écrit « 2 h 30 », pas
« 2 h 30 min » ; au-delà d'un jour, la durée s'annonce en jours.

Ce qui n'a **pas** été fait, faute de l'avoir demandé : une durée propre à
chaque agent, décomptée depuis le moment où il ouvre le sujet. Aujourd'hui,
celui qui ouvre trois heures avant la fermeture dispose de trois heures.

#### Le maintien de qualification entre au jeu de démonstration

Question posée : l'évaluation de maintien se passe-t-elle sur la plateforme ?
**Oui** — `MAINTIEN` est l'un des quatre types, l'API les expose tous, et
rien dans la chaîne de composition ne distingue un type d'un autre : le
contrôle d'accès ne regarde que le créneau (RG23) et la composition unique
(RG18). Mais le type n'apparaissait **nulle part** : la base ne portait que
des évaluations d'essai et de qualification.

Ce qui restait à dire, et qui ne se voyait pas : **réussir l'évaluation de
maintien ne repousse pas l'échéance.** `Copie.valider()` fixe la note, le
statut et le résultat, et s'arrête là ; seul l'enregistrement du résultat
d'une **formation** de type maintien appelle `enregistrerMaintien()`
(`VueFormation.enregistrer_resultat`). RG9 adosse pourtant le maintien aux
deux pièces. **Décision du 13 décembre 2026 : on n'y touche pas** — la
règle en vigueur reste celle-là, et c'est un exemple qui a été demandé, pas
un branchement.

Le semis porte donc désormais :

- une **formation de maintien** pour Aminata SANKARA, seule titulaire d'une
  qualification au jeu, **terminée mais non notée** : l'instructeur a de quoi
  exercer UC11, et surtout l'échéance reste en alerte. L'enregistrer comme
  admise la repousserait de deux ans et viderait la seule alerte du jeu ;
- une **évaluation de maintien** au format de l'unité — cent questions,
  créneau de deux heures **clos**, la session a eu lieu le dernier jour de la
  formation — avec la copie d'Aminata validée à 88/100 et réussie. Sa date de
  soumission est ramenée dans le créneau : une copie rendue dix jours après
  la fermeture est une incohérence de jeu, pas une démonstration.

La composition reste démontrable par l'épreuve d'essai, qu'Aminata n'a pas
passée (RG18).

Quatre tests verrouillent l'exemple, dont le plus important :
`test_rg9_reussir_le_maintien_ne_repousse_pas_lecheance`. S'il tombe, c'est
que la validation d'une copie a été branchée sur la `Qualification` —
autrement dit que la règle a changé sans qu'on le dise.

Vérifié à l'écran : la copie apparaît dans *Corrections* (validée, 88,
réussi), dans *Mes notes* côté agent avec son téléchargement, dans *Mes
évaluations* comme session terminée ; l'échéance d'Aminata reste au
02/02/2027, « dans 51 j », inchangée. Le PDF de la copie corrigée s'ouvre et
porte bien « Évaluation de maintien ».

#### Erreur de méthode

Un remplacement de texte cherchait `\u00a0` écrit en Python non brut : la
chaîne contenait l'espace insécable réel, le fichier contenait les six
caractères de l'échappement, et rien ne correspondait. Le script l'a dit
plutôt que d'écrire à côté — un remplacement qui ne trouve pas sa cible doit
échouer, jamais passer son tour.

État après ces travaux : **389 tests, OK** ; `tsc --noEmit` sans erreur ;
vingt-sept routes parcourues sous six profils, sans trace de matricule.

### 10.15 Les mesures de sécurité (14 décembre 2026)

La question posée était : comment la sécurité est-elle garantie ? L'examen a
montré une chaîne solide et trois maillons absents. Les trois sont posés.

#### Ce qui tenait déjà

Session Django et jeton CSRF, aucun jeton JWT. `IsAuthenticated` en permission
par défaut de l'API, donc une vue qui oublierait de se protéger reste fermée ;
`role_requis()` restreint ensuite par rôle. Ce n'est pas une déclaration :
`ControleAccesGeneralTest` parcourt toutes les routes montées sous `/api/v1/`
sans session et échoue si l'une répond autre chose que 401, 403 ou 405. Les
mots de passe sont des empreintes `pbkdf2_sha256` avec quatre validateurs. Le
cookie de session est `HttpOnly`, `SameSite=Lax`, huit heures. Les secrets
vivent dans `.env`, et un test relit les trois fichiers de réglages pour
vérifier qu'aucune clé littérale n'y est revenue. Deux journaux tracent :
`JournalConnexion` (RG12, échecs compris) et `JournalAction`, dont
l'intergiciel expurge les champs de mot de passe avant d'écrire le corps de la
requête.

#### Premier trou : rien ne freinait les essais de mot de passe

RG12 faisait journaliser les échecs. Journaliser n'est pas freiner : aucun
réglage de débit, aucun verrouillage. Un script pouvait essayer dix mille mots
de passe sur `fatoumata.kabore` sans rencontrer de résistance. Huit caractères
minimum ne valent rien sans limite de débit.

`apps/comptes/securite.py` compte désormais les échecs **dans le journal
lui-même**, plutôt que dans le cache. Le débit de DRF s'appuie sur le cache, et
le cache par défaut est local au processus : avec plusieurs ouvriers Gunicorn
chacun compterait de son côté, et un redémarrage viderait les compteurs.
`JournalConnexion` est déjà en base, déjà indexé sur la date, déjà alimenté.
Compter là où les échecs s'écrivent évite un second registre qui pourrait
contredire le premier.

Deux plafonds, sur un quart d'heure glissant : **cinq** échecs pour un même
compte depuis une même machine, **vingt** depuis cette machine tous comptes
confondus. Le verrou porte sur le couple (identifiant, adresse) et non sur
l'identifiant seul : autrement, cinq essais ratés suffiraient à priver
n'importe quel agent de son compte — la protection serait devenue une arme. Le
second plafond arrête la machine qui balaie beaucoup d'identifiants pour rester
sous le premier.

Trois détails qui comptent. Le verrou précède la vérification du mot de passe :
sinon il suffirait de glisser le bon mot de passe entre deux essais. Une
connexion réussie solde les échecs qui la précèdent, pour que deux fautes de
frappe aujourd'hui et trois demain ne mettent personne dehors. Les tentatives
refusées sont elles-mêmes journalisées — l'administrateur doit voir dans UC5
qu'on a continué de frapper — et le délai se compte depuis le dernier échec,
donc s'acharner repousse le dégel.

Quatorze tests dans `apps/comptes/tests_securite.py`, dont trois qui vérifient
que le verrou ne sert pas d'arme : une autre machine entre, un autre compte
entre, et le balayage d'identifiants est arrêté.

#### Deuxième trou : les pièces du dossier sortaient par une adresse nue

`PieceDossierSerializer` publiait le champ `fichier` tel quel, et l'écran en
faisait un `href` direct vers `/media/…`. Contrairement aux cours, aux
documents et aux copies, `VuePieceDossier` n'avait **pas** d'action
`telecharger`. Deux conséquences opposées, et toutes deux fâcheuses :

- en développement, `config/urls.py` sert `/media/` à qui le demande, sans
  session — un certificat médical se récupérait à qui connaît le nom du
  fichier. Et ces noms étaient devenus prévisibles la veille, en passant du
  matricule à l'identifiant (10.14) : `certificatMedical-hamadou.diallo.pdf` ;
- en exploitation, aucune `location /media/` ne figure dans Nginx — à raison.
  Le lien tombait donc en 404 et la fonction ne marchait pas du tout.

Le README affirmait pourtant que ces pièces passaient par une vue contrôlée.
C'était vrai des cours et des documents, pas d'elles. L'action existe
maintenant, calquée sur celle des supports : le contrôle d'accès est celui de
`get_queryset()`, où RG15 restreint déjà la liste, donc la pièce d'un autre
agent répond 404 au lieu d'être téléchargeable. Le sérialiseur garde `fichier`
— le dépôt en a besoin — mais en écriture seule, et expose à la place
`urlTelechargement`. L'écran suit.

Les photos de profil restent servies en direct, et le README leur ajoute une
`location` dédiée : elles s'affichent sur presque tous les écrans et ne
révèlent qu'un portrait. Le cloisonnement est explicite, avec un avertissement
contre la tentation d'une `location /media/` générale.

**Mais cesser de publier l'adresse ne suffisait pas.** Le serveur continuait
de la servir : `curl` sur
`/media/pieces_dossier/2026/12/certificatMedical-hamadou.diallo.pdf`, sans
aucune session, renvoyait encore 200 et les 1 992 octets du certificat. Ne plus
imprimer l'adresse dans le JSON ne la fait pas disparaître — elle se devine.
`config/urls.py` ne sert donc plus, en développement, que
`/media/utilisateurs/photos/`. Le développement se règle désormais comme
l'exploitation, ce qui ferme du même coup le défaut sournois du lien qui
marche ici et tombe en 404 là-bas.

La vérification a montré deux fuites de la même famille, fermées avec la même
mesure :

- **les supports de cours.** `CoursSerializer` publiait `fichier`, et l'écran
  de dépôt (`PageDepotCours`) en faisait un lien direct — un support en
  **brouillon** se serait donc téléchargé sans session, alors que
  `get_queryset()` le cache aux agents. Le champ passe en écriture seule et
  l'écran suit `urlTelechargement`. Cela règle au passage le point 4 de
  §10.4 : le champ n'est pas supprimé, il cesse seulement de ressortir ;
- **les documents.** `DocumentSerializer.fichier` était en lecture seule — un
  rapport n'est jamais téléversé, il est produit. Le champ garde son nom mais
  porte maintenant l'adresse de l'action `telecharger`, qui vérifie rôle et
  statut (RG17). Rien n'est retiré du contrat de l'API : la clé répond
  toujours à la question « où prend-on le fichier », mais par une porte
  gardée. `fichier` a dû sortir de `read_only_fields`, DRF refusant qu'un
  champ déclaré y figure aussi.

Les deux adresses sont construites avec `reverse()`, celle des pièces y
comprise après coup : un chemin écrit à la main ne se voit périmé qu'à
l'usage.

`tests/test_acces_fichiers.py` tient désormais la règle entière — l'API ne
publie pas le chemin, **et** le serveur ne le sert pas — sur les quatre
familles de fichiers. Le test a été éprouvé par mutation : en réouvrant
`/media/` en entier, il tombe quatre fois et nomme chaque fuite (« c'est un
certificat médical », « c'est un support de cours, qui peut être en
brouillon »). Un test qui ne tombe jamais ne protège rien.

#### Troisième trou : HTTPS n'était préparé qu'à moitié

`COOKIES_SECURISES` existait et commandait les cookies `Secure`. Manquaient la
redirection et l'en-tête de relais. `SECURE_SSL_REDIRECT` suit maintenant le
même interrupteur, et `SECURE_PROXY_SSL_HEADER` évite la boucle de redirection
derrière Nginx, qui ne parle à Django qu'en clair sur 127.0.0.1.
`SECURE_REFERRER_POLICY` empêche l'adresse d'une page interne de partir avec
une requête sortante.

**HSTS reste désactivé, et c'est délibéré.** Il ordonne au navigateur de
refuser tout retour en HTTP pendant des mois, sans contournement possible. Sur
un réseau local au certificat auto-signé ou émis par une autorité interne, le
jour de l'expiration il change un avertissement contournable en porte close,
pour tout le monde, sans recours côté serveur. Un test le fige à zéro pour que
l'activer soit une décision et non un réflexe.

#### La sauvegarde

Le mécanisme était déjà là et bien fait : `pg_dump` horodaté, rétention de
trente jours, mot de passe passé par `PGPASSWORD` — donc absent de la ligne de
commande et de la liste des processus — et planification documentée pour
Windows comme pour Linux. Son défaut n'était pas dans le script : la copie
restait sur la machine qui porte la base. Un disque qui lâche emportait les
deux. Une sauvegarde qui ne quitte pas le serveur protège de la fausse
manœuvre, pas de la panne.

Les deux scripts acceptent désormais un dossier de recopie — `-CopieVers` sous
Windows, second argument sous Linux. Le paramètre s'appelle `CopieVers` et non
`Destination` parce que PowerShell ne distingue pas la casse des variables et
que `$destination` désignait déjà le fichier produit : deux variables qui n'en
auraient fait qu'une, et la sauvegarde se serait recopiée sur elle-même.

#### Vérifié sur le serveur, pas seulement en test

Les tests passent ; ils ne prouvent pas que l'application se comporte ainsi.
Sept tentatives successives contre `fatoumata.kabore` ont donné cinq `401`
puis `429`, avec `Retry-After: 888` et le message « Trop de tentatives de
connexion. Réessayez dans 15 minutes. » — celui que l'écran de connexion
affiche, `messageErreurApi` lisant déjà `error.message`. Le téléchargement
d'une pièce a été éprouvé sous quatre angles : avec sa session 200 et un vrai
PDF (`%PDF-1.4`), sans session 403, sur la pièce d'un autre agent 404, et par
l'ancienne adresse `/media/` 404. Le résolveur confirme le partage voulu :
`/media/utilisateurs/photos/` est servi, `/media/pieces_dossier/…` et
`/media/cours/…` ne le sont plus.

Ces essais ont laissé **huit échecs de connexion au journal** de la base de
démonstration, le 14 décembre vers 13 h 43, sur `fatoumata.kabore` depuis
127.0.0.1. Ils n'ont pas été effacés : supprimer des lignes d'un journal de
sécurité est exactement ce qu'un journal est censé empêcher. Le verrou qu'ils
ont déclenché a expiré de lui-même au bout d'un quart d'heure.

#### Au passage : un test qui tombait au hasard

La dernière suite complète a échoué une fois, sur
`test_l_evaluateur_recoit_l_edition_complete` : `145368 != 145369`. Rien à
voir avec la sécurité — le défaut dormait là depuis l'écriture du test.

Il engendre le même PDF deux fois, par deux chemins différents, et compare
les tailles à l'octet. Or le canevas imprime « Édité le … à HH:MM » dans
le corps du document, et ce corps est compressé : changer de minute entre
les deux rendus change la chaîne, donc la sortie de zlib, donc la taille.
Vérifié en figeant l'horloge sur six minutes consécutives, document
identique par ailleurs : **146 650, 146 651, 146 650, 146 650, 146 653,
146 650**. L'égalité à l'octet n'a donc jamais été une assertion saine ; elle
passait tant que les deux rendus tombaient dans la même minute, ce qui est
le cas le plus souvent mais pas toujours — la suite dure sept minutes et
traverse sept frontières.

Le test fige maintenant l'horloge le temps de la mesure. Ce qu'il vérifie ne
change pas ; il cesse seulement de dépendre de l'instant où on le lance.

#### Ce qui n'a pas été fait, et pourquoi

Les neuf fichiers de `asecna_backend/sauvegardes/` restent suivis par Git et
poussés sur un dépôt que l'API GitHub donne encore comme public. Ils
contiennent les vingt-trois empreintes de mots de passe de l'ancienne base,
avec les noms, matricules et adresses réels. **Décision du 14 décembre 2026 :
le dépôt sera rendu privé après la soutenance.** Rien n'a donc été retiré ni
réécrit. À noter pour ce moment-là : passer un dépôt en privé ferme l'avenir,
pas le passé — ce qui a été récupéré l'est. Les comptes concernés étant
désactivés, le risque résiduel n'est pas l'accès à cette application mais la
réutilisation du même mot de passe ailleurs par les agents.

### 10.16 Un agent par étape, et des listes qui tiennent à l'écran (14 décembre 2026)

#### Le menu qui s'arrêtait en route : un défaut de ma capture, pas de l'application

Une capture d'écran montrait la barre de menu s'interrompant au tiers d'une
longue liste. Vérification faite au navigateur, à 1 440 × 900, défilée
jusqu'en bas de page : la barre occupe toujours `top: 0` → `bottom: 900`,
hauteur 900. Elle est en `fixed inset-y-0` et ne peut pas manquer.

Le défaut venait de la capture elle-même : `captureBeyondViewport` aplatit la
page entière, et rend un élément `fixed` une seule fois, à sa position dans
la fenêtre. **Leçon de méthode** : une capture pleine page ne vaut pas pour
juger un élément fixe ou collé. Pour cela, il faut capturer la fenêtre.

#### Mais la remarque de fond était juste

La même mesure donnait « Périodes d'essai » à **3 253 px pour 900 px de
fenêtre** : trois écrans et demi de défilement pour onze périodes. On ne
revoyait plus le formulaire de création sans remonter toute la page.

Les hauteurs ont été relevées sur quinze écrans de liste avant de toucher à
quoi que ce soit, plutôt que de deviner lesquels débordaient :

| Écran | Avant | Après |
|---|---|---|
| Périodes d'essai | 3 253 px | **1 794 px** |
| Banque de questions | 2 372 px | **1 504 px** |
| Comptes et dossiers | 1 873 px | **1 203 px** |
| Formations · Journal | 1 780 px | **1 167 px** |

Le composant `Pagination` existait déjà et servait sur quatre écrans ; il
manquait ailleurs, et là où il était, il servait encore vingt lignes par
page. Deux tailles sont désormais nommées dans le composant :
`LIGNES_PAR_PAGE` (10, une ligne de tableau fait ~70 px) et
`FICHES_PAR_PAGE` (5, une carte de période d'essai fait ~250 px).

La taille voyage jusqu'au serveur (`page_size`, borné à 500 par
`StandardPagination`). Sans cela, l'écran aurait annoncé « 1 – 10 sur 130 »
tout en affichant vingt lignes : `PageJournal` posait déjà `parPage` sans
envoyer la taille, le défaut a été corrigé au passage.

Le composant a gagné un `pluriel` : « période d'essai » + « s » donnait
« période d'essais », le pluriel portant sur le premier mot.

Vérifié en parcourant les trois pages : « 1 – 5 sur 11 », « 6 – 10 sur 11 »,
« 11 – 11 sur 11 », sans doublon ni manque, « Suivant » désactivé au bout.

« Résultats EAMAC » reste à 2,2 écrans : sa hauteur vient de son formulaire
et de ses deux tableaux, pas du nombre de lignes — sept. Le paginer n'y
changerait rien. En revanche il ne demandait que vingt formations et aurait
perdu les suivantes **sans rien afficher** ; il en demande maintenant deux
cents.

#### La pagination, étendue à toutes les listes

Le premier passage n'avait traité que les écrans les plus longs. La
pagination couvre désormais **toutes** les listes affichées : périodes
d'essai, formations, comptes, journal, banque de questions, unités, pièces du
dossier, échéances, dépôt de cours, documents à valider, mes documents,
corrections, carnets à viser, affectation des mentors, génération
d'évaluation. Un type `FiltresPage` partagé porte `page` et `page_size` sur
neuf points d'entrée de l'API, au lieu de répéter deux champs douze fois.

**Toutes les listes ne se paginent pas, et c'est voulu.** Trois cas y
échappent, chacun pour une raison écrite dans le code :

- celles qui **remplissent un menu déroulant** (les agents d'un formulaire,
  les dossiers à choisir sur l'écran de production). Les paginer n'aurait
  aucun sens — mais vingt lignes les tronquaient. Le filtre d'utilisateur du
  **journal** en souffrait déjà : il n'offrait que vingt des trente-sept
  comptes. Les autres ne débordaient pas encore, l'unité ne comptant que
  quatorze agents actifs ; ils auraient débordé à la vingt-et-unième, sans
  rien dire ;
- celles qu'un écran **scinde en deux** après coup (« mes évaluations »
  sépare ouvertes et terminées) : une pagination serveur mélangerait les deux
  d'une page à l'autre ;
- celles que l'écran **recoupe** avec une autre (« mes notes » déduit les
  copies en attente de la différence entre deux listes) : paginées, elles se
  décaleraient l'une par rapport à l'autre.

Ces trois cas demandent deux cents lignes au serveur plutôt que vingt.

Vérifié compte par compte, après avoir d'abord cru à une régression : deux
écrans répondaient « Accès refusé », mais la session était restée celle d'un
**instructeur**, à qui ces écrans sont fermés à juste titre. Mes propres
sondes se marchaient dessus. Une fois l'identité contrôlée à chaque étape :
« 1 – 5 sur 11 périodes d'essai », « 1 – 10 sur 37 comptes », « 1 – 10 sur
218 enregistrements », et aucune barre là où tout tient sur une page.

**Leçon de méthode** : une sonde qui ne vérifie pas sous quelle identité elle
agit produit des résultats qu'on prend pour des défauts de l'application.

#### Un agent par étape du parcours

`services.etape_parcours()` déduit huit étapes des données (RG14). Quatre
n'étaient portées par aucun agent : en période d'essai, essai non concluant,
contrat rompu, maintien échu. Elles existaient dans le code sans jamais
apparaître à l'écran — donc sans qu'on puisse vérifier ce qu'elles
autorisent ni ce qu'elles interdisent.

Cinq comptes s'ajoutent au jeu (0010 à 0014), qui en compte quatorze. Chaque
agent ne reçoit **que** les données de son étape : la déduction s'arrête à la
première trouvée en partant de la plus avancée, si bien qu'une qualification
masquerait une formation, qui masquerait un mentorat. Adama SOMÉ ne reçoit
rien du tout, et c'est le but : « Recruté » est l'étape de qui n'a pas
commencé, et c'est par lui qu'on essaie l'ouverture d'une période d'essai.

Les deux cas qui refusent une action sont maintenant démontrables à l'écran :
Karim OUATTARA n'a **pas** de bouton « Renouveler », son renouvellement étant
consommé (RG2) ; Nafissatou BAMBARA n'a aucune action, un contrat rompu ne se
renouvelant plus (RG7). Souleymane KONATÉ affiche « Dépassée de 183 j » en
rouge, à côté du « Dans 50 j » jaune d'Aminata SANKARA.

Deux tests tiennent la couverture : l'un échoue si une étape perd son agent,
l'autre si une étape en désigne deux — une capture ambiguë ne démontre rien.

#### L'administrateur : ce qui marche, et les deux pièges

Reproche reçu : l'administrateur ne pourrait ni ajouter d'unité ni régler les
paramètres. Les trois fonctions ont été menées de bout en bout au navigateur,
connecté comme lui : unité créée (201), seuil de réussite porté de 70 à 75
(200, enregistré en base), compte créé (201). Tout a été remis en place
ensuite.

Deux fausses pistes expliquent l'impression contraire, et ce sont de vrais
défauts d'ergonomie :

- **les paramètres** passent par une confirmation. Tant qu'elle n'est pas
  confirmée, l'écran continue d'afficher la valeur saisie comme si elle était
  enregistrée. Un écran qui ment ;
- **la création de compte** cache son formulaire derrière un bouton, et son
  champ « Identifiant » est obligatoire mais vide. Le navigateur bloque
  l'envoi sans message visible, alors que le README annonce un `prenom.nom`
  construit automatiquement.

Aucun des deux n'est corrigé : la correction touche au comportement, elle
attend un accord.

### 10.17 Un fil d'Ariane qui ramène vraiment en arrière (15 décembre 2026)

Reproche reçu, capture à l'appui : sur « Comptes et dossiers », le fil affiche
« Tableau de bord › Administration › Comptes et dossiers » et le clic sur
« Administration » ne fait rien. « Et c'est le même problème sur les autres
pages. »

#### Ce que la mesure a montré

Le défaut n'était pas celui qu'on croyait. Couleurs relevées au navigateur,
sur le haut du dégradé de `body` :

| Maillon | Thème clair | Thème sombre |
|---|---|---|
| **Tableau de bord** — le seul vrai lien | `#6B7280`, 4.59:1 | `#9AA8BD`, 7.35:1 |
| Administration — inerte | `#6B7280`, 4.59:1 | `#D1D5DB`, **12.03:1** |
| Comptes et dossiers — page courante | `#6B7280`, 4.59:1 | `#D1D5DB`, **12.03:1** |

En thème clair, le lien et les deux textes morts portaient **exactement la
même couleur**, sans soulignement ni graisse pour les séparer : seul le
curseur changeait, et on ne le voit qu'une fois dessus. En thème sombre la
hiérarchie était **inversée** — `dark:text-gray-300` rendait le texte mort
plus lumineux que le lien. On cliquait donc sur ce qui ne menait nulle part,
et c'était l'écran qui induisait en erreur, pas le lecteur.

#### Ce qui est corrigé

**Le maillon de rubrique mène quelque part.** « Administration », « Parcours »,
« Suivi », « Évaluations » nomment des rubriques du menu, pas des écrans :
aucune route ne leur correspond. Chacun ouvre maintenant le premier écran de
sa rubrique que cet utilisateur peut voir — depuis « Journal des connexions »,
« Administration » revient aux « Comptes et dossiers ». Vérifié au clic :
`/comptes/journal` → `/comptes/utilisateurs`.

La liste du menu, qui vivait dans `Layout.tsx`, est lue des deux côtés depuis
`components/menu.ts` ; `premierEcranDeRubrique()` y applique la règle
d'affichage du menu, administrateur compris. **Aucune entrée n'a changé.**

Deux maillons restent du texte simple, et c'est voulu : le dernier, qui est la
page ouverte, et celui qui désignerait la page où l'on se trouve déjà. C'est
le cas de la capture reçue — « Comptes et dossiers » étant le premier écran de
sa rubrique, « Administration » y mènerait sur place. Un lien vers soi-même
n'avance personne.

**Un lien ressemble à un lien.** Marine `#2C3F82` en clair (9.31:1), bleu pâle
du logo `#B4C2E5` en sombre (9.95:1), demi-graisse, soulignement au survol et
au focus. Les maillons inertes gardent le gris sourd : 4.59:1 et 7.35:1, l'un
et l'autre au-dessus du seuil AA de 4.5:1. La distinction ne tient pas à la
seule couleur — graisse et soulignement la portent aussi (WCAG 1.4.1).

L'inversion du thème sombre est levée : le lien ressort désormais **plus** que
le texte inerte (9.95 contre 7.35), au lieu de l'inverse.

**`aria-current="page"` ne désigne plus qu'un élément.** Il était posé sur
chaque maillon inerte ; un lecteur d'écran en annonçait deux.

Relevé sur cinq écrans et dans les deux thèmes : Comptes et dossiers, Journal
des connexions, Unités, Formations et stages, fiche d'un agent.

#### Les doublons de l'ancienne base

L'écran « Résultats EAMAC » affichait **six stages en attente pour quatre
agents** : Ndeye DIOP deux fois, Malick SY deux fois, et Babacar SOW présent
dans les deux sections à la fois. Rien ne disait lequel noter.

La cause n'est pas l'écran. L'import de l'ancienne base a été rejoué : **neuf
paires**, toutes décalées de deux jours exactement, toutes sous matricule
`ASE-2024-…`, toutes créées le 30 novembre à 23h01. Les comptes `QIP-DEMO`
n'ont qu'une ligne chacun. Le défaut déborde l'écran EAMAC — il touche aussi
les formations et les maintiens.

`manage.py purger_doublons_formations` les retire. Elle ne devine pas : une
ligne n'est écartée que si une autre ligne du **même agent** porte le **même
intitulé** et commence à moins de dix jours. Entre les deux elle garde celle
qui porte une qualification ou un document — une décision enregistrée ne se
supprime pas — et à défaut la plus ancienne ; si les deux en portent, elle ne
touche à rien et le signale. Sans option elle n'affiche que ce qu'elle ferait ;
`--confirmer` exécute, `--sauvegarde` écrit de quoi revenir en arrière par
`loaddata`.

**Exécutée sur autorisation explicite, le 15 décembre.** Le classifieur avait
refusé la suppression trois fois, par trois chemins différents ; elle n'a eu
lieu qu'une fois l'accord donné en clair. Neuf lignes retirées, 27 formations
ramenées à 18, et les lignes sont relisibles dans
`sauvegardes/formations-doublons-20261215.json`.

Ce que le compte d'après confirme : **7 qualifications et 10 documents
intacts** — aucune décision enregistrée n'a disparu. « Résultats EAMAC » passe
de six stages en attente pour quatre agents à **trois stages pour trois
agents** ; Babacar SOW ne figure plus dans les deux sections à la fois. La
page descend de 1 955 à **1 393 px**, sous les 1,6 écran : la longueur venait
des doublons, pas de la mise en page. Relancée, la commande répond « Aucun
doublon ».

### 10.18 « Request failed with status code 500 » (30 décembre 2026)

Signalement reçu : la connexion échoue sur ce message. Le serveur Django était
arrêté — relevé avant de toucher à quoi que ce soit : `vite 5173 : 200`,
`django 8000 : 000`. Relancé, la connexion passe, menée par le vrai formulaire
et non par un appel de côté : `/comptes/connexion/` **200**, redirection vers
`/tableau-de-bord`, session `alassane.zongo [administrateur]`.

Mais le message, lui, était un défaut à part entière.

#### Ce que la mesure a montré

Plutôt que de supposer, un second serveur Vite jetable a été lancé sur un port
mort. Réponse du relais quand Django ne répond pas :

```
HTTP/1.1 500 Internal Server Error
Content-Type: text/plain
```

…et **zéro octet** de corps. `response.data` valait donc `''`. La fonction
`messageErreurApi()` retombait alors sur `erreur.message`, c'est-à-dire la
phrase interne d'Axios : « Request failed with status code 500 ». En anglais,
numérotée, et muette sur ce qu'il fallait faire — sur l'écran de connexion
d'une application destinée à un jury.

Une seconde fuite a été trouvée au passage. La ligne
`if (typeof donnees === 'string') return donnees` rendait **le corps entier**
quand il n'était pas du JSON. Or Django en `DEBUG` répond en HTML dès que
l'erreur échappe à DRF : mesuré, **3 873 octets** pour une simple adresse
inconnue sous `/api/` — et cette page **liste les routes de l'application**.
Elle se serait déversée dans une boîte d'alerte.

#### Ce qui est corrigé

`messageErreurApi()` distingue désormais trois situations où le serveur n'a
rien dit, là où elle rendait jusqu'ici ce qu'elle trouvait sous la main :

- **aucune réponse** — « Impossible de joindre le serveur. Vérifiez qu'il est
  démarré, puis réessayez. » ; un `ECONNABORTED` parle de délai dépassé ;
- **corps vide** — phrase française indexée sur le statut (500, 502, 503, 504,
  413, 429), le numéro conservé dans le texte pour le support ;
- **corps HTML** — reconnu et écarté, même repli par statut.

Le chemin normal ne change pas : `{ error: { message } }` du back-end
(`core/exceptions.py`) passe tel quel.

Le `repli` du demandeur cède aux messages de transport, et c'est délibéré :
`PageConnexion` passe « Identifiants invalides. » — serveur éteint, cette
phrase accuserait l'utilisateur d'une faute qu'il n'a pas commise.

#### Vérifié au navigateur, trois cas

| Situation | Avant | Après |
|---|---|---|
| Serveur arrêté (relais 500, 0 octet) | « Request failed with status code 500 » | « Le serveur n'a pas pu traiter la demande (erreur 500). Réessayez ; si cela se reproduit, prévenez l'administrateur. » |
| Mauvais mot de passe, serveur vivant | « Identifiants invalides. » | inchangé — le message du back-end passe |
| Corps HTML (3 873 octets) | la page entière à l'écran | « Une erreur est survenue. », 24 caractères, sans balise |

`tsc --noEmit` et ESLint sur `api/client.ts` : propres. L'avertissement
`no-explicit-any` que portait ce fichier depuis l'origine disparaît au
passage — le corps d'erreur est désormais typé (`CorpsErreur`) plutôt que
laissé en `any`.

### 10.19 Trois corrections d'ergonomie et de jeu d'essai (30 décembre 2026)

#### L'écran de paramétrage ne ment plus

Taper 75, cliquer « Appliquer », refuser la confirmation : le champ continuait
d'afficher 75 alors que le seuil en vigueur valait toujours 70. On quittait
l'écran convaincu d'avoir réglé une valeur qui ne s'appliquait pas, et les
corrections suivantes se faisaient sur l'ancienne. `soumettre()` abandonnait
bien l'enregistrement, mais sans remettre les champs à leur valeur réelle.

Vérifié au navigateur : champ à 70, saisie de 42, refus, **champ revenu à 70**.

#### L'identifiant de connexion ne se saisit plus

Le README annonce qu'il est « construit automatiquement » sous la forme
`prenom.nom`. Le serveur le fait déjà : le sérialiseur le déclare
**`read_only`** et `construire_identifiant()` tranche les homonymies. Le
formulaire, lui, exigeait un identifiant — **obligatoire et vide** — que l'API
jetait ensuite. L'administrateur était bloqué par une validation HTML sans
message, pour un champ sans effet. C'est ce qui avait fait croire qu'il
« n'avait pas tous les accès ».

Le champ disparaît. À sa place, l'écran montre l'identifiant qui sera créé, au
fil de la frappe. La transcription de `normaliser()` en TypeScript a été
confrontée à la fonction Python sur quatre cas, caractère par caractère :

| Prénom, nom | Serveur (Python) | Écran (TypeScript) |
|---|---|---|
| `Rasmané`, `N'DA OUÉDRAOGO` | `rasmane.n-da-ouedraogo` | identique |
| `Jean-Luc`, `DIOP` | `jean-luc.diop` | identique |
| `Aïssatou`, `BA` | `aissatou.ba` | identique |
| `  Paul  `, `Ouédraogo` | `paul.ouedraogo` | identique |

L'aperçu annonce que le serveur ajoutera un numéro en cas d'homonymie : lui
seul peut le savoir, cela demande de consulter la base.

Création menée de bout en bout, sans taper d'identifiant : formulaire valide,
aucun champ bloquant, **`QIP-ESSAI-8888 → rasmane.n-da-ouedraogo`**. Le compte
d'essai a été retiré ensuite.

#### Une évaluation que l'on peut composer

RG23 ferme la composition à `dateHeureFin`, et les évaluations semées
portaient des dates fixes. Relevé le 30 décembre : **six évaluations, zéro
ouverte**, la dernière close depuis le 21. Un agent qui se connectait pour
passer une épreuve ne trouvait rien — UC15 n'était plus démontrable sans
engendrer d'abord une évaluation à la main.

`donnees_demo` ouvre désormais un créneau partant de **l'heure du semis**,
pour quatorze jours — assez long pour que la démonstration survive, assez
court pour que le compte à rebours reste lisible (il s'affiche en jours et
heures au-delà de vingt-quatre heures). La commande ne crée rien s'il existe
déjà un créneau ouvert qu'un agent peut encore composer : relancée, elle
répond « déjà ouverte ».

Trois agents sont laissés vierges — `bintou.zerbo`, `adama.some`,
`karim.ouattara` — et non un seul : RG18 interdit de recomposer une évaluation
rendue, de sorte que chaque démonstration en consomme un.

Vérifié en se connectant comme agent : l'écran affiche « Ouvert » et propose
**« Composer »**. Le contrôle a été mené avec `souleymane.konate`, hors de ces
trois-là, pour ne pas consommer leur accès.

`tsc --noEmit` et ESLint sur les écrans touchés : propres.

### 10.20 Une fuite RG15 et une démonstration consommée (31 décembre 2026)

Vous avez demandé de vérifier que les démonstrations tiennent avec **un chef
d'unité, un instructeur, un évaluateur et des agents d'une seule unité**. Les
quatorze comptes `QIP-DEMO-` sont tous dans l'unité `QIP` : la réponse était
oui. Mais en interrogeant l'API avec chacun d'eux, deux choses sont sorties
que la lecture du code n'aurait pas données.

#### Un agent voyait les échéances des autres

`fatoumata.kabore` — simple agent, sans aucune qualification — obtenait les
**deux échéances de maintien** de Souleymane KONATÉ et d'Aminata SANKARA en
appelant `/api/v1/parcours/qualifications/echeances/`. Le menu lui cache le
lien ; l'API répondait quand même.

La cause est précise. `VueQualification.get_queryset()` porte bien la garde de
RG15 — « l'agent ne voit que sa propre qualification ». L'action `echeances`,
elle, n'appelle pas `get_queryset()` : elle interroge
`services.maintiens_a_prevoir(unite)` directement, et ce service ne connaît
que l'unité. Tout agent authentifié recevait donc l'unité entière.

L'action applique maintenant la même garde que la liste : `peut_tout_voir()`
pour les rôles d'encadrement et l'administrateur, filtre sur
`formation__agent` pour l'agent. Mesuré après correction :

| Compte | Rôle | Échéances reçues |
|---|---|---|
| `alassane.zongo` | administrateur | 7 (toutes unités) |
| `salimata.compaore` | chef d'unité | 2 (son unité) |
| `rasmane.nikiema` | responsable | 2 |
| `mariam.ouedraogo` | évaluateur | 2 |
| `aminata.sankara` | agent **+ mentor** (RG22) | 2 — le rôle mentor donne l'unité |
| `souleymane.konate` | agent | **1, la sienne** |
| `fatoumata.kabore` | agent sans qualification | **0** |

Un test de non-régression verrouille le cas :
`test_rg15_un_agent_ne_voit_que_sa_propre_echeance` crée deux échéances dans
la même unité et vérifie qu'un agent n'en reçoit qu'une, la sienne, là où le
chef d'unité en reçoit deux.

#### La démonstration du visa se consommait

« Carnets à viser » affichait **0** chez le chef d'unité : UC24 n'avait plus
rien à montrer. Mon premier diagnostic visait le semis, puis RG10. Les deux
étaient faux.

`_creer_carnets()` fait bien ce qu'il faut : il valide un carnet, puis
consigne une activité après le visa pour que RG10 le fasse repasser « non
validé ». Et `ajouterElement()` applique bien RG10. La base a tranché : le
carnet de Fatoumata KABORÉ portait `valide=True`, `dateValidation`
**30 décembre 2026 à 21h31**, visé par `salimata.compaore` — pendant la revue
des écrans du même jour. La démonstration n'était pas absente : elle avait été
**consommée en la faisant**.

C'est structurel, pas accidentel : viser un carnet épuise la seule matière de
UC24, comme composer une évaluation épuise un accès (RG18, §10.19). Le semis
n'y pouvait rien parce que sa garde était `if carnet.nombreElements == 0` — un
carnet déjà rempli et visé ne repassait par aucune branche.

Il en a désormais une seconde : si le carnet est validé, une activité de plus
y est consignée, RG10 relance le visa, et « viser un carnet » redevient
démontrable. Le carnet validé d'Aminata SANKARA n'est pas touché — le
téléchargement d'un carnet visé reste démontrable de son côté.

Mesuré après exécution : le chef d'unité voit **1 carnet à viser**
(4 activités, non validé) et **1 carnet validé** téléchargeable.
`test_uc24_le_visa_consomme_se_rearme_au_semis_suivant` vise le carnet,
constate que la démonstration est épuisée, relance la commande et vérifie
qu'elle est de nouveau disponible.

#### Ce qui a été relevé sans être corrigé

Trois écrans du module « parcours » ne sont **pas cantonnés à l'unité** du
chef : son unité compte 7 périodes d'essai, il en voit 12 ; 2 mentorats, il en
voit 7 ; 5 formations, il en voit 18. Les écrans Comptes, Carnets et
Qualifications le sont. L'écart vient de `restreindre_a_l_agent()`, qui
n'applique que RG15 : la règle protège l'agent, elle ne dit rien du périmètre
d'un encadrant, et la décision E5 (§ tableau des écarts) n'a été portée que
sur `comptes`. Ce n'est donc pas une violation d'une règle écrite, mais les
captures du mémoire feront apparaître des agents `ASE-2024-…` à côté des
vôtres. **Rien n'a été changé** : cela modifierait ce que voient des rôles
existants, ce qui relève de votre décision, et se rattache au point 6 de
§10.4.

### 10.21 Le cantonnement à l'unité, et une seconde unité pour le montrer (31 décembre 2026)

§10.20 relevait, sans y toucher, que trois écrans du module « parcours »
n'étaient pas cantonnés à l'unité : le chef de QIP voyait douze périodes
d'essai là où son unité en compte sept. Mis devant les trois voies possibles,
vous avez choisi la troisième — cantonner **et** pourvoir une seconde unité —
en précisant « chaque unité avec ses agents », et une préférence pour RSI/MTO
comme unité de démonstration.

#### Ce qui est cantonné, et pourquoi cinq écrans et non trois

`apps/parcours/views.py` gagne `restreindre_a_l_unite()`, qui double
`restreindre_a_l_agent()` : RG15 d'abord — un agent simple ne voit que
lui-même —, puis l'unité pour les rôles d'encadrement, et tout pour
l'administrateur (ENF2).

| Écran | Avant | Après |
|---|---|---|
| Périodes d'essai | toutes unités | l'unité de celui qui regarde |
| Mentorats | toutes unités | idem |
| Formations et stages | toutes unités | idem |
| **Pièces du dossier** | toutes unités | idem |
| **Corrections** (copies) | toutes unités | idem |

Les deux derniers n'étaient pas dans la proposition. Je les ai ajoutés parce
que semer une seconde unité les aurait fait fuir à leur tour : la mesure ne
les distinguait pas jusque-là, toutes les pièces appartenant à QIP. Les
laisser aurait créé le défaut que le lot venait de corriger ailleurs.

#### Une seconde unité, parce qu'une règle sans contre-exemple ne se voit pas

L'unité `MIRE-RSI-MTO` existait, reprise de l'ancienne base, mais ses six
comptes sont désactivés et leurs mots de passe inconnus : impossible de s'y
connecter, donc impossible de montrer qu'un chef y est enfermé. Vous avez
tranché pour des comptes **fictifs** plutôt que pour la réactivation des
anciens — les captures du mémoire ne montrent ainsi que des données
inventées, contrainte posée dès le lot 0.

`_creer_unite_rsi()` sème dix comptes de préfixe `RSI-DEMO-` — chef,
évaluateur, instructeur, mentor, responsable, quatre agents et un cumul
(RG22) — puis la même matière que côté QIP : un essai dans la fenêtre
d'alerte de RG3, un mentorat en cours et un mentorat clos sans note, une
qualification dont le maintien échoit dans un mois, un stage EAMAC sans
résultat, deux copies, deux carnets et deux pièces. `--reinitialiser` a été
étendu au nouveau préfixe, sans quoi il aurait laissé la seconde unité
derrière lui.

Deux règles ont corrigé ma première version, et c'est la commande qui me l'a
appris, pas la relecture :

- **RG8** a refusé le mentorat de Fatimata KIÉMDÉ — « un mentor ne peut être
  affecté qu'après une période d'essai concluante ». Il a fallu lui en poser
  une.
- La plus ancienne session d'essai de la base est une **coquille vide** reprise
  de l'ancienne base : `questions.count() == 0`. Ma sélection la retenait, et
  aucune copie ne se créait.

La correction de ce second point en a appelé une troisième, et c'est la suite
de tests qui l'a trouvée, pas la base réelle. J'avais restreint la sélection
aux sessions d'essai **closes** — composer y étant impossible, les copies ne
consomment alors aucun accès au titre de RG18. Mais dans une base fraîche,
celle des tests, **aucune session n'est encore close** : la sélection ne
retenait rien et `test_la_seconde_unite_a_de_quoi_corriger_et_viser` est tombé
sur `aucune correction à valider dans la seconde unité`. La sélection procède
désormais en deux temps : une session pourvue de questions, close de
préférence, et à défaut la plus ancienne pourvue — exactement ce que
`_creer_copies()` fait déjà pour l'unité QIP. Deux des cinq agents y laissent
leur accès, trois le gardent.

Le défaut ne se voyait pas sur la base réelle, où une session close existe
depuis le 21 décembre : seule une base vide pouvait le révéler.

#### Mesuré, les deux unités côte à côte

| Écran | Chef de QIP | Chef de RSI/MTO | Administrateur |
|---|---|---|---|
| Périodes d'essai | 7 | 5 | 15 |
| Mentorats | 2 | 4 | 9 |
| Formations | 5 | 4 | 20 |
| Pièces du dossier | 4 | 2 | 6 |
| Copies | 4 | 3 | 12 |

Aucune ligne commune entre les deux chefs. Les tuiles du chef de RSI/MTO :
10 agents, **1 évaluation d'essai à lancer**, 2 maintiens à prévoir,
2 carnets à viser. Son évaluateur : 1 copie à corriger, 1 correction à
valider, 1 stage EAMAC en attente. Son mentor : 1 mentorat en cours,
1 à évaluer. Ses cinq agents couvrent cinq étapes de RG14 — recruté, essai,
mentorat, formation, qualifié — et chacun a deux évaluations à composer.

#### Ce que le cantonnement retire à QIP

C'est une soustraction, et il faut la dire. La matière qui nourrissait les
écrans de QIP venait en grande partie de l'ancienne base : il reste
**1 correction à valider** (au lieu de 4), **1 stage EAMAC en attente** (au
lieu de 3) et **aucune copie à corriger**. Ce dernier point n'est d'ailleurs
pas un appauvrissement réel : `soumettre()` enchaîne la correction
automatique, de sorte qu'une copie « soumise » est un état transitoire que
l'application normale ne produit pas — les deux qui existaient venaient de
l'ancienne base.

La tuile « Évaluations d'essai à lancer » reste à **0** chez le chef de QIP.
Même cause qu'au §10.20 : la période d'essai de Fatoumata KABORÉ, semée dans
la fenêtre d'alerte, a été **renouvelée** au cours d'une démonstration, ce qui
a reporté son échéance au 09/03/2027. Rien n'a été changé pour la rearmer :
ce serait réécrire la date d'un essai existant. RSI/MTO porte désormais cette
alerte.

### 10.22 Suppression des comptes de l'ancienne base (31 décembre 2026)

Le point 6 de §10.4 attendait votre décision depuis le lot 1. Vous l'avez prise :
supprimer tout ce qui n'est pas QIP ni RSI/MTO, les deux unités de
démonstration. Vingt-quatre comptes, dont les vingt-trois `ASE-2024-xxxx` et
`125486` (Aude BOUDA), le seul encore actif.

#### Ce que la mesure a imposé avant d'agir

Les relations pointant vers `Utilisateur` ont décidé de la méthode :

| Relation | `on_delete` | Conséquence |
|---|---|---|
| `JournalConnexion.utilisateur` | `SET_NULL` | **l'historique survit** (ENF3) : 296 lignes, 48 sans nom |
| `PeriodeEssai`, `Mentorat.mentore`, `Formation`, `Copie`, `CarnetARCEP`, `PieceDossier` | `CASCADE` | 5 essais, 5 mentorats, 13 formations, 5 qualifications, 6 copies, 13 carnets |
| `Mentorat.mentor`, `Question.concepteur`, `Evaluation.concepteur`, `Cours.instructeur`, `AvisCorrection.approbateur` | `PROTECT` | **bloquaient** la suppression |

Deux des cinq relations protégées tenaient de la matière de démonstration :
**quatre cours sur huit** appartenaient à `awa.seck` — la moitié du catalogue —
et **huit questions** avaient un concepteur de l'ancienne base, dont **cinq
figurent dans les évaluations du jeu**. Les supprimer aurait ramené
l'évaluation composable de cent à quatre-vingt-quinze questions. Vous avez
choisi la **réattribution** : les cours à Seydou KABORÉ, instructeur de
RSI/MTO, qui n'en avait aucun ; les questions à Clarisse OUÉDRAOGO, son
évaluatrice. Le catalogue reste à huit cours et la banque à 1 012 questions.

Une sauvegarde rechargeable a été écrite avant toute suppression :
`sauvegardes/comptes-ancienne-base-20261231.json`, 173 enregistrements.

#### Résultat

209 enregistrements supprimés. La base ne porte plus que **24 comptes, tous
actifs, tous fictifs** : 14 à QIP, 10 à RSI/MTO. Quatre unités subsistent sans
aucun agent (CNS, ELB, MIRE-QIP, TWR-DKR) — les supprimer demanderait une
décision séparée, la clé `Utilisateur.unite` étant en `PROTECT`.

#### Deux effets que je n'avais pas annoncés

**Six documents sont partis en cascade.** `Document` porte des clés vers
`periodeEssai`, `mentorat` et `formation`, toutes en `CASCADE` : supprimer ces
parcours a emporté deux documents à chaque fois. Ma sauvegarde ne comprenait
pas `Document` — ces six-là ne sont donc **pas** rechargeables depuis le
fichier du jour. Il s'agissait de documents de l'ancienne base ; les quatre
documents de la démonstration QIP sont intacts.

**UC22 n'avait plus rien à valider.** Les trois documents « en attente » que
voyait le chef d'unité appartenaient tous à l'ancienne base. Le bordereau
d'envoi de l'unité QIP, lui, avait été **validé** au cours d'une démonstration
— même consommation qu'au §10.20 pour le carnet. La garde de
`_creer_documents()` porte sur l'existence du document, pas sur son statut, et
remettre « en attente » un document validé effacerait une décision enregistrée
(ENF3). `_creer_unite_rsi()` produit donc désormais **son propre bordereau en
attente**, sur le stage qualifiant d'Habibata ZOUNGRANA.

#### L'état final, vérifié compte par compte

Les dix comptes de RSI/MTO ouvrent une session. Le chef : 10 agents,
**1 évaluation d'essai à lancer**, 1 maintien à prévoir, **1 document à
valider**, 1 carnet à viser, 3 périodes d'essai, 2 mentorats. L'évaluatrice :
1 correction à valider, 1 copie validée, 1 stage EAMAC en attente, 1 007
questions. L'instructeur : 3 supports publiés et 1 brouillon, les siens depuis
la réattribution. Le mentor : 1 mentorat en cours, 1 à évaluer. Le
responsable : 1 document, 1 maintien, 1 correction. Les cinq agents : deux
évaluations à composer chacun.

Cloisonnement, après purge : le chef de QIP voit 14 comptes et 8 périodes
d'essai, celui de RSI/MTO 10 comptes et 3 périodes, l'administrateur 24 et 11.

#### Une remarque de sécurité, sans rapport avec votre demande

En cherchant où écrire la sauvegarde, j'ai constaté que **les empreintes de
mots de passe de l'ancienne base sont déjà dans le dépôt public**, dans neuf
fichiers suivis par git : les cinq vidages `.sql` de `sauvegardes/`, trois
`donnees_avant_lot*.json`, et `fixtures/transfert-sqlite.json` — ce dernier
n'est pas ignoré, contrairement à ce que §10.15 laissait entendre. Ce sont des
empreintes `pbkdf2_sha256`, donc coûteuses à casser, et les comptes
correspondants n'existent plus dans `asecna_qip`. Le fait est simplement
signalé : le dépôt reste public jusqu'à la soutenance par votre décision du
14 décembre, et je ne rouvre pas ce débat.

### 10.23 Trois démonstrations rendues indépendantes de l'unité QIP (31 décembre 2026)

Vous vous apprêtiez à faire la soutenance depuis RSI/MTO et vous avez demandé
si les données suffisaient. Confronter les vingt-six cas d'utilisation à ce que
l'unité contenait a donné : **vingt-deux démontrables directement**, et trois
réserves.

| Réserve | Nature |
|---|---|
| UC2 à UC5 — comptes, rôles, unités, journal | **pas un manque** : ces écrans sont réservés à l'administrateur, et le seul est rattaché à QIP. Il administre RSI/MTO sans difficulté ; seule la connexion se fait depuis un compte QIP. |
| UC7 — renouveler un essai · UC25 — télécharger un document validé | démontrables **au bout d'une chaîne** seulement, et chacune consommait la démonstration précédente |
| Étape « maintien échu » (RG14) | **hors d'atteinte** : la seule échéance dépassée du jeu appartenait à Souleymane KONATÉ, unité QIP |

Trois situations ont été ajoutées à `_creer_unite_rsi()`, avec deux comptes de
plus — l'unité en compte douze :

- **`issouf.sanou` (RSI-DEMO-0011)** — qualification obtenue le 30/06/2024,
  échéance de maintien au **30/06/2026**, donc dépassée de six mois.
  `Qualification.echue` vaut `True` et `etape_parcours()` renvoie bien
  `MAINTIEN_ECHU`.
- **`rasmata.derme` (RSI-DEMO-0012)** — période d'essai évaluée à **55/100**,
  donc non concluante au regard du seuil de réussite, et **jamais
  renouvelée** : RG2 autorise encore un renouvellement, et un seul. L'unité QIP
  n'offrait que Karim OUATTARA, dont le renouvellement est consommé — il
  démontre le refus d'un second, pas le geste.
- **Un second bordereau d'envoi, validé dès le semis**, sur le stage d'Issouf.
  L'unité n'avait que celui d'Habibata, « en attente » : démontrer UC25 exigeait
  de le valider d'abord, ce qui épuisait UC22. Les deux cas sont désormais
  indépendants.

Le conflit que cela laissait — rompre l'essai de Rasmata DERMÉ pour montrer
« contrat rompu » aurait consommé le renouvellement, les deux gestes portant
sur la même période — a été levé dans la foulée, à votre demande :
**`alizeta.bance` (RSI-DEMO-0013)** porte une période d'essai rompue par
`rompre()`, ni évaluable ni renouvelable (RG7). L'unité compte treize comptes
et couvre **les huit étapes** de RG14 :

| Étape | Agent |
|---|---|
| Recruté | `idrissa.sore` |
| En période d'essai | `leonie.yameogo` |
| Essai non concluant | `rasmata.derme` |
| Contrat rompu | `alizeta.bance` |
| En mentorat | `boubacar.nana` |
| En formation | `fatimata.kiemde` |
| Qualifié | `habibata.zoungrana` |
| Maintien échu | `issouf.sanou` |

La soutenance peut donc se mener entièrement depuis RSI/MTO, à la seule
réserve des écrans d'administration (UC2 à UC5), qui demandent le compte
administrateur — rattaché à QIP, mais sans périmètre d'unité (ENF2).

`test_la_seconde_unite_couvre_les_situations_ajoutees` verrouille les trois :
une échéance échue et l'étape correspondante, un essai non concluant non
rompu, et un bordereau validé **plus** un bordereau en attente.

### 10.4 Ce qui reste ouvert

1. **Les canevas PDF** (point 10 du §9) — le seul écart qui demande une
   livraison de votre part. En attendant, la mise en page suit les usages de
   la rédaction administrative (§10.10) : timbre, lieu et date, référence,
   objet, suscription, signature, ampliations, pagination.
2. **`ProfilAgent` et `Specialite`** — conservés, hors diagramme de classes :
   à supprimer sur votre accord.
3. **`django-cors-headers`** — inutile depuis que React et l'API partagent
   l'origine : retrait à confirmer.
4. **`scripts/create_demo_data.py`** — script d'avant la restructuration,
   devenu inopérant (il importe `apps.arcep`) ; remplacé par
   `manage.py donnees_demo`. Conservé, à supprimer sur votre accord.

   Même question pour les classes de couleur jamais employées
   (`.badge-asecna`, `.btn-soft-asecna`, `.btn-soft-info`, `.btn-soft-gray`).
   Conservées.

   Le champ `fichier` du sérialiseur des cours, lui, est tranché : il n'est
   pas supprimé, il passe en écriture seule (10.15). Le dépôt en a toujours
   besoin ; c'est sa publication qui posait problème.
5. **`hors_perimetre/agents/`** — application mise de côté au lot 1, conservée
   telle quelle.
6. **Les comptes repris de l'ancienne base** (`ASE-2024-xxxx`, matricules
   `ASE-…`) apparaissent dans les écrans de liste à côté des neuf comptes de
   démonstration `QIP-DEMO-xxxx` : Corrections en compte neuf, Périodes
   d'essai huit, et le tableau de bord de l'administrateur annonce « 32
   comptes actifs ». **Rien n'a été supprimé** : ce sont vos données. Trois
   voies possibles, à votre choix — (a) les laisser et filtrer les captures du
   mémoire sur l'unité QIP, ce que les filtres existants permettent déjà ;
   (b) les désactiver, l'historique étant préservé (ENF3) ; (c) les purger de
   `asecna_qip`, `asecna_dev` et `fixtures/transfert-sqlite.json` les
   conservant.
