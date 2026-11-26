/**
 * Socle d'interface — les comportements que tout l'applicatif hérite.
 *
 * Ces trois composants remplacent du code recopié écran par écran : onze
 * fenêtres modales qui ne se fermaient pas au clavier, dix bandeaux de
 * message qui s'affichaient hors écran, et aucun gabarit de document
 * imprimable. Ce qui est testé ici n'a donc pas à l'être dans chaque page.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import Modal, { ModalActions } from './Modal'
import { ToastProvider } from './Toast'
import { useToast } from './toastContext'
import DocumentOfficiel from './DocumentOfficiel'

// ─── Fenêtres de dialogue ────────────────────────────────────────────────────

describe('Modal', () => {
    it('se déclare comme dialogue et porte son titre', () => {
        render(<Modal titre="Nouvel examen" onClose={vi.fn()}>corps</Modal>)
        const dialogue = screen.getByRole('dialog')
        expect(dialogue).toHaveAttribute('aria-modal', 'true')
        expect(dialogue).toHaveAccessibleName('Nouvel examen')
    })

    it('se ferme avec la touche Échap', async () => {
        const onClose = vi.fn()
        const user = userEvent.setup()
        render(<Modal titre="Nouvel examen" onClose={onClose}>corps</Modal>)
        await user.keyboard('{Escape}')
        expect(onClose).toHaveBeenCalledTimes(1)
    })

    it('se ferme au clic sur le fond, mais pas au clic dans le panneau', async () => {
        const onClose = vi.fn()
        const user = userEvent.setup()
        render(
            <Modal titre="Nouvel examen" onClose={onClose}>
                <p>corps de la fenêtre</p>
            </Modal>,
        )
        await user.click(screen.getByText('corps de la fenêtre'))
        expect(onClose).not.toHaveBeenCalled()

        // Le fond est le parent du panneau.
        await user.click(screen.getByRole('dialog').parentElement as HTMLElement)
        expect(onClose).toHaveBeenCalledTimes(1)
    })

    it('pose le focus sur le premier champ de saisie', async () => {
        render(
            <Modal titre="Nouvel examen" onClose={vi.fn()}>
                <input placeholder="Intitulé" />
            </Modal>,
        )
        await waitFor(() => expect(screen.getByPlaceholderText('Intitulé')).toHaveFocus())
    })

    it('bloque le défilement de la page tant qu\'elle est ouverte', () => {
        const { unmount } = render(<Modal titre="T" onClose={vi.fn()}>corps</Modal>)
        expect(document.body.style.overflow).toBe('hidden')
        unmount()
        expect(document.body.style.overflow).not.toBe('hidden')
    })

    it('ne rend rien quand elle est fermée', () => {
        render(<Modal titre="T" ouvert={false} onClose={vi.fn()}>corps</Modal>)
        expect(screen.queryByRole('dialog')).toBeNull()
    })

    it('aligne les actions dans un pied constant', () => {
        render(
            <Modal titre="T" onClose={vi.fn()}>
                <ModalActions><button>Valider</button></ModalActions>
            </Modal>,
        )
        expect(screen.getByRole('button', { name: 'Valider' })).toBeInTheDocument()
    })
})

// ─── Messages d'action ───────────────────────────────────────────────────────

function Declencheur() {
    const { notify, notifyError } = useToast()
    return (
        <>
            <button onClick={() => notify('Examen créé')}>succès</button>
            <button onClick={() => notifyError('Création impossible')}>échec</button>
        </>
    )
}

describe('pile de messages', () => {
    it('affiche une confirmation en dehors du flux de la page', async () => {
        const user = userEvent.setup()
        render(<ToastProvider><Declencheur /></ToastProvider>)
        await user.click(screen.getByRole('button', { name: 'succès' }))

        const message = await screen.findByRole('status')
        expect(message).toHaveTextContent('Examen créé')
        // Position fixe : le message ne dépend plus du défilement, qui faisait
        // disparaître l'ancien bandeau en tête de contenu.
        expect(message.parentElement?.className).toContain('fixed')
    })

    it('annonce un échec comme une alerte', async () => {
        const user = userEvent.setup()
        render(<ToastProvider><Declencheur /></ToastProvider>)
        await user.click(screen.getByRole('button', { name: 'échec' }))
        expect(await screen.findByRole('alert')).toHaveTextContent('Création impossible')
    })

    it('se referme au clic sur la croix', async () => {
        const user = userEvent.setup()
        render(<ToastProvider><Declencheur /></ToastProvider>)
        await user.click(screen.getByRole('button', { name: 'succès' }))
        await screen.findByRole('status')

        await user.click(screen.getByRole('button', { name: 'Fermer le message' }))
        await waitFor(() => expect(screen.queryByRole('status')).toBeNull())
    })

    it('empile plusieurs messages', async () => {
        const user = userEvent.setup()
        render(<ToastProvider><Declencheur /></ToastProvider>)
        await user.click(screen.getByRole('button', { name: 'succès' }))
        await user.click(screen.getByRole('button', { name: 'échec' }))
        expect(await screen.findByRole('status')).toBeInTheDocument()
        expect(screen.getByRole('alert')).toBeInTheDocument()
    })

    it('reste silencieux hors de tout fournisseur, sans casser l\'écran', async () => {
        const avertissement = vi.spyOn(console, 'warn').mockImplementation(() => undefined)
        const user = userEvent.setup()
        // Montage d'un écran seul, comme le font les tests de page.
        render(<Declencheur />)
        await user.click(screen.getByRole('button', { name: 'succès' }))
        expect(screen.queryByRole('status')).toBeNull()
        expect(avertissement).toHaveBeenCalled()
        avertissement.mockRestore()
    })
})

// ─── Gabarit de document ────────────────────────────────────────────────────

describe('DocumentOfficiel', () => {
    beforeEach(() => { window.print = vi.fn() })

    it('porte l\'en-tête de l\'agence, la référence et la date d\'édition', () => {
        render(
            <DocumentOfficiel titre="Carnet ARCEP" reference="ARCEP/0007" editeLe="26/11/2026">
                corps
            </DocumentOfficiel>,
        )
        expect(screen.getByText('ASECNA')).toBeInTheDocument()
        expect(screen.getByRole('heading', { name: 'Carnet ARCEP' })).toBeInTheDocument()
        expect(screen.getByText(/ARCEP\/0007/)).toBeInTheDocument()
        expect(screen.getByText(/26\/11\/2026/)).toBeInTheDocument()
    })

    it('rend les paires de l\'en-tête, et un tiret pour ce qui manque', () => {
        render(
            <DocumentOfficiel
                titre="T"
                entete={[
                    { label: 'Matricule', valeur: 'ASE-2024-0104' },
                    { label: 'Profession', valeur: null },
                ]}
            >
                corps
            </DocumentOfficiel>,
        )
        expect(screen.getByText('ASE-2024-0104')).toBeInTheDocument()
        expect(screen.getByText('—')).toBeInTheDocument()
    })

    it('« Télécharger (PDF) » ouvre l\'impression du navigateur', async () => {
        const user = userEvent.setup()
        render(<DocumentOfficiel titre="T">corps</DocumentOfficiel>)
        await user.click(screen.getByRole('button', { name: /Télécharger \(PDF\)/ }))
        expect(window.print).toHaveBeenCalledTimes(1)
    })

    it('réserve les blocs de signature demandés', () => {
        render(
            <DocumentOfficiel
                titre="T"
                signatures={[
                    { role: 'Le titulaire', nom: 'Awa Diop', date: '26/11/2026' },
                    { role: "Le chef d'unité", nom: null, date: null },
                ]}
            >
                corps
            </DocumentOfficiel>,
        )
        expect(screen.getByText('Le titulaire')).toBeInTheDocument()
        expect(screen.getByText('le 26/11/2026')).toBeInTheDocument()
        // La case du chef reste à remplir à la main sur le papier.
        expect(screen.getByText('date —')).toBeInTheDocument()
    })

    it('masque la barre d\'actions à l\'impression', () => {
        render(<DocumentOfficiel titre="T">corps</DocumentOfficiel>)
        const barre = screen.getByRole('button', { name: /Télécharger/ }).parentElement
        expect(barre?.className).toContain('print:hidden')
    })
})
