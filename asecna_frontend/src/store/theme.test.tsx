/**
 * Mode clair / sombre.
 *
 * Le mode sombre est la signature de TailAdmin, et l'application n'en avait
 * aucun. Trois règles le gouvernent, et ces tests les tiennent : le choix de
 * l'utilisateur l'emporte et se mémorise, sans choix mémorisé on suit le
 * système, et un stockage indisponible ne casse pas l'écran.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { ThemeProvider } from './ThemeProvider'
import { THEME_KEY, useTheme } from './themeContextValue'

function Temoin() {
    const { theme, toggleTheme } = useTheme()
    return (
        <>
            <span data-testid="mode">{theme}</span>
            <button onClick={toggleTheme}>basculer</button>
        </>
    )
}

/** Simule la préférence du système. */
function poserPreferenceSysteme(sombre: boolean) {
    vi.stubGlobal('matchMedia', (query: string) => ({
        matches: sombre && query.includes('dark'),
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
    }))
}

beforeEach(() => {
    localStorage.clear()
    document.documentElement.classList.remove('dark')
    poserPreferenceSysteme(false)
})

afterEach(() => vi.unstubAllGlobals())

describe('mode clair / sombre', () => {
    it('part du mode clair quand le système le préfère', () => {
        render(<ThemeProvider><Temoin /></ThemeProvider>)
        expect(screen.getByTestId('mode')).toHaveTextContent('light')
        expect(document.documentElement).not.toHaveClass('dark')
    })

    it('suit la préférence sombre du système à défaut de choix mémorisé', () => {
        poserPreferenceSysteme(true)
        render(<ThemeProvider><Temoin /></ThemeProvider>)
        expect(screen.getByTestId('mode')).toHaveTextContent('dark')
    })

    it('pose la classe `dark` sur la racine, que lisent les variables du thème', async () => {
        const user = userEvent.setup()
        render(<ThemeProvider><Temoin /></ThemeProvider>)
        await user.click(screen.getByRole('button', { name: 'basculer' }))
        await waitFor(() => expect(document.documentElement).toHaveClass('dark'))
    })

    it('mémorise le choix', async () => {
        const user = userEvent.setup()
        render(<ThemeProvider><Temoin /></ThemeProvider>)
        await user.click(screen.getByRole('button', { name: 'basculer' }))
        await waitFor(() => expect(localStorage.getItem(THEME_KEY)).toBe('dark'))
    })

    it('le choix mémorisé l’emporte sur la préférence du système', () => {
        poserPreferenceSysteme(true)
        localStorage.setItem(THEME_KEY, 'light')
        render(<ThemeProvider><Temoin /></ThemeProvider>)
        expect(screen.getByTestId('mode')).toHaveTextContent('light')
    })

    it('revient au clair à la seconde bascule', async () => {
        const user = userEvent.setup()
        render(<ThemeProvider><Temoin /></ThemeProvider>)
        const bouton = screen.getByRole('button', { name: 'basculer' })
        await user.click(bouton)
        await user.click(bouton)
        await waitFor(() => expect(document.documentElement).not.toHaveClass('dark'))
    })

    it('tient si le stockage est indisponible', () => {
        // Navigation privée, cookies bloqués : `localStorage` peut lever.
        const lire = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
            throw new Error('stockage refusé')
        })
        expect(() => render(<ThemeProvider><Temoin /></ThemeProvider>)).not.toThrow()
        expect(screen.getByTestId('mode')).toHaveTextContent('light')
        lire.mockRestore()
    })
})
