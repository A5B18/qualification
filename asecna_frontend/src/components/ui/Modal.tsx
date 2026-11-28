/**
 * Fenêtre de dialogue — comportement unique pour toute l'application.
 *
 * Onze fenêtres étaient écrites à la main, chacune avec son propre fond, son
 * propre bouton de fermeture et ses propres marges. Aucune ne se fermait avec
 * la touche Échap, aucune ne se déclarait comme dialogue : au clavier et au
 * lecteur d'écran, elles n'étaient qu'un bloc de plus dans la page.
 *
 * Ce composant fixe une fois :
 *
 *   - `role="dialog"` + `aria-modal` + un titre lié par `aria-labelledby` ;
 *   - fermeture par Échap et par clic sur le fond ;
 *   - le focus posé dans la fenêtre à l'ouverture, et rendu à l'élément qui
 *     l'avait à la fermeture ;
 *   - le défilement de la page bloqué pendant l'ouverture, pour qu'on ne
 *     perde pas la fenêtre en faisant défiler derrière ;
 *   - une mise en page constante : titre, corps, pied d'actions.
 *
 * Usage :
 *
 *     <Modal titre="Nouvel examen" ouvert={ouvert} onClose={() => setOuvert(false)}>
 *         <form onSubmit={…}> … </form>
 *     </Modal>
 */

import { useEffect, useId, useRef, type ReactNode } from 'react'
import { X } from 'lucide-react'

export interface ModalProps {
    titre: string
    /** Phrase d'explication sous le titre. */
    description?: ReactNode
    ouvert?: boolean
    onClose: () => void
    /** `md` par défaut ; `lg` pour un formulaire à deux colonnes. */
    taille?: 'sm' | 'md' | 'lg'
    children: ReactNode
}

const TAILLES = {
    sm: 'max-w-sm',
    md: 'max-w-md',
    lg: 'max-w-2xl',
} as const

export default function Modal({
    titre, description, ouvert = true, onClose, taille = 'md', children,
}: ModalProps) {
    const panneau = useRef<HTMLDivElement>(null)
    // `useId` plutôt qu'un tirage aléatoire : identifiant stable entre les
    // rendus, et identique côté serveur si l'application est rendue ainsi.
    const titreId = useId()

    useEffect(() => {
        if (!ouvert) return

        const actifAvant = document.activeElement as HTMLElement | null

        const surTouche = (e: KeyboardEvent) => {
            if (e.key === 'Escape') {
                e.stopPropagation()
                onClose()
            }
        }
        document.addEventListener('keydown', surTouche)

        // Le premier champ saisissable, ou le panneau lui-même : on ne laisse
        // pas le focus derrière, dans la page masquée.
        const premier = panneau.current?.querySelector<HTMLElement>(
            'input:not([type="hidden"]), textarea, select, button:not([data-fermeture])',
        )
        ;(premier ?? panneau.current)?.focus()

        const defilementAvant = document.body.style.overflow
        document.body.style.overflow = 'hidden'

        return () => {
            document.removeEventListener('keydown', surTouche)
            document.body.style.overflow = defilementAvant
            actifAvant?.focus?.()
        }
    }, [ouvert, onClose])

    if (!ouvert) return null

    return (
        <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 print:hidden"
            // Un clic sur le fond ferme ; un clic dans le panneau ne remonte
            // pas jusqu'ici (voir `stopPropagation` ci-dessous).
            onClick={onClose}
        >
            <div
                ref={panneau}
                role="dialog"
                aria-modal="true"
                aria-labelledby={titreId}
                tabIndex={-1}
                onClick={(e) => e.stopPropagation()}
                className={`bg-white rounded-2xl shadow-2xl w-full dark:bg-gray-900 ${TAILLES[taille]} max-h-[90vh] overflow-y-auto focus:outline-none`}
            >
                <div className="flex items-start justify-between gap-4 p-6 pb-4">
                    <div>
                        <h3 id={titreId} className="text-lg font-bold text-gray-900 dark:text-white">
                            {titre}
                        </h3>
                        {description && (
                            <p className="text-sm text-gray-500 mt-1">{description}</p>
                        )}
                    </div>
                    <button
                        onClick={onClose}
                        data-fermeture
                        aria-label="Fermer la fenêtre"
                        className="p-1 rounded-lg text-gray-400 hover:bg-gray-100 shrink-0 dark:hover:bg-white/10"
                    >
                        <X size={18} aria-hidden="true" />
                    </button>
                </div>
                <div className="px-6 pb-6">{children}</div>
            </div>
        </div>
    )
}

/**
 * Pied d'actions d'une fenêtre : « Annuler » à gauche, action principale à
 * droite, toujours au même endroit.
 */
export function ModalActions({ children }: { children: ReactNode }) {
    return <div className="flex gap-3 justify-end pt-4">{children}</div>
}
