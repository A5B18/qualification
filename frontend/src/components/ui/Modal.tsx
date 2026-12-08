import { useEffect, useRef, type ReactNode } from 'react'
import { X } from 'lucide-react'

/**
 * Boîte de dialogue — socle commun.
 *
 * Volontairement sans dépendance : pas de portail, pas de bibliothèque de
 * dialogues. Ce qu'elle garantit, et qui comptait :
 *
 *   - `Échap` ferme, le clic sur le voile aussi ;
 *   - le focus part sur le premier élément focalisable et **ne sort pas** de
 *     la boîte tant qu'elle est ouverte (piège à focus) ;
 *   - à la fermeture, le focus revient là où il était — sinon l'utilisateur
 *     au clavier se retrouve en haut de page ;
 *   - le défilement de la page est bloqué pendant l'ouverture.
 */

export interface ModalProps {
    ouvert: boolean
    titre: string
    /** Description courte, sous le titre. */
    sousTitre?: ReactNode
    /** Icône d'en-tête, et teinte du bandeau. */
    gravite?: 'normal' | 'avertissement' | 'danger'
    icone?: ReactNode
    children: ReactNode
    /** Boutons du pied ; alignés à droite. */
    actions?: ReactNode
    onFermer: () => void
    /** Largeur maximale de la boîte. */
    largeur?: 'sm' | 'md' | 'lg'
}

const LARGEURS = {
    sm: 'max-w-sm',
    md: 'max-w-md',
    lg: 'max-w-xl',
} as const

const TEINTES = {
    normal: 'bg-asecna-100 text-asecna-800',
    avertissement: 'bg-attente-100 text-attente-700',
    danger: 'bg-refus-100 text-refus-700',
} as const

export default function Modal({
    ouvert, titre, sousTitre, gravite = 'normal', icone,
    children, actions, onFermer, largeur = 'md',
}: ModalProps) {
    const boite = useRef<HTMLDivElement>(null)
    const focusPrecedent = useRef<HTMLElement | null>(null)

    useEffect(() => {
        if (!ouvert) return

        focusPrecedent.current = document.activeElement as HTMLElement | null
        const defilement = document.body.style.overflow
        document.body.style.overflow = 'hidden'

        function focalisables(): HTMLElement[] {
            if (!boite.current) return []
            return Array.from(
                boite.current.querySelectorAll<HTMLElement>(
                    'a[href], button:not([disabled]), input:not([disabled]),'
                    + ' select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
                ),
            )
        }

        // Le focus entre dans la boîte, sur le premier champ s'il y en a un.
        const premiers = focalisables()
        ;(premiers.find((e) => e.tagName === 'INPUT') ?? premiers[0])?.focus()

        function auClavier(evenement: KeyboardEvent) {
            if (evenement.key === 'Escape') {
                evenement.preventDefault()
                onFermer()
                return
            }
            if (evenement.key !== 'Tab') return

            // Piège à focus : la tabulation boucle à l'intérieur de la boîte.
            const elements = focalisables()
            if (elements.length === 0) return
            const premier = elements[0]
            const dernier = elements[elements.length - 1]
            if (evenement.shiftKey && document.activeElement === premier) {
                evenement.preventDefault()
                dernier.focus()
            } else if (!evenement.shiftKey && document.activeElement === dernier) {
                evenement.preventDefault()
                premier.focus()
            }
        }

        document.addEventListener('keydown', auClavier)
        return () => {
            document.removeEventListener('keydown', auClavier)
            document.body.style.overflow = defilement
            focusPrecedent.current?.focus()
        }
    }, [ouvert, onFermer])

    if (!ouvert) return null

    return (
        <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
            role="presentation"
        >
            {/* Voile : un clic dessus ferme la boîte. */}
            <div
                aria-hidden="true"
                onClick={onFermer}
                className="absolute inset-0 bg-asecna-950/55 backdrop-blur-[2px]"
            />

            <div
                ref={boite}
                role="dialog"
                aria-modal="true"
                aria-labelledby="titre-dialogue"
                className={`card relative w-full ${LARGEURS[largeur]} shadow-admin-lg`}
            >
                <div className="flex items-start gap-3">
                    {icone && (
                        <span
                            aria-hidden="true"
                            className={`small-box-tile ${TEINTES[gravite]}`}
                        >
                            {icone}
                        </span>
                    )}
                    <div className="flex-1 min-w-0">
                        <h2 id="titre-dialogue" className="card-title">{titre}</h2>
                        {sousTitre && (
                            <p className="text-sm text-[var(--admin-muted)] mt-1">{sousTitre}</p>
                        )}
                    </div>
                    <button
                        type="button"
                        onClick={onFermer}
                        aria-label="Fermer"
                        className="btn btn-ghost btn-sm btn-icon -mt-1 -mr-1"
                    >
                        <X size={18} aria-hidden="true" />
                    </button>
                </div>

                <div className="mt-4">{children}</div>

                {actions && (
                    <div className="flex flex-wrap justify-end gap-2 mt-5 pt-4
                                    border-t border-[var(--admin-border)]">
                        {actions}
                    </div>
                )}
            </div>
        </div>
    )
}
