/**
 * Liste des carnets ARCEP — ce que la ligne doit montrer et faire.
 *
 * Le carnet se dépliait ici ; il a désormais sa page (`/arcep/:id`), parce
 * qu'un carnet est une pièce qu'on ouvre, qu'on imprime et qu'on exporte, pas
 * un accordéon. Cette liste garde donc deux responsabilités, et ces tests les
 * verrouillent : annoncer l'essentiel sans ouvrir le carnet, et mener au
 * carnet d'un clic — au clavier comme à la souris.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

import ARCEPPage from './ARCEPPage'
import type { ARCEPBook, User } from '../../types'

const BOOK: ARCEPBook = {
    id: 7,
    agent: 42,
    opened_at: '2025-03-01',
    is_active: true,
    total_hours: 18,
    entries_count: 6,
    signatures_count: 1,
    last_signed_on: '2026-10-31',
    pending_signature_count: 2,
    agent_detail: {
        id: 42, matricule: 'ASE-2024-0104', email: 'awa@asecna.org',
        first_name: 'Awa', last_name: 'Diop', full_name: 'Awa Diop',
    },
    agent_identity: {
        id: 42, matricule: 'ASE-2024-0104', last_name: 'Diop', first_name: 'Awa',
        full_name: 'Awa Diop', email: 'awa@asecna.org', phone: '', photo: null,
        profession: 'Contrôle de la circulation aérienne', profession_code: 'ATC',
        roles: [], career_status: 'QUALIFIED', career_status_label: 'Qualifié',
        unit: {
            id: 3, code: 'DKR', name: 'ACC Dakar', unit_type: 'ACC',
            unit_type_label: 'Centre de contrôle régional (ACC)',
            location: 'Dakar', country: 'Sénégal',
        },
        hire_date: '2019-04-02', qualification_date: '2021-09-15', seniority_years: 7,
    },
    qualifications: [],
    qualifications_summary: {
        total: 2, valid: 0, expiring_soon: 1, expired: 1, waived: 0,
        next_due_date: '2026-12-20', next_due_label: 'Licence ATC',
        next_due_in_days: 30, alert_level: 'CRITICAL', warning_window_days: 90,
    },
}

vi.mock('../../api', () => ({
    arcepApi: {
        books: () => Promise.resolve({ data: { count: 1, results: [BOOK] } }),
        createEntry: () => Promise.resolve({ data: {} }),
        createSignature: () => Promise.resolve({ data: {} }),
    },
}))

const CHIEF: User = {
    id: 9, matricule: 'ASE-2024-0002', email: 'chef@asecna.org',
    first_name: 'Chef', last_name: 'Unite', full_name: 'Chef Unite',
    roles: ['UNIT_CHIEF'],
}

vi.mock('../../store/authContextValue', () => ({
    useAuth: () => ({ user: CHIEF }),
}))

/** Rendu avec une route témoin, pour observer la navigation. */
function renderPage() {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    return render(
        <QueryClientProvider client={client}>
            <MemoryRouter initialEntries={['/arcep']}>
                <Routes>
                    <Route path="/arcep" element={<ARCEPPage />} />
                    <Route path="/arcep/:id" element={<p>Carnet ouvert : page du carnet</p>} />
                </Routes>
            </MemoryRouter>
        </QueryClientProvider>,
    )
}

beforeEach(() => vi.clearAllMocks())

describe('liste des carnets — ce qui se lit sans ouvrir', () => {
    it('annonce le titulaire, sa profession et son unité', async () => {
        renderPage()
        expect(await screen.findByText('Awa Diop')).toBeInTheDocument()
        expect(screen.getByText('Contrôle de la circulation aérienne')).toBeInTheDocument()
        expect(screen.getByText('DKR')).toBeInTheDocument()
    })

    it('signale une échéance dépassée et les entrées sans visa', async () => {
        renderPage()
        await screen.findByText('Awa Diop')
        expect(screen.getByText('1 échéance dépassée')).toBeInTheDocument()
        expect(screen.getByText(/2 sans visa/)).toBeInTheDocument()
        expect(screen.getByText(/1 visa\(s\)/)).toBeInTheDocument()
    })
})

describe('liste des carnets — accès au carnet', () => {
    it('ouvre la page du carnet au clic sur la ligne', async () => {
        const user = userEvent.setup()
        renderPage()
        await user.click(await screen.findByRole('button', {
            name: /Ouvrir le carnet ARCEP de Awa Diop/,
        }))
        expect(await screen.findByText(/Carnet ouvert/)).toBeInTheDocument()
    })

    it('expose la ligne comme une commande atteignable au clavier', async () => {
        const user = userEvent.setup()
        renderPage()
        const ligne = await screen.findByRole('button', {
            name: /Ouvrir le carnet ARCEP de Awa Diop/,
        })
        // L'ancien accordéon était un `div onClick` : invisible au clavier.
        ligne.focus()
        expect(ligne).toHaveFocus()
        await user.keyboard('{Enter}')
        expect(await screen.findByText(/Carnet ouvert/)).toBeInTheDocument()
    })

    it("offre aussi un lien explicite « Ouvrir le carnet »", async () => {
        const user = userEvent.setup()
        renderPage()
        await user.click(await screen.findByRole('button', { name: 'Ouvrir le carnet' }))
        expect(await screen.findByText(/Carnet ouvert/)).toBeInTheDocument()
    })

    it("laisse au chef d'unité les deux gestes de la liste", async () => {
        renderPage()
        await screen.findByText('Awa Diop')
        expect(screen.getByRole('button', { name: /Ajouter une entrée/ })).toBeInTheDocument()
        expect(screen.getByRole('button', { name: /Viser le carnet/ })).toBeInTheDocument()
    })
})
