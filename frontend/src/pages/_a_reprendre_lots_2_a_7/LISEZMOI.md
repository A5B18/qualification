# Pages à reprendre aux lots 2 à 7

Ces pages viennent de l'application d'avant la restructuration. Elles ne sont
plus routées : elles appellent l'ancienne API (JWT, routes `/auth/`, `/units/`,
`/probation/`…) et utilisent les anciens noms de champs (`first_name`,
`last_name`, `is_admin`…), qui n'existent plus depuis le lot 1.

Elles sont **conservées** et non supprimées : chaque lot reprendra les siennes,
selon le diagramme de séquence correspondant, en respectant la règle
« une page React par écran ».

| Page d'origine | Cas d'utilisation | Lot |
|---|---|---|
| `auth/LoginPage.tsx` | UC1 | repris au lot 1 (`connexion/PageConnexion.tsx`) |
| `dashboard/DashboardPage.tsx` | UC1 | repris au lot 1 (`tableauDeBord/PageTableauDeBord.tsx`) |
| `agents/AgentsPage.tsx`, `AgentDetailPage.tsx` | UC2, UC3 | repris au lot 1 (`comptes/`) |
| `units/UnitsPage.tsx` | UC4 | repris au lot 1 (`comptes/PageUnites.tsx`) |
| `probation/ProbationPage.tsx` | UC6, UC7 | lot 2 |
| `mentoring/MentoringPage.tsx` | UC8, UC9 | lot 2 |
| `training/TrainingPage.tsx` | UC10, UC19, UC20 | lots 2 et 5 |
| `training/QualificationMaintenancePage.tsx` | UC12 | lot 2 |
| `evaluations/EvaluationsPage.tsx` | UC13, UC15, UC16, UC18 | lots 3 et 4 |
| `reports/ReportsPage.tsx` | UC22 | lot 6 |
| `arcep/ARCEPPage.tsx` | UC23, UC24 | lot 7 |
