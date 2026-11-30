import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import Layout from './components/Layout'
import PageFicheUtilisateur from './pages/comptes/PageFicheUtilisateur'
import PageJournal from './pages/comptes/PageJournal'
import PageUnites from './pages/comptes/PageUnites'
import PageUtilisateurs from './pages/comptes/PageUtilisateurs'
import PageConnexion from './pages/connexion/PageConnexion'
import NotFoundPage from './pages/NotFoundPage'
import PageTableauDeBord from './pages/tableauDeBord/PageTableauDeBord'
import { AuthProvider } from './store/AuthContext'
import { useAuth } from './store/authContextValue'
import type { LibelleRole } from './types'

/**
 * Routage de l'application.
 *
 * Une page React par écran, conformément au dossier : la ligne de vie
 * « boundary » de chaque diagramme de séquence correspond à une page.
 *
 * LOT 1 : UC1 (connexion, tableau de bord) et UC2 à UC5. Les écrans des lots
 * 2 à 7 seront ajoutés à leur lot — les pages d'origine sont conservées dans
 * `src/pages/_a_reprendre_lots_2_a_7/`.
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

    if (chargementInitial) {
        return (
            <div className="min-h-screen flex items-center justify-center text-slate-600">
                Vérification de la session…
            </div>
        )
    }

    if (!utilisateur) {
        return <Navigate to="/connexion" replace />
    }

    // Le contrôle d'accès réel est appliqué côté serveur (ENF2) ; celui-ci
    // évite seulement d'afficher un écran qui répondrait 403.
    if (roles.length > 0 && !aUnDesRoles(...roles)) {
        return (
            <div className="bg-white rounded-lg shadow p-6">
                <h1 className="text-lg font-semibold text-slate-900">Accès refusé</h1>
                <p className="text-sm text-slate-600 mt-2">
                    Votre rôle ne vous autorise pas à consulter cet écran.
                </p>
            </div>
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

                {/* UC5 — journal des connexions */}
                <Route
                    path="/comptes/journal"
                    element={
                        <RouteProtegee roles={['administrateur']}>
                            <PageJournal />
                        </RouteProtegee>
                    }
                />
            </Route>

            <Route path="*" element={<NotFoundPage />} />
        </Routes>
    )
}

export default function App() {
    return (
        <AuthProvider>
            <Routage />
        </AuthProvider>
    )
}
