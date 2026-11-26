/**
 * Rendre une ligne ou une carte atteignable au clavier.
 *
 * Quatre éléments de l'application réagissaient au clic sans être des
 * boutons : une ligne du tableau des agents, une carte de session, une ligne
 * d'unité. À la souris ils fonctionnaient ; au clavier ils n'existaient pas,
 * et un lecteur d'écran n'annonçait rien d'actionnable.
 *
 * Un `<button>` serait la bonne balise, mais on ne peut pas enrober un
 * `<tr>` ni y imbriquer des boutons d'action. Ce lot d'attributs donne donc à
 * l'élément ce qui lui manquait : un rôle, une place dans l'ordre de
 * tabulation, et l'activation par Entrée ou Espace — exactement ce qu'un
 * bouton fait.
 *
 * Usage :
 *
 *     <tr {...clickableRow(() => navigate(`/agents/${id}`), `Ouvrir la fiche de ${nom}`)}>
 */

import type { KeyboardEvent } from 'react'

export function clickableRow(action: () => void, libelle: string) {
    return {
        role: 'button' as const,
        tabIndex: 0,
        'aria-label': libelle,
        onClick: action,
        onKeyDown: (e: KeyboardEvent) => {
            // Entrée et Espace : les deux touches qu'un bouton accepte.
            if (e.key === 'Enter' || e.key === ' ') {
                // Espace défile la page par défaut : on l'en empêche, sans
                // quoi activer la ligne ferait sauter la vue.
                e.preventDefault()
                action()
            }
        },
    }
}

/**
 * Variante pour un conteneur qui porte **aussi** des boutons d'action.
 *
 * L'activation ne part que de l'élément lui-même : sans ce test, cliquer un
 * bouton à l'intérieur déclencherait les deux actions.
 */
export function clickableCard(action: () => void, libelle: string) {
    const base = clickableRow(action, libelle)
    return {
        ...base,
        onKeyDown: (e: KeyboardEvent) => {
            if (e.target !== e.currentTarget) return
            base.onKeyDown(e)
        },
    }
}
