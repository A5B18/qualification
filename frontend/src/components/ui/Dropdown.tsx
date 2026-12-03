/**
 * Menu déroulant — l'élément de l'en-tête TailAdmin qui manquait au socle.
 *
 * L'en-tête affichait l'identité et la déconnexion en permanence, sans menu,
 * et la cloche menait directement au registre sans montrer ce qui attendait.
 * TailAdmin regroupe cela dans trois déroulants : notifications, utilisateur,
 * et le sélecteur de thème.
 *
 * Ce composant leur donne le comportement qu'on attend d'un menu, et que
 * l'application n'avait nulle part :
 *
 *   - fermeture par Échap et par clic à l'extérieur ;
 *   - `aria-expanded` et `aria-controls` sur le déclencheur ;
 *   - le focus revient au déclencheur à la fermeture ;
 *   - une sélection ferme le menu.
 *
 * C'est le motif « disclosure navigation » des ARIA Authoring Practices, et
 * non `role="menu"` : ce dernier engage à gérer les flèches haut/bas, la
 * saisie au clavier et le piégeage du focus, que nous n'implémentons pas —
 * l'annoncer sans le tenir dessert le lecteur d'écran, qui n'entendrait plus
 * « lien » là où il y a un lien. Les entrées restent donc des liens et des
 * boutons, parcourus à la tabulation.
 *
 * Usage :
 *
 *     <Dropdown libelle="Notifications" declencheur={<Bell size={18} />}>
 *         <DropdownItem to="/workflows">3 décisions en attente</DropdownItem>
 *     </Dropdown>
 *
 * Une entrée se ferme d'elle-même : elle lit la fonction de fermeture dans
 * le contexte (`dropdownContext`), sans que l'appelant la transmette.
 */

import {
    useCallback, useEffect, useId, useRef, useState, type ReactNode,
} from 'react'
import { Link } from 'react-router-dom'

import { DropdownCloseContext, useDropdownClose } from './dropdownContext'

export interface DropdownProps {
    /** Nom accessible du déclencheur. */
    libelle: string
    /** Contenu du bouton : une icône, un avatar, un libellé. */
    declencheur: ReactNode
    /** Classes du déclencheur. */
    classeDeclencheur?: string
    /** `md` par défaut ; `lg` pour une liste de notifications. */
    largeur?: 'md' | 'lg'
    children: ReactNode
}

const LARGEURS = { md: 'w-60', lg: 'w-80' } as const

export default function Dropdown({
    libelle, declencheur, classeDeclencheur = '', largeur = 'md', children,
}: DropdownProps) {
    const [ouvert, setOuvert] = useState(false)
    const conteneur = useRef<HTMLDivElement>(null)
    const bouton = useRef<HTMLButtonElement>(null)
    const menuId = useId()

    const fermer = useCallback(() => {
        setOuvert(false)
        // Le focus revient au déclencheur : sans cela, il retombe sur le
        // document et la navigation au clavier repart du haut de la page.
        bouton.current?.focus()
    }, [])

    useEffect(() => {
        if (!ouvert) return

        const surTouche = (e: KeyboardEvent) => {
            if (e.key === 'Escape') fermer()
        }
        const surClic = (e: MouseEvent) => {
            if (!conteneur.current?.contains(e.target as Node)) setOuvert(false)
        }

        document.addEventListener('keydown', surTouche)
        document.addEventListener('mousedown', surClic)
        return () => {
            document.removeEventListener('keydown', surTouche)
            document.removeEventListener('mousedown', surClic)
        }
    }, [ouvert, fermer])

    return (
        <div ref={conteneur} className="relative">
            <button
                ref={bouton}
                type="button"
                onClick={() => setOuvert(o => !o)}
                aria-label={libelle}
                aria-expanded={ouvert}
                aria-controls={ouvert ? menuId : undefined}
                className={classeDeclencheur}
            >
                {declencheur}
            </button>

            {ouvert && (
                <div
                    id={menuId}
                    role="group"
                    aria-label={libelle}
                    className={`absolute right-0 mt-2 ${LARGEURS[largeur]} max-w-[calc(100vw-2rem)] rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-theme-lg dark:border-gray-800 dark:bg-gray-900 overflow-hidden z-50 print:hidden`}
                >
                    <DropdownCloseContext.Provider value={fermer}>
                        {children}
                    </DropdownCloseContext.Provider>
                </div>
            )}
        </div>
    )
}

/** Intitulé de section à l'intérieur d'un menu. */
export function DropdownHeader({ children }: { children: ReactNode }) {
    return (
        <p className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-[var(--text-faint)] border-b border-[var(--border)] dark:border-gray-800">
            {children}
        </p>
    )
}

/**
 * Entrée de menu : un lien de navigation, ou un bouton d'action.
 *
 * Un lien est rendu en `<Link>` — il doit s'ouvrir dans un nouvel onglet au
 * clic du milieu, ce qu'un `onClick` sur un bouton ne permet pas.
 */
export function DropdownItem({
    to, onSelect, danger = false, children,
}: {
    to?: string
    /** Action propre à l'entrée ; la fermeture est automatique. */
    onSelect?: () => void
    danger?: boolean
    children: ReactNode
}) {
    const fermer = useDropdownClose()
    const choisir = () => {
        onSelect?.()
        fermer()
    }

    const classes = [
        'w-full flex items-start gap-3 px-4 py-2.5 text-sm text-left transition-colors',
        danger
            ? 'text-danger-600 hover:bg-danger-50 dark:hover:bg-danger-950/30'
            : 'text-[var(--text)] hover:bg-[var(--surface-muted)] dark:text-gray-200 dark:hover:bg-[var(--surface)]/5',
    ].join(' ')

    if (to) {
        return (
            <Link to={to} onClick={choisir} className={classes}>
                {children}
            </Link>
        )
    }
    return (
        <button type="button" onClick={choisir} className={classes}>
            {children}
        </button>
    )
}

/** Trait de séparation entre deux groupes d'entrées. */
export function DropdownSeparator() {
    return <div role="separator" className="h-px bg-[var(--surface-sunken)] dark:bg-gray-800 dark:bg-[var(--surface)]/5" />
}
