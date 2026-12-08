import type { ReactNode } from 'react'
import { Inbox, type LucideIcon } from 'lucide-react'

/**
 * État vide — ce qu'on voit quand une liste n'a rien à montrer.
 *
 * Reprise du `blank-state` du template DAPPN. Une liste vide affichait
 * jusqu'ici une phrase grise au milieu d'une carte, qui ne disait ni
 * *pourquoi* c'est vide, ni *quoi faire*. Trois cas se confondaient :
 *
 *   - rien n'a encore été créé — il faut proposer l'action ;
 *   - le filtre ne ramène rien — il faut inviter à l'élargir ;
 *   - l'écran est hors du périmètre de l'utilisateur — il faut le dire.
 *
 * Le composant impose donc un titre, et accepte une action.
 */

export interface EtatVideProps {
    titre: string
    /** Pourquoi c'est vide, et ce qu'on peut y faire. */
    message?: ReactNode
    icone?: LucideIcon
    /** Bouton ou lien d'action principale. */
    action?: ReactNode
    /** Mise en page resserrée, pour une colonne étroite. */
    compact?: boolean
    /**
     * Pose l'état vide dans une carte. À utiliser quand il remplace une liste
     * de cartes : sans cela il flotte sur le fond de la page, et la liste
     * vide n'a plus le même cadre que la liste remplie.
     */
    encadre?: boolean
}

export default function EtatVide({
    titre, message, icone: Icone = Inbox, action, compact = false, encadre = false,
}: EtatVideProps) {
    // La carte apporte son propre remplissage : la hauteur est donc réduite,
    // sinon l'état vide encadré est deux fois plus haut que la liste qu'il
    // remplace. La classe utilitaire passe devant `padding` de `.card`.
    const remplissage = compact ? 'py-8 px-4' : encadre ? 'py-10 px-6' : 'py-14 px-6'

    return (
        <div
            className={`${encadre ? 'card ' : ''}flex flex-col items-center
                        text-center ${remplissage}`}
        >
            <span
                aria-hidden="true"
                className={`grid place-items-center rounded-full
                            bg-[var(--admin-surface-soft)] text-[var(--admin-muted)]
                            ${compact ? 'w-12 h-12 mb-3' : 'w-16 h-16 mb-4'}`}
            >
                <Icone size={compact ? 22 : 28} />
            </span>

            <p className={`font-bold text-[var(--admin-text)] ${compact ? 'text-sm' : ''}`}>
                {titre}
            </p>

            {message && (
                <p className="text-sm text-[var(--admin-muted)] mt-1.5 max-w-sm leading-relaxed">
                    {message}
                </p>
            )}

            {action && <div className="mt-5">{action}</div>}
        </div>
    )
}
