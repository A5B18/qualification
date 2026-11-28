import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../store/authContextValue'
import {
    LayoutDashboard, Users, ClipboardList, BookOpen,
    BookMarked, GraduationCap, FileText, Building2,
    LogOut, Award, Menu, X, ShieldCheck,
    Bell, Moon, Sun, ShieldAlert, UserCog, UserCircle, GitPullRequestArrow,
    type LucideIcon,
    ChevronDown, ImagePlus, Search,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { authApi, workflowsApi } from '../api'
import { apiErrorMessage } from '../api/client'
import { detectRole, hasAnyRole } from '../utils/roles'
import type { ApprovalWorkflow } from '../types'
import Dropdown, { DropdownHeader, DropdownItem, DropdownSeparator } from './ui/Dropdown'
import { useToast } from './ui/toastContext'
import { useTheme } from '../store/themeContextValue'

// ─── Définition des menus par rôle ──────────────────────────────────────────

type NavItem = { to: string; label: string; icon: LucideIcon }

const NAV_ADMIN: NavItem[] = [
    { to: '/dashboard', label: 'Tableau de bord', icon: LayoutDashboard },
    { to: '/agents', label: 'Agents', icon: Users },
    { to: '/units', label: 'Unités', icon: Building2 },
    { to: '/probation', label: 'Probation', icon: ClipboardList },
    { to: '/mentoring', label: 'Mentorat', icon: BookOpen },
    { to: '/arcep', label: 'Carnet ARCEP', icon: BookMarked },
    { to: '/evaluations', label: 'Évaluations', icon: Award },
    { to: '/reports', label: 'Rapports', icon: FileText },
    { to: '/training', label: 'Formations', icon: GraduationCap },
    { to: '/training/maintenances', label: 'Maintien QF', icon: ShieldCheck },
    // Ces deux ecrans existaient cote API mais n'etaient atteignables que par
    // l'admin Django ou Swagger.
    { to: '/workflows', label: 'Approbations', icon: GitPullRequestArrow },
    { to: '/users', label: 'Comptes & roles', icon: UserCog },
    { to: '/audit', label: 'Journal d\'audit', icon: ShieldAlert },
]

const NAV_UNIT_CHIEF: NavItem[] = [
    { to: '/dashboard', label: 'Tableau de bord', icon: LayoutDashboard },
    { to: '/agents', label: 'Mon équipe', icon: Users },
    { to: '/probation', label: 'Probations', icon: ClipboardList },
    { to: '/mentoring', label: 'Mentorat', icon: BookOpen },
    { to: '/arcep', label: 'Carnets ARCEP', icon: BookMarked },
    { to: '/evaluations', label: 'Évaluations', icon: Award },
    { to: '/reports', label: 'Rapports', icon: FileText },
    { to: '/workflows', label: 'Approbations', icon: GitPullRequestArrow },
]

const NAV_APPROVER: NavItem[] = [
    { to: '/dashboard', label: 'Tableau de bord', icon: LayoutDashboard },
    // Le registre transversal est l'ecran principal de l'approbateur : il y
    // voit d'un coup tout ce qui attend sa decision, tous modules confondus.
    { to: '/workflows', label: 'Approbations', icon: GitPullRequestArrow },
    { to: '/reports', label: 'Rapports à approuver', icon: FileText },
    { to: '/mentoring', label: 'Mentorats soumis', icon: BookOpen },
    { to: '/evaluations', label: 'Évaluations', icon: Award },
]

const NAV_EVALUATOR: NavItem[] = [
    { to: '/dashboard', label: 'Tableau de bord', icon: LayoutDashboard },
    { to: '/evaluations', label: 'Évaluations', icon: Award },
    { to: '/probation', label: 'Probations', icon: ClipboardList },
    { to: '/training/maintenances', label: 'Maintien QF', icon: ShieldCheck },
    { to: '/agents', label: 'Agents', icon: Users },
]

const NAV_MENTOR: NavItem[] = [
    { to: '/dashboard', label: 'Tableau de bord', icon: LayoutDashboard },
    { to: '/mentoring', label: 'Mes mentorats', icon: BookOpen },
    { to: '/reports', label: 'Rapports', icon: FileText },
    { to: '/agents', label: 'Agents', icon: Users },
]

const NAV_INSTRUCTOR: NavItem[] = [
    { to: '/dashboard', label: 'Tableau de bord', icon: LayoutDashboard },
    { to: '/training', label: 'Formations & Cours', icon: GraduationCap },
    { to: '/training/maintenances', label: 'Maintien QF', icon: ShieldCheck },
    { to: '/agents', label: 'Stagiaires', icon: Users },
]

const NAV_AGENT: NavItem[] = [
    { to: '/dashboard', label: 'Mon tableau de bord', icon: LayoutDashboard },
    { to: '/probation', label: 'Ma probation', icon: ClipboardList },
    { to: '/mentoring', label: 'Mon mentorat', icon: BookOpen },
    { to: '/arcep', label: 'Mon carnet ARCEP', icon: BookMarked },
    { to: '/evaluations', label: 'Mes évaluations', icon: Award },
    { to: '/reports', label: 'Mes rapports', icon: FileText },
    { to: '/training', label: 'Formations', icon: GraduationCap },
]

// ─── Helpers ──────────────────────────────────────────────────────────────────

function getNavItems(role: string): NavItem[] {
    switch (role) {
        case 'admin': return NAV_ADMIN
        case 'unit_chief': return NAV_UNIT_CHIEF
        case 'approver': return NAV_APPROVER
        case 'evaluator': return NAV_EVALUATOR
        case 'mentor': return NAV_MENTOR
        case 'instructor': return NAV_INSTRUCTOR
        default: return NAV_AGENT
    }
}

const ROLE_LABELS: Record<string, string> = {
    admin: 'Administrateur',
    unit_chief: "Chef d'unité",
    approver: 'Approbateur',
    evaluator: 'Évaluateur',
    mentor: 'Mentor',
    instructor: 'Instructeur',
    agent: 'Agent',
}

/**
 * Une teinte distincte par role : la pastille du menu lateral est le seul
 * repere permanent du role avec lequel on est connecte.
 *
 * Approbateur et mentor se sont retrouves de la meme couleur lors de la
 * refonte de la palette — l'un etait indigo, l'autre bleu, deux familles
 * fusionnees depuis en `info`. Le mentor passe au vert, qui restait libre.
 */
const ROLE_COLORS: Record<string, string> = {
    admin: 'bg-danger-500/20 text-danger-300',
    unit_chief: 'bg-asecna-500/20 text-asecna-300',
    approver: 'bg-info-500/20 text-info-300',
    evaluator: 'bg-warning-500/20 text-warning-300',
    mentor: 'bg-success-500/20 text-success-300',
    instructor: 'bg-accent-500/20 text-accent-300',
    agent: 'bg-gray-500/20 text-gray-300',
}

// ─── Composant Layout ────────────────────────────────────────────────────────

/**
 * Déroulant des décisions en attente.
 *
 * Cette cloche n'était qu'un décor : aucun gestionnaire, et une pastille
 * rouge allumée en permanence qui annonçait des notifications inexistantes.
 * Elle liste désormais ce qui attend réellement une décision — le déroulant
 * de notifications de TailAdmin, avec de vraies lignes du registre.
 *
 * `GET /workflows/pending/` est réservé aux décideurs : on ne l'interroge
 * donc que pour eux, sinon chaque agent recevrait un 403 à chaque chargement
 * de page. Pour les autres, la cloche reste muette plutôt qu'absente — la
 * barre garde la même disposition d'un rôle à l'autre.
 */
function DecisionsEnAttente() {
    const { user } = useAuth()
    const peutDecider = hasAnyRole(user, 'APPROVER', 'UNIT_CHIEF')

    const { data } = useQuery<{ count: number; results: ApprovalWorkflow[] }>({
        queryKey: ['workflows-pending-count'],
        queryFn: () => workflowsApi.pending().then(r => r.data),
        enabled: peutDecider,
        // Le registre bouge au fil des soumissions des autres : on rafraîchit
        // à l'intervalle le plus long qui reste utile.
        refetchInterval: 60_000,
    })

    const count = peutDecider ? (data?.count ?? 0) : 0
    const lignes = (data?.results ?? []).slice(0, 5)
    const libelle = count === 0
        ? 'Aucune décision en attente'
        : `${count} décision${count > 1 ? 's' : ''} en attente`

    const classeCloche = 'w-11 h-11 flex items-center justify-center rounded-lg border border-gray-200 dark:border-gray-800 text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-white/5 transition-colors relative'

    // Sans habilitation à décider, la cloche ne s'ouvre pas : un menu vide
    // vaut moins qu'un bouton franchement inerte, qui dit pourquoi.
    if (!peutDecider) {
        return (
            <button
                type="button"
                disabled
                title="Les décisions sont réservées aux chefs d'unité et aux approbateurs."
                aria-label="Décisions en attente"
                className={`${classeCloche} disabled:cursor-default disabled:opacity-60`}
            >
                <Bell size={18} aria-hidden="true" />
            </button>
        )
    }

    return (
        <Dropdown
            libelle={libelle}
            largeur="lg"
            classeDeclencheur={classeCloche}
            declencheur={
                <>
                    <Bell size={18} aria-hidden="true" />
                    {count > 0 && (
                        <span className="absolute -top-1 -right-1 min-w-[1.15rem] h-[1.15rem] px-1 flex items-center justify-center rounded-full bg-danger-600 text-white text-[10px] font-semibold">
                            {count > 9 ? '9+' : count}
                        </span>
                    )}
                </>
            }
        >
            <DropdownHeader>{libelle}</DropdownHeader>

            {lignes.length === 0 ? (
                <p className="px-4 py-5 text-sm text-gray-400">
                    Rien n'attend votre décision.
                </p>
            ) : (
                lignes.map(entree => (
                    <DropdownItem
                        key={entree.id}
                        to={entree.target?.route && !entree.target.deleted
                            ? entree.target.route
                            : '/workflows'}
                    >
                        <GitPullRequestArrow size={16} className="mt-0.5 shrink-0 text-gray-400" aria-hidden="true" />
                        <span className="min-w-0">
                            <span className="block truncate">
                                {entree.target?.label ?? `Objet #${entree.object_id}`}
                            </span>
                            <span className="block text-xs text-gray-400">
                                {entree.module_label ?? 'Soumission'}
                                {entree.submitted_by_name && ` · ${entree.submitted_by_name}`}
                            </span>
                        </span>
                    </DropdownItem>
                ))
            )}

            {count > lignes.length && (
                <>
                    <DropdownSeparator />
                    <DropdownItem to="/workflows">
                        <span className="text-asecna-700 dark:text-asecna-400 font-medium">
                            Voir les {count} décisions du registre
                        </span>
                    </DropdownItem>
                </>
            )}
        </Dropdown>
    )
}

/**
 * Bascule clair / sombre.
 *
 * Le mode sombre est la signature de TailAdmin, et l'application n'en avait
 * aucun. Le libellé dit ce que le bouton va faire, pas l'état courant : un
 * bouton annonce son action.
 */
function BasculeTheme() {
    const { theme, toggleTheme } = useTheme()
    const versSombre = theme === 'light'

    return (
        <button
            onClick={toggleTheme}
            title={versSombre ? 'Passer en mode sombre' : 'Passer en mode clair'}
            aria-label={versSombre ? 'Passer en mode sombre' : 'Passer en mode clair'}
            className="w-9 h-9 flex items-center justify-center rounded-xl text-gray-400 hover:text-gray-700 hover:bg-gray-100 dark:hover:text-gray-100 dark:hover:bg-white/5 transition-colors dark:hover:bg-white/10 dark:hover:text-gray-200"
        >
            {versSombre
                ? <Moon size={18} aria-hidden="true" />
                : <Sun size={18} aria-hidden="true" />}
        </button>
    )
}

/**
 * Recherche d'écrans — le champ de l'en-tête TailAdmin, rendu utile.
 *
 * Chez TailAdmin, ce champ est décoratif : il ne cherche rien. Un contrôle
 * qui ne fait rien est précisément ce que ce projet vient de corriger
 * partout, donc celui-ci navigue réellement — il filtre les écrans du menu
 * de l'utilisateur et s'y rend.
 *
 * `Ctrl+K` (ou `⌘K`) y pose le focus, comme dans le template.
 */
function RechercheEcrans({ items }: { items: NavItem[] }) {
    const navigate = useNavigate()
    const champ = useRef<HTMLInputElement>(null)
    const [terme, setTerme] = useState('')
    const [ouvert, setOuvert] = useState(false)

    useEffect(() => {
        const surTouche = (e: KeyboardEvent) => {
            if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
                e.preventDefault()
                champ.current?.focus()
            }
        }
        document.addEventListener('keydown', surTouche)
        return () => document.removeEventListener('keydown', surTouche)
    }, [])

    const normaliser = (texte: string) =>
        texte.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')

    const resultats = terme.trim()
        ? items.filter(item => normaliser(item.label).includes(normaliser(terme))).slice(0, 6)
        : []

    const aller = (to: string) => {
        navigate(to)
        setTerme('')
        setOuvert(false)
        champ.current?.blur()
    }

    return (
        <div className="relative hidden sm:block flex-1 max-w-md">
            <Search
                size={16}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none"
                aria-hidden="true"
            />
            <input
                ref={champ}
                type="search"
                value={terme}
                onChange={(e) => { setTerme(e.target.value); setOuvert(true) }}
                onFocus={() => setOuvert(true)}
                onBlur={() => window.setTimeout(() => setOuvert(false), 120)}
                onKeyDown={(e) => {
                    if (e.key === 'Escape') { setTerme(''); champ.current?.blur() }
                    if (e.key === 'Enter' && resultats[0]) aller(resultats[0].to)
                }}
                placeholder="Rechercher un écran…"
                aria-label="Rechercher un écran"
                className="form-control pl-9 pr-14"
            />
            <kbd
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[10px] font-medium text-gray-400 border border-gray-200 dark:border-gray-700 rounded px-1.5 py-0.5 pointer-events-none dark:border-gray-800"
                aria-hidden="true"
            >
                Ctrl K
            </kbd>

            {ouvert && terme.trim() !== '' && (
                <div className="absolute left-0 right-0 mt-2 rounded-2xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 shadow-theme-lg overflow-hidden z-50">
                    {resultats.length === 0 ? (
                        <p className="px-4 py-3 text-sm text-gray-400">
                            Aucun écran ne correspond à « {terme} ».
                        </p>
                    ) : (
                        resultats.map(({ to, label, icon: Icon }) => (
                            <button
                                key={to}
                                type="button"
                                onMouseDown={() => aller(to)}
                                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-left text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-white/5"
                            >
                                <Icon size={15} className="text-gray-400 shrink-0" aria-hidden="true" />
                                {label}
                            </button>
                        ))
                    )}
                </div>
            )}
        </div>
    )
}

export default function Layout() {
    const { user, logout, updateUser } = useAuth()
    const navigate = useNavigate()
    const [sidebarOpen, setSidebarOpen] = useState(true)
    const fileInputRef = useRef<HTMLInputElement>(null)
    const [isUploading, setIsUploading] = useState(false)
    const { notify, notifyError } = useToast()

    const handlePhotoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return

        setIsUploading(true)
        const formData = new FormData()
        formData.append('photo', file)

        try {
            const res = await authApi.updateMe(formData)
            updateUser({ photo: res.data.photo })
            notify('Photo de profil mise à jour')
        } catch (error) {
            // `alert()` bloquait la page et ne disait pas ce qui avait échoué ;
            // le message du serveur est plus utile que « Erreur ».
            notifyError(apiErrorMessage(error, "La photo n'a pas pu être enregistrée."))
        } finally {
            setIsUploading(false)
            if (fileInputRef.current) {
                fileInputRef.current.value = ''
            }
        }
    }

    const role = detectRole(user)
    const navItems = getNavItems(role)

    const handleLogout = () => {
        logout()
        navigate('/login')
    }

    const initials = user ? `${user.first_name?.[0] ?? ''}${user.last_name?.[0] ?? ''}`.toUpperCase() : 'U'

    return (
        <div className="flex h-screen overflow-hidden" style={{ background: 'var(--page)' }}>
            {/* ── Sidebar ──────────────────────────────────────────────── */}
            {/* Barre latérale : les classes viennent du thème (`sidebar`,
                `sidebar-brand`, `nav-link`), pas d'utilitaires recopiés ici —
                une retouche du thème s'applique alors partout. */}
            <aside className={`${sidebarOpen ? 'w-60' : 'w-16'} sidebar flex flex-col transition-all duration-300 flex-shrink-0`}>
                {/* Logo */}
                <div className="sidebar-brand h-16 flex items-center px-4">
                    {sidebarOpen ? (
                        <div className="flex items-center gap-3 min-w-0">
                            <div className="w-8 h-8 rounded-lg overflow-hidden bg-asecna-700 flex-shrink-0 flex items-center justify-center">
                                <img src="/asecna_logo.png" alt="ASECNA" className="w-full h-full object-cover"
                                    onError={e => { (e.target as HTMLImageElement).style.display = 'none' }} />
                                <span className="text-white font-bold text-sm">A</span>
                            </div>
                            <div className="min-w-0">
                                <div className="font-bold text-sm text-gray-900 dark:text-white tracking-wide">ASECNA</div>
                                <div className="text-[11px] text-gray-400 truncate">
                                    Gestion du parcours des agents
                                </div>
                            </div>
                        </div>
                    ) : (
                        <div className="w-8 h-8 rounded-lg bg-asecna-700 flex items-center justify-center mx-auto overflow-hidden">
                            <img src="/asecna_logo.png" alt="A" className="w-full h-full object-cover"
                                onError={e => { (e.target as HTMLImageElement).style.display = 'none' }} />
                            <span className="text-white font-bold text-sm">A</span>
                        </div>
                    )}
                </div>

                {/* Badge rôle */}
                {sidebarOpen && (
                    <div className="px-4 pt-3 pb-1">
                        <span className={`inline-block text-xs font-medium px-2 py-0.5 rounded-full ${ROLE_COLORS[role]}`}>
                            {ROLE_LABELS[role]}
                        </span>
                    </div>
                )}

                {/* Navigation */}
                <nav className="flex-1 py-2 px-2 overflow-y-auto overflow-x-hidden space-y-0.5"
                    aria-label="Navigation principale">
                    {sidebarOpen && (
                        <p className="sidebar-heading px-2 pt-1 pb-2">Navigation</p>
                    )}
                    {navItems.map(({ to, label, icon: Icon }) => (
                        <NavLink
                            key={to}
                            to={to}
                            end
                            className={({ isActive }) => `nav-link ${isActive ? 'is-active' : ''}`}
                            title={!sidebarOpen ? label : undefined}
                        >
                            <Icon size={17} className="flex-shrink-0" aria-hidden="true" />
                            {/* Barre repliee : l'intitule reste dans le document
                                plutot que d'etre retire. Sans lui, le nom
                                accessible du lien ne tenait qu'a l'infobulle,
                                que le lecteur d'ecran n'annonce qu'en dernier
                                recours et que le clavier seul n'ouvre pas. */}
                            <span className={sidebarOpen ? 'truncate' : 'sr-only'}>{label}</span>
                        </NavLink>
                    ))}
                </nav>

                {/* Profil + déconnexion */}
                {/* Le pied de la barre latérale portait l'identité, le
                    changement de photo et la déconnexion. Les trois sont
                    désormais dans le menu « Mon compte » de l'en-tête, qui
                    reste atteignable même barre latérale repliée — là où ce
                    pied ne montrait plus qu'une icône muette. TailAdmin place
                    d'ailleurs le compte dans l'en-tête, pas dans la barre. */}
            </aside>

            {/* ── Zone principale ────────────────────────────────────── */}
            <div className="flex-1 flex flex-col overflow-hidden">

                {/* Topbar professionnelle */}
                {/* `app-header` / `app-main` : repères pour les règles d'impression
                    (cf. le bloc @media print de src/index.css). */}
                {/*
                  En-tête : l'anatomie de TailAdmin — bascule de la barre
                  latérale, recherche, puis à droite le thème, les
                  notifications et le menu utilisateur. L'identité et la
                  déconnexion étaient auparavant affichées en permanence,
                  sans menu.
                */}
                <header className="app-header sticky top-0 z-40 h-16 bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800 flex items-center px-4 sm:px-6 gap-3 flex-shrink-0">
                    <button
                        onClick={() => setSidebarOpen(!sidebarOpen)}
                        aria-label={sidebarOpen ? 'Replier le menu' : 'Déplier le menu'}
                        aria-expanded={sidebarOpen}
                        className="w-11 h-11 flex items-center justify-center rounded-lg border border-gray-200 dark:border-gray-800 text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-white/5 transition-colors shrink-0"
                    >
                        {sidebarOpen ? <X size={18} aria-hidden="true" /> : <Menu size={18} aria-hidden="true" />}
                    </button>

                    <RechercheEcrans items={navItems} />

                    <div className="flex-1" />

                    <BasculeTheme />
                    <DecisionsEnAttente />

                    {/* Menu utilisateur */}
                    <input
                        type="file"
                        ref={fileInputRef}
                        onChange={handlePhotoUpload}
                        accept="image/*"
                        className="hidden"
                    />
                    <Dropdown
                        libelle="Mon compte"
                        largeur="md"
                        classeDeclencheur="flex items-center gap-2.5 pl-1 pr-2 py-1 rounded-xl hover:bg-gray-50 dark:hover:bg-white/5 transition-colors"
                        declencheur={
                            <>
                                <span className="w-9 h-9 rounded-full bg-asecna-600 flex items-center justify-center text-white text-sm font-bold overflow-hidden shrink-0">
                                    {user?.photo
                                        ? <img src={user.photo} alt="" className="w-full h-full object-cover" />
                                        : <span className="select-none">{initials}</span>}
                                </span>
                                {user && (
                                    <span className="hidden lg:block leading-tight text-left">
                                        <span className="block text-sm font-medium text-gray-800 dark:text-gray-100">
                                            {user.first_name} {user.last_name}
                                        </span>
                                        <span className="block text-xs text-gray-400">{ROLE_LABELS[role]}</span>
                                    </span>
                                )}
                                <ChevronDown size={15} className="text-gray-400 hidden lg:block" aria-hidden="true" />
                            </>
                        }
                    >
                        <DropdownHeader>
                            {user ? `${user.first_name} ${user.last_name}` : 'Mon compte'}
                        </DropdownHeader>
                        <DropdownItem to="/profile">
                            <UserCircle size={16} className="mt-0.5 shrink-0 text-gray-400" aria-hidden="true" />
                            <span>
                                Mon profil
                                <span className="block text-xs text-gray-400">
                                    Coordonnées et mot de passe
                                </span>
                            </span>
                        </DropdownItem>
                        <DropdownItem onSelect={() => fileInputRef.current?.click()}>
                            <ImagePlus size={16} className="mt-0.5 shrink-0 text-gray-400" aria-hidden="true" />
                            <span>
                                Changer ma photo
                                {isUploading && (
                                    <span className="block text-xs text-gray-400">Envoi en cours…</span>
                                )}
                            </span>
                        </DropdownItem>
                        <DropdownSeparator />
                        <DropdownItem danger onSelect={handleLogout}>
                            <LogOut size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
                            Déconnexion
                        </DropdownItem>
                    </Dropdown>
                </header>

                {/* Contenu de la page */}
                <main className="app-main flex-1 overflow-y-auto p-6">
                    <Outlet />
                </main>
            </div>
        </div>
    )
}
