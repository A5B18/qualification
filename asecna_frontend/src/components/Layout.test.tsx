/**
 * En-tête de l'application — ce que la barre du haut doit savoir faire.
 *
 * Cette barre ne portait qu'un titre et une cloche décorative : la pastille
 * rouge était allumée en dur, et rien ne s'ouvrait au clic. Elle porte
 * désormais l'anatomie de TailAdmin — recherche, bascule de thème,
 * notifications, menu utilisateur — et ces tests verrouillent les deux
 * promesses qui comptent : la cloche dit la vérité sur ce qui attend une
 * décision, et la recherche mène à un écran du rôle.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

import Layout from './Layout'
import type { ApprovalWorkflow, User } from '../types'

const CHEF: User = {
    id: 9, matricule: 'ASE-2024-0002', email: 'chef@asecna.org',
    first_name: 'Awa', last_name: 'Diop', full_name: 'Awa Diop',
    roles: ['UNIT_CHIEF'],
}

const AGENT: User = {
    id: 42, matricule: 'ASE-2024-0104', email: 'moussa@asecna.org',
    first_name: 'Moussa', last_name: 'Fall', full_name: 'Moussa Fall',
    roles: ['AGENT'],
}

/** Une soumission du registre, réduite à ce que la cloche affiche. */
function enAttente(id: number, label: string, route: string | null): ApprovalWorkflow {
    return {
        id, content_type: 11, object_id: id * 3,
        workflow_status: 'SUBMITTED',
        module: 'REPORT', module_label: "Rapport d'évaluation",
        target: { id: id * 3, label, agent: null, route, deleted: false },
        submitted_by: 7, submitted_by_name: 'Ibrahima Sow',
        approver: null, approver_name: null,
        unit_chief: null, unit_chief_name: null,
        approver_comment: '', unit_chief_comment: '',
        submitted_at: '2026-11-20T10:00:00Z',
        approved_at: null, rejected_at: null,
        created_at: '2026-11-20T10:00:00Z',
    }
}

// L'utilisateur et la charge du registre changent d'un test à l'autre : les
// mocks lisent ces variables au moment du rendu, pas au moment du hoisting.
let utilisateur: User = CHEF
let registre = { count: 0, results: [] as ApprovalWorkflow[] }
const deconnexion = vi.fn()

vi.mock('../store/authContextValue', () => ({
    useAuth: () => ({
        user: utilisateur,
        logout: deconnexion,
        updateUser: vi.fn(),
    }),
}))

vi.mock('../api', () => ({
    workflowsApi: { pending: () => Promise.resolve({ data: registre }) },
    authApi: { updateMe: () => Promise.resolve({ data: { photo: null } }) },
}))

function afficher() {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    return render(
        <QueryClientProvider client={client}>
            <MemoryRouter initialEntries={['/dashboard']}>
                <Routes>
                    <Route element={<Layout />}>
                        <Route path="/dashboard" element={<p>Écran : tableau de bord</p>} />
                        <Route path="/reports" element={<p>Écran : rapports</p>} />
                        <Route path="/reports/33" element={<p>Écran : rapport numéro 33</p>} />
                        <Route path="/workflows" element={<p>Écran : registre des approbations</p>} />
                        <Route path="/profile" element={<p>Écran : mon profil</p>} />
                        <Route path="/login" element={<p>Écran : connexion</p>} />
                    </Route>
                </Routes>
            </MemoryRouter>
        </QueryClientProvider>,
    )
}

beforeEach(() => {
    utilisateur = CHEF
    registre = { count: 0, results: [] }
    deconnexion.mockClear()
})

describe('cloche des décisions', () => {
    it('ne compte rien quand le registre est vide, et le dit', async () => {
        const user = userEvent.setup()
        afficher()

        const cloche = await screen.findByRole('button', { name: 'Aucune décision en attente' })
        await user.click(cloche)
        expect(screen.getByText("Rien n'attend votre décision.")).toBeInTheDocument()
    })

    it('affiche le compte réel et détaille les soumissions', async () => {
        registre = {
            count: 2,
            results: [
                enAttente(1, 'Rapport de Moussa Fall', '/reports/33'),
                enAttente(2, 'Rapport de Fatou Ba', '/reports/66'),
            ],
        }
        const user = userEvent.setup()
        afficher()

        const cloche = await screen.findByRole('button', { name: '2 décisions en attente' })
        await user.click(cloche)

        expect(screen.getByText('Rapport de Moussa Fall')).toBeInTheDocument()
        expect(screen.getByText('Rapport de Fatou Ba')).toBeInTheDocument()
        expect(screen.getAllByText(/Rapport d'évaluation · Ibrahima Sow/)).toHaveLength(2)
    })

    it('mène à l objet soumis, pas seulement au registre', async () => {
        registre = { count: 1, results: [enAttente(1, 'Rapport de Moussa Fall', '/reports/33')] }
        const user = userEvent.setup()
        afficher()

        await user.click(await screen.findByRole('button', { name: '1 décision en attente' }))
        await user.click(screen.getByRole('link', { name: /Rapport de Moussa Fall/ }))

        expect(await screen.findByText('Écran : rapport numéro 33')).toBeInTheDocument()
    })

    it('renvoie au registre quand il reste des décisions hors de la liste', async () => {
        registre = {
            count: 9,
            results: [1, 2, 3, 4, 5].map(n => enAttente(n, `Soumission ${n}`, '/reports/33')),
        }
        const user = userEvent.setup()
        afficher()

        await user.click(await screen.findByRole('button', { name: '9 décisions en attente' }))
        expect(screen.getByRole('link', { name: 'Voir les 9 décisions du registre' })).toBeInTheDocument()
    })

    it('reste inerte pour un agent, et dit pourquoi', async () => {
        utilisateur = AGENT
        afficher()

        const cloche = await screen.findByRole('button', { name: 'Décisions en attente' })
        expect(cloche).toBeDisabled()
        expect(cloche).toHaveAttribute(
            'title',
            "Les décisions sont réservées aux chefs d'unité et aux approbateurs.",
        )
    })
})

describe('recherche d écran', () => {
    it('filtre les écrans du rôle, accents compris', async () => {
        const user = userEvent.setup()
        afficher()

        await user.type(screen.getByRole('searchbox', { name: 'Rechercher un écran' }), 'evalu')
        // « Évaluations » doit sortir sur « evalu », sans accent ni majuscule.
        expect(screen.getByRole('button', { name: 'Évaluations' })).toBeInTheDocument()
        expect(screen.queryByRole('button', { name: 'Rapports' })).not.toBeInTheDocument()
    })

    it('mène au premier résultat sur Entrée', async () => {
        const user = userEvent.setup()
        afficher()

        const champ = screen.getByRole('searchbox', { name: 'Rechercher un écran' })
        await user.type(champ, 'rapport{Enter}')

        expect(await screen.findByText('Écran : rapports')).toBeInTheDocument()
    })

    it('se vide sur Échap et annonce une recherche sans réponse', async () => {
        const user = userEvent.setup()
        afficher()

        const champ = screen.getByRole('searchbox', { name: 'Rechercher un écran' })
        await user.type(champ, 'zzz')
        expect(screen.getByText(/Aucun écran ne correspond/)).toBeInTheDocument()

        await user.type(champ, '{Escape}')
        expect(champ).toHaveValue('')
    })

    it('prend le focus au raccourci Ctrl+K', async () => {
        const user = userEvent.setup()
        afficher()

        const champ = screen.getByRole('searchbox', { name: 'Rechercher un écran' })
        expect(champ).not.toHaveFocus()
        await user.keyboard('{Control>}k{/Control}')
        expect(champ).toHaveFocus()
    })
})

describe('menu utilisateur', () => {
    it('mène au profil et permet de se déconnecter', async () => {
        const user = userEvent.setup()
        afficher()

        await user.click(screen.getByRole('button', { name: 'Mon compte' }))
        const menu = within(screen.getByRole('group', { name: 'Mon compte' }))
        expect(menu.getByRole('link', { name: /Mon profil/ })).toBeInTheDocument()

        await user.click(menu.getByRole('button', { name: /Déconnexion/ }))
        expect(deconnexion).toHaveBeenCalled()
        expect(await screen.findByText('Écran : connexion')).toBeInTheDocument()
    })
})
