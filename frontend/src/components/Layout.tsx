import { useEffect, useRef, useState, type FormEvent } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
    BadgeCheck,
    BookCheck,
    BookOpen,
    Building2,
    CalendarClock,
    CheckCheck,
    CloudUpload,
    Dices,
    FileClock,
    FilePlus2,
    Files,
    GraduationCap,
    HeartHandshake,
    Hourglass,
    LayoutDashboard,
    Library,
    LogOut,
    Medal,
    Menu,
    Moon,
    NotebookPen,
    Paperclip,
    PencilLine,
    Route,
    Search,
    Settings,
    SlidersHorizontal,
    Stamp,
    Sun,
    UserRoundPlus,
    Users,
    X,
    type LucideIcon,
} from 'lucide-react'

import { useAuth } from '../store/authContextValue'
import { useTheme } from '../store/themeContextValue'
import type { LibelleRole } from '../types'
import { INTITULES_ROLES } from '../types'
import Dropdown, { DropdownHeader, DropdownItem, DropdownSeparator } from './ui/Dropdown'

/**
 * Mise en page commune aux écrans authentifiés.
 *
 * Langage visuel adapté de TailAdmin React (MIT) — voir `NOTICE.md` : barre
 * latérale claire, en-tête à recherche, surfaces `rounded-2xl` bordées, mode
 * sombre à bascule.
 *
 * Le menu n'affiche que les entrées correspondant aux rôles détenus : c'est
 * un confort d'affichage, le contrôle d'accès réel est appliqué côté serveur
 * par `role_requis()` (ENF2).
 */

interface EntreeMenu {
    chemin: string
    libelle: string
    icone: LucideIcon
    /** Rôles autorisés ; vide = tout utilisateur connecté. */
    roles: LibelleRole[]
    /**
     * Écrans de détail atteints depuis cette entrée, et qui doivent la
     * laisser allumée. Sans cela, l'agent qui compose une évaluation ne voit
     * plus où il est dans le menu.
     */
    rattachements?: string[]
    /**
     * Écran qui montre les données de l'utilisateur connecté, et seulement
     * les siennes. L'administrateur ne les voit pas : il n'a ni parcours, ni
     * copies, ni carnet, et l'écran s'ouvrirait vide.
     */
    personnel?: boolean
}

interface Rubrique {
    titre: string
    entrees: EntreeMenu[]
}

const RUBRIQUES: Rubrique[] = [
    {
        titre: 'Général',
        entrees: [
            { chemin: '/tableau-de-bord', libelle: 'Tableau de bord', icone: LayoutDashboard, roles: [] },
        ],
    },
    {
        // ── Lot 2 : parcours de l'agent ──────────────────────────────────────
        titre: 'Parcours',
        entrees: [
            { chemin: '/parcours/mon-parcours', libelle: 'Mon parcours', icone: Route, roles: ['agent'], personnel: true },
            { chemin: '/parcours/mes-pieces', libelle: 'Mes pièces', icone: Paperclip, roles: ['agent'], personnel: true },
            { chemin: '/parcours/periodes-essai', libelle: "Périodes d'essai", icone: Hourglass, roles: ['chefUnite', 'evaluateur', 'responsable'] },
            { chemin: '/parcours/mentorats', libelle: 'Affecter un mentor', icone: UserRoundPlus, roles: ['chefUnite'] },
            { chemin: '/parcours/mes-mentorats', libelle: 'Mes mentorés', icone: HeartHandshake, roles: ['mentor'], personnel: true },
            { chemin: '/parcours/formations', libelle: 'Formations et stages', icone: GraduationCap, roles: ['instructeur', 'chefUnite', 'evaluateur'] },
            { chemin: '/parcours/resultats-eamac', libelle: 'Résultats EAMAC', icone: BadgeCheck, roles: ['evaluateur'] },
            { chemin: '/parcours/echeances', libelle: 'Échéances de maintien', icone: CalendarClock, roles: ['responsable', 'chefUnite', 'evaluateur'] },
        ],
    },
    {
        // ── Lots 3 et 4 : évaluations ────────────────────────────────────────
        titre: 'Évaluations',
        entrees: [
            { chemin: '/evaluations/questions', libelle: 'Banque de questions', icone: Library, roles: ['evaluateur'] },
            { chemin: '/evaluations/generer', libelle: 'Générer une évaluation', icone: Dices, roles: ['evaluateur'] },
            {
                chemin: '/evaluations/mes-evaluations',
                libelle: 'Mes évaluations',
                icone: PencilLine,
                roles: ['agent'],
                personnel: true,
                // L'écran de composition s'ouvre depuis cette liste.
                rattachements: ['/evaluations/composer'],
            },
            { chemin: '/evaluations/mes-notes', libelle: 'Mes notes', icone: Medal, roles: ['agent'], personnel: true },
            { chemin: '/evaluations/corrections', libelle: 'Corrections', icone: CheckCheck, roles: ['evaluateur', 'chefUnite', 'responsable'] },
        ],
    },
    {
        // ── Lots 5 à 7 : cours, documents, carnet ────────────────────────────
        titre: 'Suivi',
        entrees: [
            { chemin: '/cours', libelle: 'Cours et supports', icone: BookOpen, roles: [] },
            { chemin: '/cours/depot', libelle: 'Déposer un cours', icone: CloudUpload, roles: ['instructeur'] },
            { chemin: '/documents', libelle: 'Mes documents', icone: Files, roles: [] },
            { chemin: '/documents/produire', libelle: 'Produire un document', icone: FilePlus2, roles: ['mentor', 'evaluateur', 'instructeur'] },
            { chemin: '/documents/a-valider', libelle: 'Documents à valider', icone: Stamp, roles: ['chefUnite', 'responsable'] },
            { chemin: '/carnet/mon-carnet', libelle: 'Mon carnet ARCEP', icone: NotebookPen, roles: ['agent'], personnel: true },
            { chemin: '/carnet/a-viser', libelle: 'Carnets à viser', icone: BookCheck, roles: ['chefUnite'] },
        ],
    },
    {
        titre: 'Mon compte',
        entrees: [
            { chemin: '/mes-reglages', libelle: 'Réglages', icone: Settings, roles: [] },
        ],
    },
    {
        titre: 'Administration',
        entrees: [
            { chemin: '/comptes/utilisateurs', libelle: 'Comptes et dossiers', icone: Users, roles: ['administrateur'] },
            { chemin: '/comptes/unites', libelle: 'Unités', icone: Building2, roles: ['administrateur'] },
            { chemin: '/comptes/journal', libelle: 'Journal des connexions', icone: FileClock, roles: ['administrateur'] },
            { chemin: '/comptes/parametres', libelle: 'Paramétrage', icone: SlidersHorizontal, roles: ['administrateur'] },
        ],
    },
]

/**
 * Chemins qui doivent correspondre **exactement** pour être marqués actifs.
 *
 * `NavLink` considère actif tout lien dont le chemin préfixe l'URL courante.
 * C'est ce qu'on veut pour « Comptes et dossiers », qui doit rester allumé
 * sur la fiche d'un agent (`/comptes/utilisateurs/12`). Ce n'est pas ce
 * qu'on veut pour « Mes documents », qui s'allumait aussi sur
 * `/documents/a-valider` et `/documents/produire`.
 *
 * La distinction se calcule à partir du menu lui-même : une entrée exige une
 * correspondance exacte dès qu'une **autre entrée** se trouve sous elle. Tout
 * ajout d'entrée est donc pris en compte sans y penser.
 */
const CHEMINS_EXACTS = new Set(
    RUBRIQUES.flatMap((rubrique) => rubrique.entrees)
        .filter((entree, _indice, toutes) =>
            toutes.some((autre) => autre.chemin.startsWith(`${entree.chemin}/`)),
        )
        .map((entree) => entree.chemin),
)

/** L'écran courant est-il un détail rattaché à cette entrée de menu ? */
function estRattachee(entree: EntreeMenu, chemin: string): boolean {
    return (entree.rattachements ?? []).some(
        (prefixe) => chemin === prefixe || chemin.startsWith(`${prefixe}/`),
    )
}

/** Initiales affichées dans la pastille d'identité. */
function initiales(prenom?: string, nom?: string) {
    return `${prenom?.[0] ?? ''}${nom?.[0] ?? ''}`.toUpperCase() || '?'
}

/**
 * Recherche d'un agent.
 *
 * Elle mène à l'écran des comptes, qui sait déjà filtrer (`?recherche=`) et
 * qui restreint lui-même la liste à l'unité de l'utilisateur (RG15, ENF2).
 * Elle n'est donc proposée qu'aux rôles qui voient plus que leur propre
 * fiche : pour un agent, elle ne renverrait que lui-même.
 */
function RechercheAgent({ visible }: { visible: boolean }) {
    const naviguer = useNavigate()
    const champ = useRef<HTMLInputElement>(null)
    const [terme, setTerme] = useState('')

    // Raccourci « / » pour atteindre la recherche sans la souris.
    useEffect(() => {
        if (!visible) return
        function surTouche(evenement: KeyboardEvent) {
            const cible = evenement.target as HTMLElement | null
            const dansUnChamp = cible instanceof HTMLInputElement
                || cible instanceof HTMLTextAreaElement
                || cible?.isContentEditable
            if (evenement.key === '/' && !dansUnChamp) {
                evenement.preventDefault()
                champ.current?.focus()
            }
        }
        window.addEventListener('keydown', surTouche)
        return () => window.removeEventListener('keydown', surTouche)
    }, [visible])

    if (!visible) return null

    function rechercher(evenement: FormEvent) {
        evenement.preventDefault()
        const valeur = terme.trim()
        naviguer(
            valeur
                ? `/comptes/utilisateurs?recherche=${encodeURIComponent(valeur)}`
                : '/comptes/utilisateurs',
        )
    }

    return (
        <form onSubmit={rechercher} role="search" className="hidden md:block relative">
            <label htmlFor="recherche-agent" className="sr-only">Rechercher un agent</label>
            <Search
                size={16}
                aria-hidden="true"
                className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-faint)]"
            />
            <input
                id="recherche-agent"
                ref={champ}
                type="search"
                value={terme}
                onChange={(evenement) => setTerme(evenement.target.value)}
                placeholder="Rechercher un agent…"
                className="form-control w-64 lg:w-80 pl-9 pr-10"
            />
            <kbd
                aria-hidden="true"
                className="absolute right-3 top-1/2 -translate-y-1/2 rounded border
                           border-[var(--border)] px-1.5 text-[11px] text-[var(--text-faint)]"
            >
                /
            </kbd>
        </form>
    )
}

export default function Layout() {
    const { utilisateur, deconnexion, aUnDesRoles } = useAuth()
    const { theme, toggleTheme } = useTheme()
    const cheminCourant = useLocation().pathname
    const naviguer = useNavigate()
    const [menuOuvert, setMenuOuvert] = useState(false)

    // L'administrateur voit tous les écrans de suivi, comme le serveur l'y
    // autorise déjà (`role_requis(autoriser_administrateur=True)`). Les
    // écrans personnels font exception : ils n'afficheraient rien.
    const estAdministrateur = aUnDesRoles('administrateur')

    // RG15 — l'agent ne voit que ses propres documents ; les autres rôles
    // les voient tous. L'entrée de menu le dit, comme l'écran lui-même.
    const voitTousLesDocuments = aUnDesRoles(
        'administrateur', 'chefUnite', 'responsable',
        'mentor', 'evaluateur', 'instructeur',
    )

    const rubriquesVisibles = RUBRIQUES.map((rubrique) => ({
        ...rubrique,
        entrees: rubrique.entrees
            .filter(
                (entree) =>
                    entree.roles.length === 0
                    || aUnDesRoles(...entree.roles)
                    || (estAdministrateur && !entree.personnel),
            )
            .map((entree) =>
                entree.chemin === '/documents' && voitTousLesDocuments
                    ? { ...entree, libelle: 'Documents' }
                    : entree,
            ),
    })).filter((rubrique) => rubrique.entrees.length > 0)

    /**
     * L'administrateur voyant tous les écrans, son menu compte dix-neuf
     * entrées et sa propre rubrique — Comptes, Unités, Journal — se
     * retrouvait en dernier, sous la ligne de flottaison en 1080p. Elle
     * remonte donc juste après « Général », le reste gardant son ordre. Pour
     * les autres rôles, rien ne change : la rubrique ne leur est pas visible.
     */
    const rubriques = estAdministrateur
        ? [
            ...rubriquesVisibles.filter((r) => r.titre === 'Général'),
            ...rubriquesVisibles.filter((r) => r.titre === 'Administration'),
            ...rubriquesVisibles.filter(
                (r) => r.titre !== 'Général' && r.titre !== 'Administration',
            ),
        ]
        : rubriquesVisibles

    // RG15 — un agent sans rôle d'encadrement ne voit que sa propre fiche :
    // lui proposer une recherche d'agents n'aurait pas de sens.
    const peutChercher = aUnDesRoles(
        'administrateur', 'chefUnite', 'responsable',
        'evaluateur', 'instructeur', 'mentor',
    )

    async function seDeconnecter() {
        await deconnexion()
        naviguer('/connexion', { replace: true })
    }

    const roles = utilisateur?.roles
        ?.map((role) => INTITULES_ROLES[role] ?? role)
        .join(' · ')

    return (
        <div className="min-h-screen flex">
            {/* ── Barre latérale ─────────────────────────────────────────── */}
            <aside
                // `fixed` y compris sur grand écran : avec `lg:static`, la
                // barre revenait dans le flux et défilait avec le contenu.
                // Elle garde son propre défilement, comme dans le template.
                className={`sidebar no-print fixed inset-y-0 left-0 z-40 w-72 overflow-y-auto
                            transition-transform lg:translate-x-0
                            ${menuOuvert ? 'translate-x-0' : '-translate-x-full'}`}
            >
                <div className="sidebar-brand flex items-center gap-3 px-5 h-[70px]">
                    <img
                        src="/asecna_logo.png"
                        alt=""
                        aria-hidden="true"
                        className="w-10 h-10 object-contain shrink-0"
                    />
                    <span className="font-semibold text-[var(--text-strong)] leading-tight">
                        ASECNA
                        <span className="block text-[11px] font-normal text-[var(--text-muted)]">
                            Suivi des agents · unité QIP
                        </span>
                    </span>
                    <button
                        type="button"
                        onClick={() => setMenuOuvert(false)}
                        aria-label="Fermer le menu"
                        className="ml-auto lg:hidden text-[var(--text-muted)]"
                    >
                        <X size={18} aria-hidden="true" />
                    </button>
                </div>

                <nav aria-label="Navigation principale" className="px-3 py-4">
                    {rubriques.map((rubrique) => (
                        <div key={rubrique.titre} className="mb-5 last:mb-0">
                            <p className="sidebar-heading px-3 mb-2">{rubrique.titre}</p>
                            <ul className="space-y-0.5">
                                {rubrique.entrees.map((entree) => {
                                    const Icone = entree.icone
                                    return (
                                        <li key={entree.chemin}>
                                            <NavLink
                                                to={entree.chemin}
                                                end={CHEMINS_EXACTS.has(entree.chemin)}
                                                onClick={() => setMenuOuvert(false)}
                                                className={({ isActive }) =>
                                                    `nav-link ${
                                                        isActive || estRattachee(entree, cheminCourant)
                                                            ? 'is-active'
                                                            : ''
                                                    }`
                                                }
                                            >
                                                <Icone size={18} aria-hidden="true" className="shrink-0" />
                                                <span className="truncate">{entree.libelle}</span>
                                            </NavLink>
                                        </li>
                                    )
                                })}
                            </ul>
                        </div>
                    ))}
                </nav>
            </aside>

            {/* Voile, quand le menu est ouvert sur un petit écran */}
            {menuOuvert && (
                <button
                    type="button"
                    aria-label="Fermer le menu"
                    onClick={() => setMenuOuvert(false)}
                    className="fixed inset-0 z-30 bg-black/40 lg:hidden"
                />
            )}

            {/* ── Colonne principale ─────────────────────────────────────── */}
            {/* Le contenu est décalé de la largeur de la barre, qui ne
                participe plus au flux. */}
            <div className="flex-1 min-w-0 flex flex-col lg:ml-72">
                <header
                    className="app-header navbar-admin no-print sticky top-0 z-20 shrink-0
                               flex items-center justify-between gap-3 px-4 sm:px-6"
                >
                    <div className="flex items-center gap-3 min-w-0">
                        <button
                            type="button"
                            onClick={() => setMenuOuvert(true)}
                            aria-label="Afficher le menu"
                            className="btn btn-secondary btn-icon btn-sm lg:hidden"
                        >
                            <Menu size={18} aria-hidden="true" />
                        </button>
                        <RechercheAgent visible={peutChercher} />
                    </div>

                    <div className="flex items-center gap-2 sm:gap-3">
                        <button
                            type="button"
                            onClick={toggleTheme}
                            aria-label={
                                theme === 'dark'
                                    ? 'Passer en mode clair'
                                    : 'Passer en mode sombre'
                            }
                            title={
                                theme === 'dark'
                                    ? 'Passer en mode clair'
                                    : 'Passer en mode sombre'
                            }
                            className="btn btn-secondary btn-icon btn-sm"
                        >
                            {theme === 'dark'
                                ? <Sun size={17} aria-hidden="true" />
                                : <Moon size={17} aria-hidden="true" />}
                        </button>

                        <Dropdown
                            libelle="Mon compte"
                            largeur="md"
                            classeDeclencheur="flex items-center gap-2.5 rounded-lg px-1.5 py-1
                                               hover:bg-[var(--surface-sunken)] transition-colors"
                            declencheur={
                                <>
                                    <span
                                        aria-hidden="true"
                                        className="w-9 h-9 rounded-full grid place-items-center text-xs
                                                   font-semibold text-white bg-asecna-600 shrink-0"
                                    >
                                        {initiales(utilisateur?.prenom, utilisateur?.nom)}
                                    </span>
                                    <span className="hidden sm:block text-left min-w-0">
                                        <span className="block text-sm font-medium text-[var(--text-strong)] truncate">
                                            {utilisateur?.nomComplet}
                                        </span>
                                        <span className="block text-[11.5px] text-[var(--text-muted)] truncate">
                                            {roles}
                                        </span>
                                    </span>
                                </>
                            }
                        >
                            <DropdownHeader>
                                {utilisateur?.matricule} · {utilisateur?.identifiant}
                            </DropdownHeader>
                            <DropdownItem to="/tableau-de-bord">
                                <LayoutDashboard size={16} aria-hidden="true" className="mt-0.5 shrink-0" />
                                Tableau de bord
                            </DropdownItem>
                            <DropdownSeparator />
                            <DropdownItem onSelect={seDeconnecter} danger>
                                <LogOut size={16} aria-hidden="true" className="mt-0.5 shrink-0" />
                                Se déconnecter
                            </DropdownItem>
                        </Dropdown>
                    </div>
                </header>

                {/* La largeur est bornée : sur un écran large, une ligne de
                    tableau étirée sur 1 600 px devient pénible à suivre de
                    l'œil d'une colonne à l'autre. */}
                <main className="app-main flex-1 min-w-0 w-full max-w-screen-2xl mx-auto p-4 sm:p-6">
                    <Outlet />
                </main>

                <footer className="no-print text-center text-xs text-[var(--text-faint)] py-4">
                    ASECNA · service MIRE-I · application interne, réseau local
                </footer>
            </div>
        </div>
    )
}
