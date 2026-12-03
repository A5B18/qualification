/**
 * Mode clair / sombre — contexte et crochet.
 *
 * Séparé du fournisseur pour la même raison que `authContextValue.ts` : un
 * module de composants ne doit exporter que des composants, sinon le
 * rechargement à chaud de Vite ne sait plus quoi remplacer.
 *
 * Le mécanisme est celui de TailAdmin : une classe `.dark` posée sur
 * `<html>`, et les utilitaires `dark:` branchés dessus par
 * `@custom-variant dark` dans `index.css`. La bascule est donc explicite et
 * ne dépend pas de la préférence du système — même si c'est elle qui donne
 * la valeur initiale.
 */

import { createContext, useContext } from 'react'

export type Theme = 'light' | 'dark'

export interface ThemeApi {
    theme: Theme
    /** Passe d'un mode à l'autre et mémorise le choix. */
    toggleTheme: () => void
    setTheme: (theme: Theme) => void
}

export const ThemeContext = createContext<ThemeApi>({
    theme: 'light',
    toggleTheme: () => undefined,
    setTheme: () => undefined,
})

export function useTheme(): ThemeApi {
    return useContext(ThemeContext)
}

/** Clé de stockage du choix de l'utilisateur. */
export const THEME_KEY = 'asecna-theme'
