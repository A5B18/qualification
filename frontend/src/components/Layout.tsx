import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'

import { useAuth } from '../store/authContextValue'
import type { LibelleRole } from '../types'
import { INTITULES_ROLES } from '../types'

/**
 * Mise en page commune aux écrans authentifiés.
 *
 * Le menu n'affiche que les entrées correspondant aux rôles détenus : c'est
 * un confort d'affichage, le contrôle d'accès réel est appliqué côté serveur
 * par `role_requis()` (ENF2).
 *
 * LOT 1 : seules les entrées des écrans UC2 à UC5 sont présentes. Les entrées
 * des lots 2 à 7 seront ajoutées à leur lot.
 */

interface EntreeMenu {
    chemin: string
    libelle: string
    /** Rôles autorisés ; vide = tout utilisateur connecté. */
    roles: LibelleRole[]
}

const MENU: EntreeMenu[] = [
    { chemin: '/tableau-de-bord', libelle: 'Tableau de bord', roles: [] },
    { chemin: '/comptes/utilisateurs', libelle: 'Comptes et dossiers', roles: ['administrateur'] },
    { chemin: '/comptes/unites', libelle: 'Unités', roles: ['administrateur'] },
    { chemin: '/comptes/journal', libelle: 'Journal des connexions', roles: ['administrateur'] },
]

export default function Layout() {
    const { utilisateur, deconnexion, aUnDesRoles } = useAuth()
    const naviguer = useNavigate()
    const [menuOuvert, setMenuOuvert] = useState(false)

    const entreesVisibles = MENU.filter(
        (entree) => entree.roles.length === 0 || aUnDesRoles(...entree.roles),
    )

    async function seDeconnecter() {
        await deconnexion()
        naviguer('/connexion', { replace: true })
    }

    return (
        <div className="min-h-screen bg-slate-100 flex flex-col">
            <header className="bg-blue-900 text-white">
                <div className="mx-auto max-w-7xl px-4 py-3 flex items-center justify-between gap-4">
                    <div className="flex items-center gap-3">
                        <button
                            type="button"
                            onClick={() => setMenuOuvert((ouvert) => !ouvert)}
                            aria-expanded={menuOuvert}
                            aria-label="Afficher le menu"
                            className="sm:hidden rounded border border-blue-700 px-2 py-1 text-sm"
                        >
                            Menu
                        </button>
                        <span className="font-semibold">Suivi des agents — unité QIP</span>
                    </div>

                    <div className="flex items-center gap-4 text-sm">
                        <div className="text-right hidden sm:block">
                            <div className="font-medium">{utilisateur?.nomComplet}</div>
                            <div className="text-blue-200 text-xs">
                                {utilisateur?.roles
                                    ?.map((role) => INTITULES_ROLES[role] ?? role)
                                    .join(' · ')}
                            </div>
                        </div>
                        <button
                            type="button"
                            onClick={seDeconnecter}
                            className="rounded bg-blue-800 hover:bg-blue-700 px-3 py-1.5"
                        >
                            Se déconnecter
                        </button>
                    </div>
                </div>
            </header>

            <div className="mx-auto max-w-7xl w-full flex-1 flex flex-col sm:flex-row gap-6 px-4 py-6">
                <nav
                    aria-label="Navigation principale"
                    className={`${menuOuvert ? 'block' : 'hidden'} sm:block sm:w-60 shrink-0`}
                >
                    <ul className="space-y-1">
                        {entreesVisibles.map((entree) => (
                            <li key={entree.chemin}>
                                <NavLink
                                    to={entree.chemin}
                                    onClick={() => setMenuOuvert(false)}
                                    className={({ isActive }) =>
                                        `block rounded px-3 py-2 text-sm ${
                                            isActive
                                                ? 'bg-blue-700 text-white font-medium'
                                                : 'text-slate-700 hover:bg-slate-200'
                                        }`
                                    }
                                >
                                    {entree.libelle}
                                </NavLink>
                            </li>
                        ))}
                    </ul>
                </nav>

                <main className="flex-1 min-w-0">
                    <Outlet />
                </main>
            </div>

            <footer className="text-center text-xs text-slate-500 py-4">
                ASECNA · service MIRE-I · application interne, réseau local
            </footer>
        </div>
    )
}
