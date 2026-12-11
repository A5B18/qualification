import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import Layout from './components/Layout'
import PageFicheUtilisateur from './pages/comptes/PageFicheUtilisateur'
import PageJournal from './pages/comptes/PageJournal'
import PageParametres from './pages/comptes/PageParametres'
import PageReglages from './pages/comptes/PageReglages'
import PageUnites from './pages/comptes/PageUnites'
import PageUtilisateurs from './pages/comptes/PageUtilisateurs'
import PageMonCarnet from './pages/carnet/PageMonCarnet'
import PageValidationCarnets from './pages/carnet/PageValidationCarnets'
import PageConnexion from './pages/connexion/PageConnexion'
import PageCours from './pages/cours/PageCours'
import PageDepotCours from './pages/cours/PageDepotCours'
import PageMesDocuments from './pages/documents/PageMesDocuments'
import PageProductionDocuments from './pages/documents/PageProductionDocuments'
import PageValidationDocuments from './pages/documents/PageValidationDocuments'
import PageBanqueQuestions from './pages/evaluations/PageBanqueQuestions'
import PageComposition from './pages/evaluations/PageComposition'
import PageCorrections from './pages/evaluations/PageCorrections'
import PageMesEvaluations from './pages/evaluations/PageMesEvaluations'
import PageMesNotes from './pages/evaluations/PageMesNotes'
import PageGenerationEvaluation from './pages/evaluations/PageGenerationEvaluation'
import PageAffectationMentor from './pages/parcours/PageAffectationMentor'
import PageEcheancesMaintien from './pages/parcours/PageEcheancesMaintien'
import PageEvaluationMentorat from './pages/parcours/PageEvaluationMentorat'
import PageFormations from './pages/parcours/PageFormations'
import PageMonParcours from './pages/parcours/PageMonParcours'
import PagePeriodeEssai from './pages/parcours/PagePeriodeEssai'
import PagePiecesDossier from './pages/parcours/PagePiecesDossier'
import PageResultatEamac from './pages/parcours/PageResultatEamac'
import NotFoundPage from './pages/NotFoundPage'
import PageTableauDeBord from './pages/tableauDeBord/PageTableauDeBord'
import { AuthProvider } from './store/AuthContext'
import { ConfirmationProvider } from './components/ui/ConfirmationProvider'
import { ThemeProvider } from './store/ThemeProvider'
import { useAuth } from './store/authContextValue'
import type { LibelleRole } from './types'
import EcranErreur from './components/ui/EcranErreur'

/**
 * Routage de l'application.
 *
 * Une page React par écran, conformément au dossier : la ligne de vie
 * « boundary » de chaque diagramme de séquence correspond à une page.
 *
 * Les sept lots sont en place : UC1 à UC26. Les pages d'origine, antérieures
 * à la restructuration, restent conservées dans
 * `src/pages/_a_reprendre_lots_2_a_7/` (exclues de la compilation).
 */

/** Barrière d'accès : exige une session, et éventuellement un rôle. */
function RouteProtegee({
    children,
    roles = [],
}: {
    children: ReactNode
    roles?: LibelleRole[]
}) {
    const { utilisateur, chargementInitial, aUnDesRoles } = useAuth()

    // L'administrateur passe partout, comme le serveur l'y autorise
    // (`role_requis(..., autoriser_administrateur=True)`) et comme le menu
    // latéral le lui propose déjà : sans cette exception, huit entrées de son
    // propre menu le menaient à un écran « Accès refusé ».
    const estAdministrateur = aUnDesRoles('administrateur')

    if (chargementInitial) {
        return (
            <div className="min-h-screen flex items-center justify-center text-[var(--text-muted)]">
                Vérification de la session…
            </div>
        )
    }

    if (!utilisateur) {
        return <Navigate to="/connexion" replace />
    }

    // Le contrôle d'accès réel est appliqué côté serveur (ENF2) ; celui-ci
    // évite seulement d'afficher un écran qui répondrait 403.
    if (roles.length > 0 && !estAdministrateur && !aUnDesRoles(...roles)) {
        return (
            <EcranErreur
                titre="Accès refusé"
                ton="refus"
                message={
                    "Votre rôle ne vous autorise pas à consulter cet écran. "
                    + "Si vous pensez devoir y accéder, demandez à "
                    + "l'administrateur de compléter vos rôles."
                }
            />
        )
    }

    return <>{children}</>
}

function Routage() {
    return (
        <Routes>
            {/* UC1 — page de connexion */}
            <Route path="/connexion" element={<PageConnexion />} />
            <Route path="/" element={<Navigate to="/tableau-de-bord" replace />} />

            <Route
                element={
                    <RouteProtegee>
                        <Layout />
                    </RouteProtegee>
                }
            >
                {/* UC1 — tableau de bord par rôle */}
                <Route path="/tableau-de-bord" element={<PageTableauDeBord />} />

                {/* UC2, UC3 — comptes et rôles */}
                <Route
                    path="/comptes/utilisateurs"
                    element={
                        <RouteProtegee roles={['administrateur']}>
                            <PageUtilisateurs />
                        </RouteProtegee>
                    }
                />
                <Route
                    path="/comptes/utilisateurs/:id"
                    element={<PageFicheUtilisateur />}
                />

                {/* UC4 — unités */}
                <Route
                    path="/comptes/unites"
                    element={
                        <RouteProtegee roles={['administrateur']}>
                            <PageUnites />
                        </RouteProtegee>
                    }
                />

                {/* ── Lot 2 : parcours de l'agent ───────────────────────── */}

                {/* RG14 — l'étape du parcours est déduite des données */}
                <Route path="/parcours/mon-parcours" element={<PageMonParcours />} />

                {/* UC6, UC7 — période d'essai (DS02) */}
                <Route path="/parcours/periodes-essai" element={<PagePeriodeEssai />} />

                {/* UC8 — affecter un mentor (DS03) */}
                <Route
                    path="/parcours/mentorats"
                    element={
                        <RouteProtegee roles={['chefUnite']}>
                            <PageAffectationMentor />
                        </RouteProtegee>
                    }
                />

                {/* UC9 — évaluer le mentorat (DS04) */}
                <Route
                    path="/parcours/mes-mentorats"
                    element={
                        <RouteProtegee roles={['mentor']}>
                            <PageEvaluationMentorat />
                        </RouteProtegee>
                    }
                />

                {/* UC10 — formations et stages (DS05) */}
                <Route path="/parcours/formations" element={<PageFormations />} />

                {/* UC11 — résultat EAMAC (DS06) */}
                <Route
                    path="/parcours/resultats-eamac"
                    element={
                        <RouteProtegee roles={['evaluateur']}>
                            <PageResultatEamac />
                        </RouteProtegee>
                    }
                />

                {/* UC12 — échéances de maintien (DS17) */}
                <Route path="/parcours/echeances" element={<PageEcheancesMaintien />} />

                {/* UC26 — pièces du dossier (DS14) */}
                <Route path="/parcours/mes-pieces" element={<PagePiecesDossier />} />

                {/* ── Lot 3 : banque de questions et évaluations ────────── */}

                {/* UC13 — gérer la banque de questions (DS07) */}
                <Route
                    path="/evaluations/questions"
                    element={
                        <RouteProtegee roles={['evaluateur']}>
                            <PageBanqueQuestions />
                        </RouteProtegee>
                    }
                />

                {/* UC14 — générer une évaluation (DS08) */}
                <Route
                    path="/evaluations/generer"
                    element={
                        <RouteProtegee roles={['evaluateur']}>
                            <PageGenerationEvaluation />
                        </RouteProtegee>
                    }
                />

                {/* ── Lot 4 : composition et correction ─────────────────── */}

                {/* UC15 — composer une évaluation (DS09) */}
                <Route path="/evaluations/mes-evaluations" element={<PageMesEvaluations />} />
                <Route path="/evaluations/composer/:id" element={<PageComposition />} />

                {/* UC18 — consulter ses notes */}
                <Route path="/evaluations/mes-notes" element={<PageMesNotes />} />

                {/* UC16, UC17 — valider la correction, donner un avis */}
                <Route path="/evaluations/corrections" element={<PageCorrections />} />

                {/* ── Lot 5 : cours ─────────────────────────────────────── */}

                {/* UC19 — déposer un cours (DS18) */}
                <Route
                    path="/cours/depot"
                    element={
                        <RouteProtegee roles={['instructeur']}>
                            <PageDepotCours />
                        </RouteProtegee>
                    }
                />

                {/* UC20 — consulter les cours */}
                <Route path="/cours" element={<PageCours />} />

                {/* ── Lot 6 : documents ─────────────────────────────────── */}

                {/* UC21 — produire un document (DS12) */}
                <Route
                    path="/documents/produire"
                    element={
                        <RouteProtegee roles={['mentor', 'evaluateur', 'instructeur']}>
                            <PageProductionDocuments />
                        </RouteProtegee>
                    }
                />

                {/* UC22 — valider ou rejeter un document (DS13) */}
                <Route
                    path="/documents/a-valider"
                    element={
                        <RouteProtegee roles={['chefUnite', 'responsable']}>
                            <PageValidationDocuments />
                        </RouteProtegee>
                    }
                />

                {/* UC25 — télécharger un document validé (RG17) */}
                <Route path="/documents" element={<PageMesDocuments />} />

                {/* ── Lot 7 : carnet ARCEP ──────────────────────────────── */}

                {/* UC23 — consigner une activité (DS15) */}
                <Route path="/carnet/mon-carnet" element={<PageMonCarnet />} />

                {/* UC24 — valider le carnet ARCEP (DS16) */}
                <Route
                    path="/carnet/a-viser"
                    element={
                        <RouteProtegee roles={['chefUnite']}>
                            <PageValidationCarnets />
                        </RouteProtegee>
                    }
                />

                {/* Réglages — profil, mot de passe, apparence.
                    Ouverte à tout utilisateur connecté : chacun n'y modifie
                    que ses propres champs. */}
                <Route path="/mes-reglages" element={<PageReglages />} />

                {/* Paramétrage de l'application — réservé à l'administrateur.
                    Les valeurs métier étaient en dur dans le code : les régler
                    ici évite un redéploiement à chaque révision du règlement. */}
                <Route
                    path="/comptes/parametres"
                    element={
                        <RouteProtegee roles={['administrateur']}>
                            <PageParametres />
                        </RouteProtegee>
                    }
                />

                {/* UC5 — journal des connexions */}
                <Route
                    path="/comptes/journal"
                    element={
                        <RouteProtegee roles={['administrateur']}>
                            <PageJournal />
                        </RouteProtegee>
                    }
                />

                {/* Adresse inconnue. La route est **dans** la mise en page :
                    l'écran garde la barre latérale et la barre du haut, et
                    l'utilisateur repart d'un clic au lieu de se retrouver sur
                    une page nue. Sans session, `RouteProtegee` l'emmène
                    d'abord à la connexion, ce qui est le bon ordre. */}
                <Route path="*" element={<NotFoundPage />} />
            </Route>
        </Routes>
    )
}

export default function App() {
    return (
        <ThemeProvider>
            <AuthProvider>
                <ConfirmationProvider>
                    <Routage />
                </ConfirmationProvider>
            </AuthProvider>
        </ThemeProvider>
    )
}
