import type { ReactNode } from 'react'

/**
 * Fil d'activité — une suite d'événements horodatés.
 *
 * Reprise de l'`activity-list` du template DAPPN (`dashboard.html`,
 * `user-details.html`) : une pastille colorée, un libellé, une précision en
 * dessous, et un filet qui relie les événements.
 *
 * Employé là où l'ordre chronologique **est** l'information : le carnet
 * ARCEP, dont RG10 se lit d'un coup d'œil quand on voit le visa posé au
 * milieu des activités consignées.
 */

export type TonEvenement =
    | 'marque' | 'succes' | 'attente' | 'refus' | 'info' | 'neutre'

export interface Evenement {
    /** Ce qui s'est passé. */
    libelle: ReactNode
    /** Quand, et par qui. */
    detail?: ReactNode
    /** Date affichée à gauche, sur les écrans larges. */
    date?: string
    ton?: TonEvenement
    /** Événement mis en avant : fond teinté, libellé en gras. */
    marquant?: boolean
}

const PASTILLES: Record<TonEvenement, string> = {
    marque: 'bg-asecna-600 ring-asecna-600/15',
    succes: 'bg-succes-600 ring-succes-600/15',
    attente: 'bg-attente-500 ring-attente-500/20',
    refus: 'bg-refus-600 ring-refus-600/15',
    // Le bleu ciel du logo : réservé à ce qui informe sans engager.
    info: 'bg-ciel-400 ring-ciel-400/20',
    neutre: 'bg-[var(--admin-border)] ring-[var(--admin-border)]',
}

const FONDS: Record<TonEvenement, string> = {
    marque: 'bg-asecna-50 border-asecna-200',
    succes: 'bg-succes-50 border-succes-100',
    attente: 'bg-attente-50 border-attente-100',
    refus: 'bg-refus-50 border-refus-100',
    info: 'bg-ciel-50 border-ciel-100',
    neutre: 'bg-[var(--admin-surface-soft)] border-[var(--admin-border)]',
}

export default function FilActivite({
    evenements,
    intitule = 'Chronologie',
}: {
    evenements: Evenement[]
    intitule?: string
}) {
    if (evenements.length === 0) return null

    return (
        <ol className="relative" aria-label={intitule}>
            {evenements.map((evenement, index) => {
                const ton = evenement.ton ?? 'neutre'
                const dernier = index === evenements.length - 1

                return (
                    <li key={index} className="relative flex gap-4 pb-5 last:pb-0">
                        {/* Le filet qui relie les événements. */}
                        {!dernier && (
                            <span
                                aria-hidden="true"
                                className="absolute w-px bg-[var(--admin-border)]"
                                style={{ left: 5, top: 18, bottom: 0 }}
                            />
                        )}

                        <span
                            aria-hidden="true"
                            className={`relative z-10 shrink-0 w-[11px] h-[11px] mt-1.5
                                        rounded-full ring-[5px] ${PASTILLES[ton]}`}
                        />

                        <div
                            className={`flex-1 min-w-0 ${
                                evenement.marquant
                                    ? `-mt-1 px-3.5 py-2.5 rounded-lg border ${FONDS[ton]}`
                                    : ''
                            }`}
                        >
                            {evenement.date && (
                                <p className="text-xs font-semibold text-[var(--admin-muted)]
                                              uppercase tracking-wide mb-0.5">
                                    {evenement.date}
                                </p>
                            )}
                            <p
                                className={`text-sm text-[var(--admin-text)] ${
                                    evenement.marquant ? 'font-bold' : 'font-medium'
                                }`}
                            >
                                {evenement.libelle}
                            </p>
                            {evenement.detail && (
                                <p className="text-sm text-[var(--admin-muted)] mt-0.5">
                                    {evenement.detail}
                                </p>
                            )}
                        </div>
                    </li>
                )
            })}
        </ol>
    )
}
