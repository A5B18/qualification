/**
 * Socle de thème — bouton, en-tête de contenu, encadré de statistique.
 *
 * Le point de départ de ce lot : « il y a des options qui ne sont pas
 * cliquables ». L'audit a montré que sur 130 contrôles, **16 étaient
 * désactivés sans la moindre explication** — un bouton grisé, rien d'autre.
 * Ces tests tiennent la règle qui l'empêche de revenir : un bouton inactif
 * dit toujours pourquoi.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { Award, Plus } from 'lucide-react'

import Button from './Button'
import PageHeader, { StatBox } from './PageHeader'

// ─── Boutons ─────────────────────────────────────────────────────────────────

describe('Button', () => {
    it('agit au clic', async () => {
        const onClick = vi.fn()
        const user = userEvent.setup()
        render(<Button onClick={onClick}>Créer</Button>)
        await user.click(screen.getByRole('button', { name: 'Créer' }))
        expect(onClick).toHaveBeenCalledTimes(1)
    })

    it('dit pourquoi il est inactif, en infobulle et aux lecteurs d’écran', () => {
        render(
            <Button disabled disabledReason="Saisir d'abord le matricule.">
                Créer le compte
            </Button>,
        )
        const bouton = screen.getByRole('button', { name: 'Créer le compte' })
        expect(bouton).toBeDisabled()
        // L'infobulle porte le motif : c'est ce qui manquait aux 16 boutons.
        expect(bouton).toHaveAttribute('title', "Saisir d'abord le matricule.")
        expect(bouton).toHaveAttribute('aria-disabled', 'true')
    })

    it('se verrouille et annonce l’attente pendant une action', () => {
        render(<Button loading loadingLabel="Création…">Créer</Button>)
        const bouton = screen.getByRole('button')
        // Verrouillé : sans cela, un double clic envoie deux fois la requête.
        expect(bouton).toBeDisabled()
        expect(bouton).toHaveAttribute('aria-busy', 'true')
        expect(bouton).toHaveTextContent('Création…')
    })

    it('n’agit plus quand il est inactif', async () => {
        const onClick = vi.fn()
        const user = userEvent.setup()
        render(
            <Button onClick={onClick} disabled disabledReason="Motif">Créer</Button>,
        )
        await user.click(screen.getByRole('button'))
        expect(onClick).not.toHaveBeenCalled()
    })

    it('porte la variante et la taille demandées', () => {
        render(<Button variant="danger" size="sm">Supprimer</Button>)
        const classes = screen.getByRole('button').className
        expect(classes).toContain('btn')
        expect(classes).toContain('btn-danger')
        expect(classes).toContain('btn-sm')
    })

    it('garde un nom accessible même réduit à son icône', () => {
        render(<Button iconOnly icon={Plus}>Ajouter une entrée</Button>)
        expect(screen.getByRole('button', { name: 'Ajouter une entrée' })).toBeInTheDocument()
    })
})

// ─── En-tête de contenu ──────────────────────────────────────────────────────

function renderHeader(props: Parameters<typeof PageHeader>[0]) {
    return render(<MemoryRouter><PageHeader {...props} /></MemoryRouter>)
}

describe('PageHeader', () => {
    it('porte le titre, le sous-titre et les actions', () => {
        renderHeader({
            titre: 'Évaluations',
            icone: Award,
            sousTitre: '3 examens · 6 sessions',
            actions: <Button>Créer un examen</Button>,
        })
        expect(screen.getByRole('heading', { name: /Évaluations/ })).toBeInTheDocument()
        expect(screen.getByText('3 examens · 6 sessions')).toBeInTheDocument()
        expect(screen.getByRole('button', { name: 'Créer un examen' })).toBeInTheDocument()
    })

    it('ouvre le fil d’Ariane sur le tableau de bord', () => {
        renderHeader({ titre: 'Carnets ARCEP', fil: [{ label: 'Carnets ARCEP' }] })
        const fil = screen.getByRole('navigation', { name: "Fil d'Ariane" })
        expect(fil).toBeInTheDocument()
        expect(screen.getByRole('link', { name: /Tableau de bord/ }))
            .toHaveAttribute('href', '/dashboard')
    })

    it('ne lie pas le maillon de la page courante', () => {
        renderHeader({
            titre: 'Carnet ARCEP',
            fil: [{ label: 'Carnets ARCEP', to: '/arcep' }, { label: 'Carnet' }],
        })
        expect(screen.getByRole('link', { name: 'Carnets ARCEP' })).toBeInTheDocument()
        // Le dernier maillon est la page affichée : il s'annonce, il ne mène nulle part.
        expect(screen.getByText('Carnet')).toHaveAttribute('aria-current', 'page')
    })
})

// ─── Encadrés de statistique ────────────────────────────────────────────────

describe('StatBox', () => {
    it('mène à sa destination quand elle existe', () => {
        render(
            <MemoryRouter>
                <StatBox valeur={12} libelle="Entrées sans visa" to="/arcep" />
            </MemoryRouter>,
        )
        const lien = screen.getByRole('link', { name: /Entrées sans visa/ })
        expect(lien).toHaveAttribute('href', '/arcep')
        expect(screen.getByText('12')).toBeInTheDocument()
    })

    it('agit au clic quand on lui donne une action', async () => {
        const onClick = vi.fn()
        const user = userEvent.setup()
        render(<StatBox valeur={3} libelle="À décider" onClick={onClick} />)
        await user.click(screen.getByRole('button', { name: /À décider/ }))
        expect(onClick).toHaveBeenCalledTimes(1)
    })

    it('n’imite pas un bouton quand il ne mène nulle part', () => {
        render(<StatBox valeur="18h" libelle="Total heures" />)
        // Un élément qui réagit au survol sans rien faire est pire qu'un
        // élément franchement inerte.
        expect(screen.queryByRole('button')).toBeNull()
        expect(screen.queryByRole('link')).toBeNull()
        expect(screen.getByText('18h')).toBeInTheDocument()
    })
})
