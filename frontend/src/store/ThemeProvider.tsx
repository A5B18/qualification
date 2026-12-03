/**
 * Fournisseur du mode clair / sombre.
 *
 * Le mode sombre est la signature de TailAdmin, et l'application n'en avait
 * aucun. Trois règles le gouvernent :
 *
 *   1. le choix de l'utilisateur l'emporte et se mémorise ;
 *   2. sans choix mémorisé, on suit la préférence du système ;
 *   3. l'impression reste claire quoi qu'il arrive — un carnet ARCEP sorti
 *      en fond noir gaspillerait l'encre et serait illisible une fois
 *      photocopié. C'est le bloc `@media print` d'`index.css` qui s'en
 *      charge, en forçant fond blanc et texte noir.
 */

import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { THEME_KEY, ThemeContext, type Theme } from './themeContextValue'

/** Lecture du choix mémorisé, sinon la préférence du système. */
function themeInitial(): Theme {
    try {
        const memorise = localStorage.getItem(THEME_KEY)
        if (memorise === 'light' || memorise === 'dark') return memorise
    } catch {
        // Stockage indisponible (navigation privée, cookies bloqués) :
        // on retombe sur la préférence du système.
    }
    if (typeof window !== 'undefined' && window.matchMedia) {
        return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
    }
    return 'light'
}

export function ThemeProvider({ children }: { children: ReactNode }) {
    const [theme, setThemeState] = useState<Theme>(themeInitial)

    // La classe sur <html> est ce que lisent `@custom-variant dark` et les
    // variables `.dark` du thème.
    useEffect(() => {
        document.documentElement.classList.toggle('dark', theme === 'dark')
        try {
            localStorage.setItem(THEME_KEY, theme)
        } catch {
            // Le mode reste correct en mémoire pour la session en cours.
        }
    }, [theme])

    const setTheme = useCallback((valeur: Theme) => setThemeState(valeur), [])
    const toggleTheme = useCallback(
        () => setThemeState(courant => (courant === 'dark' ? 'light' : 'dark')),
        [],
    )

    const value = useMemo(
        () => ({ theme, toggleTheme, setTheme }),
        [theme, toggleTheme, setTheme],
    )

    return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}
