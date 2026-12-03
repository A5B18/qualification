import { useId, useState, type ReactNode } from 'react'
import { ChevronRight } from 'lucide-react'

/**
 * Accordéon — un bloc qu'on déplie.
 *
 * Reprise de l'`accordion` du template DAPPN, sans son JavaScript : l'état
 * appartient au composant React, pas au DOM.
 *
 * Employé là où le détail encombre la lecture d'ensemble : la banque de
 * questions, dont chaque entrée traîne ses deux à six propositions. Replié,
 * on parcourt trente énoncés ; déplié, on vérifie une réponse.
 *
 * Le bouton porte `aria-expanded` et `aria-controls`, et le panneau reste
 * dans le DOM quand il est fermé — ce qui permet la recherche du navigateur
 * (Ctrl+F) et évite de reconstruire le contenu à chaque ouverture.
 */

export interface AccordeonProps {
    /** Ce qui reste visible quand le bloc est replié. */
    entete: ReactNode
    children: ReactNode
    /** Ouvert au premier rendu. */
    ouvertParDefaut?: boolean
    /** Élément aligné à droite de l'en-tête, hors du bouton (actions). */
    actions?: ReactNode
}

export default function Accordeon({
    entete, children, ouvertParDefaut = false, actions,
}: AccordeonProps) {
    const [ouvert, setOuvert] = useState(ouvertParDefaut)
    const identifiant = useId()

    return (
        <div>
            <div className="flex items-center">
                <button
                    type="button"
                    onClick={() => setOuvert((valeur) => !valeur)}
                    aria-expanded={ouvert}
                    aria-controls={identifiant}
                    className="accordeon-entete min-w-0 flex-1"
                >
                    <ChevronRight
                        size={16}
                        aria-hidden="true"
                        data-ouvert={ouvert}
                        className="accordeon-chevron text-[var(--admin-muted)]"
                    />
                    <span className="min-w-0 flex-1">{entete}</span>
                </button>

                {actions && <div className="pr-4 shrink-0">{actions}</div>}
            </div>

            {/* Le panneau reste dans le DOM : la recherche du navigateur le
                trouve même replié. */}
            <div id={identifiant} hidden={!ouvert} className="accordeon-corps">
                {children}
            </div>
        </div>
    )
}
