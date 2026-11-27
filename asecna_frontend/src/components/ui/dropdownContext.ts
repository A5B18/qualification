/**
 * Fermeture d'un menu déroulant — contexte.
 *
 * Séparé du composant pour deux raisons : un module de composants ne doit
 * exporter que des composants (règle `react-refresh/only-export-components`),
 * et une entrée de menu doit pouvoir se fermer elle-même sans que l'appelant
 * ait à lui passer la fonction. Le passage par propriété de rendu était en
 * outre refusé par `react-hooks/refs`, qui interdit de lire une référence
 * pendant le rendu.
 */

import { createContext, useContext } from 'react'

export const DropdownCloseContext = createContext<() => void>(() => undefined)

/** Ferme le menu déroulant qui contient l'appelant. */
export function useDropdownClose(): () => void {
    return useContext(DropdownCloseContext)
}
