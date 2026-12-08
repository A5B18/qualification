import { ChevronLeft, ChevronRight } from 'lucide-react'

/**
 * Pagination d'une liste servie par l'API.
 *
 * L'API pagine toutes ses listes par vingt (`PAGE_SIZE`), et renvoie le
 * nombre total dans `count`. Les écrans ne lisaient jusqu'ici que `results` :
 * tant qu'aucune liste ne dépassait vingt lignes, la troncature ne se voyait
 * pas. Avec une banque de mille questions, un journal de cent trente
 * connexions et trente-deux comptes, elle se voit — et rien à l'écran
 * n'indiquait qu'il manquait des lignes.
 *
 * Le composant ne s'affiche pas quand tout tient sur une page : une barre de
 * pagination sous une liste de six lignes n'apprendrait rien.
 */

export interface PaginationProps {
    /** Nombre total de lignes, tel que l'API le renvoie (`count`). */
    total: number
    /** Page courante, à partir de 1. */
    page: number
    /** Nombre de lignes par page — `PAGE_SIZE` du serveur. */
    parPage?: number
    onChange: (page: number) => void
    /** Nom de ce qui est compté, au singulier : « question », « compte ». */
    libelle?: string
}

export default function Pagination({
    total, page, parPage = 20, onChange, libelle = 'ligne',
}: PaginationProps) {
    const pages = Math.max(1, Math.ceil(total / parPage))
    if (pages <= 1) return null

    const premier = (page - 1) * parPage + 1
    const dernier = Math.min(page * parPage, total)

    return (
        <nav
            aria-label="Pagination"
            className="flex flex-wrap items-center justify-between gap-3 px-1"
        >
            <p className="text-sm text-[var(--text-muted)]">
                {premier.toLocaleString('fr-FR')} – {dernier.toLocaleString('fr-FR')}
                {' sur '}
                <strong className="text-[var(--text-strong)]">
                    {total.toLocaleString('fr-FR')}
                </strong>
                {' '}{libelle}{total > 1 ? 's' : ''}
            </p>

            <div className="flex items-center gap-2">
                <button
                    type="button"
                    onClick={() => onChange(page - 1)}
                    disabled={page <= 1}
                    className="btn btn-secondary btn-sm"
                >
                    <ChevronLeft size={14} aria-hidden="true" />
                    Précédent
                </button>

                {/* Le rang est annoncé aux lecteurs d'écran, qui ne voient pas
                    la plage affichée à gauche. */}
                <span className="text-sm text-[var(--text-muted)] px-1">
                    Page <strong className="text-[var(--text-strong)]">{page}</strong>
                    {' sur '}{pages.toLocaleString('fr-FR')}
                </span>

                <button
                    type="button"
                    onClick={() => onChange(page + 1)}
                    disabled={page >= pages}
                    className="btn btn-secondary btn-sm"
                >
                    Suivant
                    <ChevronRight size={14} aria-hidden="true" />
                </button>
            </div>
        </nav>
    )
}
