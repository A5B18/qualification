import { createContext, useContext, type ReactNode } from 'react'

/**
 * Demande de confirmation — contexte et crochet.
 *
 * Séparé du fournisseur pour la même raison que `authContextValue.ts` : un
 * module de composants ne doit exporter que des composants, sinon le
 * rechargement à chaud de Vite ne sait plus quoi remplacer.
 *
 * L'usage tient en une ligne, et remplace `window.confirm` :
 *
 *     const confirmer = useConfirmation()
 *     ...
 *     if (!(await confirmer({
 *         titre: 'Soumettre votre copie ?',
 *         consequence: "Vous ne pourrez plus recomposer cette évaluation (RG18).",
 *         libelleAction: 'Soumettre',
 *         gravite: 'avertissement',
 *     }))) return
 */

export interface DemandeConfirmation {
    titre: string
    /** Ce que l'action va faire, en une phrase. */
    message?: ReactNode
    /**
     * La conséquence, mise en évidence dans un bandeau.
     * À réserver à ce qui est irréversible ou peu rattrapable.
     */
    consequence?: ReactNode
    /** Libellé du bouton qui confirme. Défaut : « Confirmer ». */
    libelleAction?: string
    gravite?: 'normal' | 'avertissement' | 'danger'
    /**
     * Mot à recopier pour débloquer le bouton — pour les actions les plus
     * lourdes (rompre un contrat, désactiver un compte). Laisser vide sinon :
     * une saisie imposée partout ne protège plus, elle agace.
     */
    saisieAttendue?: string
}

/** Renvoie `true` si l'utilisateur confirme, `false` s'il annule. */
export type Confirmer = (demande: DemandeConfirmation) => Promise<boolean>

export const ConfirmationContext = createContext<Confirmer>(
    async () => {
        // Sans fournisseur, on ne confirme rien plutôt que d'exécuter une
        // action engageante en silence.
        if (import.meta.env.DEV) {
            console.error(
                "useConfirmation() appelé hors de <ConfirmationProvider> : "
                + "l'action a été refusée par sécurité.",
            )
        }
        return false
    },
)

export function useConfirmation(): Confirmer {
    return useContext(ConfirmationContext)
}
