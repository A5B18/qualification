/**
 * Contexte des messages d'action — séparé du composant.
 *
 * Même découpage que `store/authContextValue.ts` : un module de composants ne
 * doit exporter que des composants, sans quoi le rechargement à chaud de Vite
 * ne sait plus quoi remplacer (règle `react-refresh/only-export-components`).
 * Le fournisseur et la pile visuelle sont dans `Toast.tsx`.
 */

import { createContext, useContext } from 'react'

export type ToastTone = 'success' | 'error' | 'info'

export interface Toast {
    id: number
    tone: ToastTone
    text: string
}

export interface ToastApi {
    /** Affiche un message. `tone` vaut `success` par défaut. */
    notify: (text: string, tone?: ToastTone) => void
    /** Raccourci pour un échec, avec le ton qui va avec. */
    notifyError: (text: string) => void
    dismiss: (id: number) => void
}

/**
 * Valeur par défaut : des fonctions sans effet.
 *
 * Elle sert aux tests qui montent un écran seul, hors de l'application. En
 * fonctionnement réel, `ToastProvider` est monté dans `App` au-dessus des
 * routes ; l'avertissement signale l'oubli au développeur sans casser l'écran.
 */
export const TOAST_NOOP: ToastApi = {
    notify: (text) => console.warn('[Toast] Aucun ToastProvider monté :', text),
    notifyError: (text) => console.warn('[Toast] Aucun ToastProvider monté :', text),
    dismiss: () => undefined,
}

export const ToastContext = createContext<ToastApi>(TOAST_NOOP)

/** Accès aux messages d'action depuis n'importe quel écran. */
export function useToast(): ToastApi {
    return useContext(ToastContext)
}
