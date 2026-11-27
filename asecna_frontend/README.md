# ASECNA Frontend — Système de Gestion des Agents

Interface React / TypeScript du système de gestion du parcours des agents ASECNA.
Elle consomme l'API REST décrite dans [`../asecna_backend/README.md`](../asecna_backend/README.md).

---

## 🚀 Démarrage

```powershell
cd asecna_frontend
npm install
copy .env.example .env      # renseigne VITE_API_BASE_URL
npm run dev
```

| Interface | Adresse |
|---|---|
| Application | http://localhost:5173 |
| API attendue | `VITE_API_BASE_URL`, par défaut `http://127.0.0.1:8000` |

Le backend doit tourner en parallèle, avec `seed_demo` exécuté : les comptes de
démonstration et le déroulé de test sont dans
[`../GUIDE_DE_TESTS.md`](../GUIDE_DE_TESTS.md).

---

## 📜 Commandes

| Commande | Effet |
|---|---|
| `npm run dev` | Serveur de développement avec rechargement à chaud |
| `npm run build` | Compilation de production (typage puis bundle) |
| `npm run lint` | ESLint — doit rester **sans erreur** |
| `npm test` | Vitest, une passe (29 tests) |
| `npm run test:watch` | Vitest en continu |
| `npx tsc -b` | Typage seul |

---

## 🗂️ Organisation

```
src/
├── api/
│   ├── client.ts     ← Axios : jetons JWT, rafraîchissement, taille de page, erreurs
│   └── index.ts      ← Une fonction par endpoint, groupée par module
├── components/
│   ├── Layout.tsx    ← Menu latéral par rôle, en-tête, décisions en attente
│   ├── ARCEPBookSections.tsx ← Tableau des échéances et pastille d'alerte,
│   │                           partagés par les trois vues du carnet
│   └── ui/           ← Socle d'interface (voir plus bas)
│       ├── Button.tsx        ← Variantes nommées ; motif obligatoire si inactif
│       ├── Modal.tsx         ← Fenêtre de dialogue : Échap, fond, ARIA, focus
│       ├── PageHeader.tsx    ← En-tête de contenu, fil d'Ariane, StatBox
│       ├── Toast.tsx         ← Pile de messages d'action, en position fixe
│       ├── toastContext.ts   ← Contexte et hook `useToast`
│       └── DocumentOfficiel.tsx ← Gabarit de pièce imprimable (en-tête ASECNA,
│                                  référence, signatures, règles d'impression)
├── pages/
│   ├── auth/         ← Connexion
│   ├── dashboard/    ← Tableau de bord, une vue par rôle (7)
│   ├── agents/       ← Annuaire et fiche agent (8 onglets)
│   ├── probation/    ← Périodes d'essai
│   ├── mentoring/    ← Fiches de mentorat
│   ├── arcep/        ← Liste des carnets, et le carnet comme pièce
│   │                   (`/arcep/:id` : imprimable, export CSV)
│   ├── evaluations/  ← Liste, composition d'examen (QCM), correction, passage d'épreuve
│   ├── training/     ← Formations, cours, stages, maintien de qualification
│   ├── reports/      ← Rapports de période
│   ├── units/        ← Unités organisationnelles
│   ├── workflows/    ← Registre transversal des approbations
│   ├── users/        ← Comptes et rôles (ADMIN)
│   ├── audit/        ← Journal d'audit et connexions (ADMIN)
│   └── profile/      ← Mon profil, changement de mot de passe
├── store/            ← Contexte d'authentification
├── types/            ← Interfaces et libellés partagés
└── utils/            ← Dates, règle J-14
```

---

## 🎨 Thème — TailAdmin React 2.5.1

Le langage visuel est **adapté de [TailAdmin React](https://tailadmin.com)
2.5.1** (MIT) : surfaces `rounded-2xl` bordées et **sans ombre** — l'ombre est
réservée aux calques flottants —, police **Outfit**, échelle d'ombres
`--shadow-theme-*`, barre latérale claire, **mode sombre à bascule**, et la
carte de métrique en tuile d'icône + valeur + écart.

Ce qui est repris est le **dessin**, réimplémenté dans la couche de thème de
`src/index.css`. Aucun fichier source de TailAdmin n'est dans ce dépôt, et
**aucune de ses 25 dépendances d'exécution** n'a été ajoutée (apexcharts,
fullcalendar, leaflet, maplibre, swiper, react-dnd, i18next, prismjs…) : le
projet trace ses graphiques avec Recharts, qu'il utilisait déjà. La notice de
licence est dans [`NOTICE.md`](NOTICE.md).

Deux écarts assumés par rapport au template :

| Écart | Pourquoi |
|---|---|
| La teinte de marque reste le **sarcelle ASECNA**, pas l'indigo `#465FFF` | On ne repeint pas l'identité d'une agence parce qu'un template est livré en bleu. Les contrastes sont vérifiés AA. Pour basculer : redéfinir les cinq jetons `--brand-*` de `src/index.css` |
| **L'impression reste claire** quel que soit le mode | Un carnet ARCEP sorti sur fond noir serait illisible photocopié. Le bloc `@media print` rétablit les jetons clairs |

### Mode sombre

Mécanisme de TailAdmin : une classe `.dark` sur `<html>`, et les utilitaires
`dark:` branchés dessus par `@custom-variant dark`. Le choix de l'utilisateur
l'emporte et se mémorise ; à défaut, on suit la préférence du système.

```tsx
const { theme, toggleTheme } = useTheme()   // store/themeContextValue
```

### Les classes du thème

| Classe | Rôle |
|---|---|
| `.card`, `.card-header`, `.card-title`, `.card-tools`, `.card-body`, `.card-flush` | Cartes `rounded-2xl` bordées, sans ombre |
| `.small-box`, `.small-box-tile`, `.small-box-foot`, `.small-box-value`, `.small-box-label` | Carte de métrique, tuile d'icône teintée par `--small-box-tint` |
| `.content-header`, `.content-title`, `.content-subtitle`, `.breadcrumb` | En-tête de page et fil d'Ariane |
| `.btn` + `.btn-primary\|secondary\|success\|danger\|info\|warning\|ghost\|soft-*` | Boutons, avec `.btn-sm`, `.btn-lg`, `.btn-block`, `.btn-icon` |
| `.table-admin`, `tr.is-linked` | Tableaux, et ligne qui mène quelque part |
| `.sidebar`, `.sidebar-brand`, `.sidebar-user`, `.sidebar-heading`, `.nav-link` | Barre latérale |
| `.form-label`, `.form-control`, `.form-hint`, `.form-error` | Champs de formulaire |

Un anneau de focus unique est appliqué à **tout** ce qui reçoit le focus :
22 contrôles sur 130 n'en avaient aucun, donc étaient invisibles au clavier.

### Règle de reprise

Une page n'écrit plus ses propres classes utilitaires pour un bouton, une
carte ou un en-tête — elle emploie ces composants :

```tsx
<PageHeader
    titre="Évaluations" icone={Award}
    fil={[{ label: 'Évaluations' }]}
    sousTitre={`${exams.length} examens`}
    actions={<Button icon={Plus} onClick={…}>Créer un examen</Button>}
/>

<StatBox valeur={12} libelle="Entrées sans visa" teinte="accent" to="/arcep" />
```

---

## 🧱 Socle d'interface (`src/components/ui`)

Trois comportements étaient recopiés écran par écran, avec des variantes :

| Avant | Après |
|---|---|
| 11 fenêtres modales écrites à la main, **aucune** ne se fermant avec Échap, sans `role="dialog"` ni gestion du focus | `<Modal>` : Échap, clic sur le fond, `aria-modal`, focus posé puis rendu, défilement de la page bloqué |
| 10 bandeaux de message rendus **en tête de contenu** — une confirmation déclenchée depuis le bas de la page s'affichait hors écran | `useToast()` : pile en position fixe, annoncée aux lecteurs d'écran (`role="status"` / `role="alert"`) |
| **16 boutons désactivés sans la moindre explication** — un bouton grisé, rien d'autre : c'est ce qui se lit comme « un bouton qui ne marche pas » | `<Button>` : le type **exige** `disabledReason` dès que `disabled` est passé. Un bouton inerte et muet ne compile plus |
| 4 lignes et cartes cliquables en `div onClick` : invisibles au clavier | `clickableRow()` / `clickableCard()` (`utils/clickableRow.ts`) : rôle, tabulation, Entrée et Espace |
| Aucun gabarit de document ; rien d'imprimable | `<DocumentOfficiel>` : en-tête de l'agence, référence, bloc de signature, et `@media print` dans `index.css` |

Pour une nouvelle fenêtre ou un nouveau message, partir de ces composants :
le comportement est acquis, et il reste le même partout.

```tsx
const { notify, notifyError } = useToast()

<Modal titre="Nouvel examen" onClose={() => setOuvert(false)}>
    <form onSubmit={…}>
        …
        <ModalActions>…</ModalActions>
    </form>
</Modal>
```

### Téléchargements

Un lien `href` direct vers l'API ne porte pas l'en-tête `Authorization` : les
points d'entrée de téléchargement étant authentifiés, il recevrait un 401. On
passe donc par `utils/download.ts`, qui demande le fichier au client axios
— lequel injecte le jeton et sait le rafraîchir — puis le remet au navigateur.

```ts
const erreur = await telechargerFichier(
    () => agentsApi.downloadCertification(id), 'certificat.pdf',
)
if (erreur) notifyError(erreur)
```

---

## 🔑 Authentification

Le contexte (`src/store/AuthContext.tsx`) conserve `access` et `refresh` dans
`localStorage` et récupère le profil complet (rôles, statut, parcours) via
`/auth/me/`.

Le client axios gère seul la rotation : sur un 401, il rafraîchit le jeton et
rejoue la requête. Un seul rafraîchissement est en vol à la fois — le backend
tourne avec `ROTATE_REFRESH_TOKENS` et `BLACKLIST_AFTER_ROTATION`, N
rafraîchissements concurrents invalideraient tout sauf le premier.

---

## 🧭 Menus par rôle

Le rôle le plus habilité détermine la vue. Un compte qui cumule deux rôles garde
l'accès aux écrans des deux.

| Rôle | Entrées de menu |
|---|---|
| Administrateur | 13, dont **Approbations**, **Comptes & rôles** et **Journal d'audit** |
| Chef d'unité | 8 |
| Évaluateur | 5 |
| Approbateur | 5, dont **Approbations** |
| Mentor | 4 |
| Instructeur | 4 |
| Agent | 7, au « Mon / Ma » |

---

## 📄 Pagination

Le backend pagine à 20 (`core.pagination.StandardPagination`). Le client demande
`page_size=200` par défaut sur tout GET qui ne précise ni `page_size` ni `page`
(`DEFAULT_PAGE_SIZE` dans `src/api/client.ts`).

Sans cela les listes étaient tronquées en silence : la page Agents affichait 20
des 23 agents, sa recherche — purement locale — ne trouvait pas les trois
derniers, et le tableau de bord calculait compteurs et graphique sur la première
page seulement. Les recherches et filtres partent désormais au serveur
(`?search=`, `?status=`).

---

## 🧪 Tests

```powershell
npm test
```

| Suite | Tests | Portée |
|---|---|---|
| `src/api/client.test.ts` | 11 | Taille de page par défaut, lecture des erreurs métier normalisées |
| `src/utils/dates.test.ts` | 11 | Règle d'alerte J-14 |
| `src/pages/evaluations/SessionDetailPage.test.tsx` | 7 | Écran de correction : bornes du barème, saisie non numérique, cloisonnement agent |

Vitest tourne sous `jsdom`, avec `@testing-library/react`. La mise en place
commune est dans `src/test/setup.ts`.

---

## 🎨 Couleurs

Onze familles de couleurs cohabitaient : trois quasi identiques (`asecna`,
`indigo`, `blue`), deux violets, trois tons chauds et deux verts. Deux
éléments de même nature portaient des couleurs différentes d'un écran à
l'autre. L'ensemble tient désormais en **six familles**, définies dans le bloc
`@theme` de [`src/index.css`](src/index.css) — seule source de vérité.

| Famille | Teinte | Emploi |
|---|---|---|
| `asecna-*` | sarcelle | Marque : navigation, actions principales, liens |
| `success-*` | émeraude | Approuvé, qualifié, réussi, publié |
| `warning-*` | ambre | En attente, en cours, en retard, brouillon |
| `danger-*` | rouge | Échoué, suspendu, rejeté, expiré |
| `info-*` | ciel | Mentorat, rapports, bandeaux d'information |
| `accent-*` | violet | Évaluations et formations |

Le gris de Tailwind reste utilisé pour les neutres. **N'employez pas
`bg-green-*`, `text-blue-*` ou leurs voisins directement** : passez par la
famille sémantique, sans quoi la dispersion reviendra.

### Lisibilité

Les échelles sont décalées d'un cran par rapport à celles de Tailwind pour que
la nuance **600** — celle que portent les boutons à texte blanc — atteigne le
rapport 4,5:1 exigé par WCAG AA. Le sarcelle 600 de Tailwind (`#0d9488`) ne
plafonne qu'à 3,9:1 : son libellé blanc serait illisible pour une partie des
utilisateurs.

Contraste mesuré sur blanc : sarcelle 5,47 · émeraude 5,48 · rouge 4,83
· ciel 5,93 · violet 5,70. L'ambre ne porte jamais de texte blanc ; son texte
prend la nuance 700 (5,02 sur blanc).

### Graphiques

Recharts peint ses barres en CSS inline : il lui faut une valeur, pas une
classe. `AgentStatusChartColors` ([`src/types/index.ts`](src/types/index.ts))
donne les nuances 500 des mêmes familles, pour qu'une barre et sa pastille
portent la même couleur. Le graphique se dérive de `AgentStatusLabels` : un
statut ajouté au backend y apparaît sans toucher au tableau de bord.

> `tailwind.config.js` ne définit **aucune** couleur. En Tailwind 4 il n'est lu
> que si une directive `@config` le désigne depuis le CSS, ce qui n'est pas le
> cas : il dupliquait la palette sans effet, et les deux définitions avaient
> divergé.

---

## 🔀 Registre d'approbation

L'écran `/workflows` lit `ApprovalWorkflow`, le registre transversal alimenté
par les rapports, les fiches de mentorat et les corrections d'examen. Il montre
au même endroit tout ce qui attend une décision, avec l'objet concerné, l'agent
et un lien vers l'écran d'origine.

La décision se prend **dans le module d'origine**, pas depuis le registre :
c'est lui qui porte la règle métier (un rapport approuvé enregistre un avis, une
correction approuvée rend le score officiel). Le registre sert à voir et à
retracer.

---

## 📦 Découpage du bundle

Chaque route est chargée à la demande (`lazy()` dans `src/App.tsx`).
L'application partait auparavant en un seul paquet de plus de 800 kB,
téléchargé en entier avant le premier écran — écrans d'administration compris.
Le paquet initial fait désormais ~310 kB (~100 kB compressé).

---

## 🔧 Variables d'environnement

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

---

## 🛠️ Pile technique

| Paquet | Rôle |
|---|---|
| React 19 + TypeScript | Interface |
| Vite 7 | Build et serveur de développement |
| React Router 6 | Navigation |
| TanStack Query 5 | Données serveur, cache, invalidation |
| Axios | Client HTTP, intercepteurs JWT |
| Tailwind CSS 4 | Styles |
| Recharts | Graphique du tableau de bord |
| lucide-react | Icônes |
| Vitest + Testing Library | Tests |
