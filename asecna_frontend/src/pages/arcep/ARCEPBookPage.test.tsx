/**
 * Carnet ARCEP — la pièce, telle qu'elle s'ouvre et s'emporte.
 *
 * Ces tests tiennent les trois usages d'un document opposable : il se lit en
 * entier (identité, qualifications, relevé, visas), il s'imprime — c'est ce
 * que fait « Télécharger (PDF) » — et son relevé s'exporte en tableur.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

import ARCEPBookPage from './ARCEPBookPage'
import { ToastProvider } from '../../components/ui/Toast'
import type { User } from '../../types'

const BOOK = {
    id: 7, agent: 42, opened_at: '2025-03-01', is_active: true,
    total_hours: 18, entries_count: 2, signatures_count: 1,
    last_signed_on: '2026-10-31', pending_signature_count: 1,
    agent_identity: {
        id: 42, matricule: 'ASE-2024-0104', last_name: 'Diop', first_name: 'Awa',
        full_name: 'Awa Diop', email: 'awa@asecna.org', phone: '+221 77 000 00 00',
        photo: null, profession: 'Contrôle de la circulation aérienne',
        profession_code: 'ATC', roles: ['EVALUATOR'],
        career_status: 'QUALIFIED', career_status_label: 'Qualifié',
        unit: {
            id: 3, code: 'DKR', name: 'ACC Dakar', unit_type: 'ACC',
            unit_type_label: 'Centre de contrôle régional (ACC)',
            location: 'Dakar', country: 'Sénégal',
        },
        hire_date: '2019-04-02', qualification_date: '2021-09-15', seniority_years: 7,
    },
    qualifications: [{
        kind: 'CERTIFICATION', kind_label: 'Certification', label: 'Licence ATC',
        issuer: 'EAMAC', obtained_on: '2024-01-10', due_date: '2026-12-20',
        tracks_due: true, status: 'EXPIRING', status_label: 'Échéance proche',
        days_remaining: 30, score: null, note: '',
    }],
    qualifications_summary: {
        total: 1, valid: 0, expiring_soon: 1, expired: 0, waived: 0,
        next_due_date: '2026-12-20', next_due_label: 'Licence ATC',
        next_due_in_days: 30, alert_level: 'WARNING', warning_window_days: 90,
    },
}

const ENTRIES = {
    count: 2,
    results: [
        {
            id: 1, book: 7, entry_date: '2026-10-05', activity: 'Maintenance radar',
            duration_hours: 3, notes: 'Contrôle périodique', created_at: '',
            is_validated: true,
        },
        {
            id: 2, book: 7, entry_date: '2026-11-18', activity: 'Test VOR',
            duration_hours: 2, notes: '', created_at: '', is_validated: false,
        },
    ],
}

const SIGNATURES = {
    count: 1,
    results: [{
        id: 5, book: 7, unit_chief: 9,
        unit_chief_detail: { id: 9, first_name: 'Amadou', last_name: 'Diallo' },
        period_start: '2026-10-01', period_end: '2026-10-31',
        comment: 'Visa périodique.', signed_at: '2026-10-31',
        covered_entries_count: 1,
    }],
}

const exportCsv = vi.fn(() => Promise.resolve({
    data: new Blob(['Date;Activité'], { type: 'text/csv' }),
    headers: { 'content-disposition': 'attachment; filename="carnet-arcep.csv"' },
}))

vi.mock('../../api', () => ({
    arcepApi: {
        book: () => Promise.resolve({ data: BOOK }),
        entries: () => Promise.resolve({ data: ENTRIES }),
        signatures: () => Promise.resolve({ data: SIGNATURES }),
        exportCsv: (...args: unknown[]) => exportCsv(...(args as [])),
    },
}))

const CHIEF: User = {
    id: 9, matricule: 'ASE-2024-0002', email: 'chef@asecna.org',
    first_name: 'Amadou', last_name: 'Diallo', full_name: 'Amadou Diallo',
    roles: ['UNIT_CHIEF'],
}

vi.mock('../../store/authContextValue', () => ({
    useAuth: () => ({ user: CHIEF }),
}))

function renderPage() {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    return render(
        <QueryClientProvider client={client}>
            <ToastProvider>
                <MemoryRouter initialEntries={['/arcep/7']}>
                    <Routes>
                        <Route path="/arcep/:id" element={<ARCEPBookPage />} />
                        <Route path="/arcep" element={<p>Liste des carnets</p>} />
                    </Routes>
                </MemoryRouter>
            </ToastProvider>
        </QueryClientProvider>,
    )
}

beforeEach(() => {
    exportCsv.mockClear()
    // jsdom n'implémente pas l'impression : on observe l'appel.
    window.print = vi.fn()
    URL.createObjectURL = vi.fn(() => 'blob:carnet')
    URL.revokeObjectURL = vi.fn()
})

describe('carnet ARCEP — le document', () => {
    it("s'ouvre sur l'en-tête officiel et l'identité du titulaire", async () => {
        renderPage()
        expect(await screen.findByText('Carnet ARCEP')).toBeInTheDocument()
        expect(screen.getByText('DIOP Awa')).toBeInTheDocument()
        expect(screen.getByText('ASE-2024-0104')).toBeInTheDocument()
        expect(screen.getByText('Contrôle de la circulation aérienne')).toBeInTheDocument()
        expect(screen.getByText('DKR — ACC Dakar')).toBeInTheDocument()
        // Référence et date d'édition, comme sur la pièce papier.
        expect(screen.getByText(/ARCEP\/0007/)).toBeInTheDocument()
    })

    it('porte le relevé d\'activités avec l\'état du visa de chaque entrée', async () => {
        renderPage()
        expect(await screen.findByText('Maintenance radar')).toBeInTheDocument()
        expect(screen.getByText('Test VOR')).toBeInTheDocument()
        expect(screen.getByText('Visée')).toBeInTheDocument()
        expect(screen.getByText('En attente')).toBeInTheDocument()
    })

    it('porte les qualifications et leurs échéances', async () => {
        renderPage()
        expect(await screen.findByText('Licence ATC')).toBeInTheDocument()
        expect(screen.getByText('Échéance proche')).toBeInTheDocument()
        expect(screen.getByText('dans 30 j')).toBeInTheDocument()
    })

    it("porte les visas du chef d'unité", async () => {
        renderPage()
        expect(await screen.findByText(/Période du 01\/10\/2026 au 31\/10\/2026/)).toBeInTheDocument()
        expect(screen.getByText(/1 entrée\(s\) couverte\(s\)/)).toBeInTheDocument()
        expect(screen.getByText(/Visa périodique/)).toBeInTheDocument()
    })

    it('réserve un bloc de signature au titulaire et au chef', async () => {
        renderPage()
        await screen.findByText('Carnet ARCEP')
        expect(screen.getByText('Le titulaire')).toBeInTheDocument()
        expect(screen.getByText("Le chef d'unité")).toBeInTheDocument()
    })
})

describe('carnet ARCEP — ce qu\'on emporte', () => {
    it('« Télécharger (PDF) » passe par l\'impression du navigateur', async () => {
        const user = userEvent.setup()
        renderPage()
        await user.click(await screen.findByRole('button', { name: /Télécharger \(PDF\)/ }))
        // La boîte d'impression sait enregistrer en PDF : le fichier obtenu
        // est exactement la pièce affichée.
        expect(window.print).toHaveBeenCalledTimes(1)
    })

    it('exporte le relevé en CSV et le confirme', async () => {
        const user = userEvent.setup()
        renderPage()
        await user.click(await screen.findByRole('button', { name: /Export CSV/ }))
        await waitFor(() => expect(exportCsv).toHaveBeenCalledWith(7))
        expect(await screen.findByText(/Relevé exporté au format CSV/)).toBeInTheDocument()
    })

    it('remonte un message lisible quand l\'export échoue', async () => {
        exportCsv.mockRejectedValueOnce({
            response: { data: new Blob([JSON.stringify({
                error: { message: 'Carnet introuvable.' },
            })]) },
        })
        const user = userEvent.setup()
        renderPage()
        await user.click(await screen.findByRole('button', { name: /Export CSV/ }))
        expect(await screen.findByText('Carnet introuvable.')).toBeInTheDocument()
    })
})
