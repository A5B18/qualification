import type { ReactNode } from 'react'

/**
 * Jauge — une proportion, lue d'un coup d'œil.
 *
 * Reprise des `progress` / `progress-bar` du template DAPPN. Employée là où
 * un chiffre seul ne dit pas s'il est suffisant :
 *
 *   - la banque de questions, partie par partie, contre le tirage demandé
 *     (RG4, RG21) : « 4 questions en technique » ne veut rien dire tant
 *     qu'on ne sait pas qu'il en faut 10 ;
 *   - le cycle de maintien de qualification, qui court sur deux ans (RG20).
 *
 * La valeur est toujours écrite en chiffres à côté : une barre seule ne se
 * lit pas précisément, et ne se lit pas du tout par un lecteur d'écran.
 */

export type TonJauge = 'marque' | 'succes' | 'attente' | 'refus' | 'info' | 'kaki'

const REMPLISSAGES: Record<TonJauge, string> = {
    marque: 'bg-asecna-600',
    succes: 'bg-succes-600',
    attente: 'bg-attente-500',
    refus: 'bg-refus-600',
    // Le bleu ciel du logo.
    info: 'bg-ciel-400',
    // Le kaki du logo : formations, stages et cours.
    kaki: 'bg-kaki-400',
}

export interface JaugeProps {
    libelle: ReactNode
    valeur: number
    /** Le total visé. Une valeur au-delà remplit la jauge sans la déborder. */
    total: number
    ton?: TonJauge
    /** Texte à droite ; par défaut « valeur / total ». */
    annotation?: ReactNode
    /** Message affiché sous la jauge quand elle n'atteint pas le total. */
    manque?: ReactNode
}

export default function Jauge({
    libelle, valeur, total, ton = 'marque', annotation, manque,
}: JaugeProps) {
    const proportion = total > 0 ? Math.min(100, Math.round((valeur / total) * 100)) : 0
    const insuffisant = valeur < total

    return (
        <div>
            <div className="flex items-baseline justify-between gap-3 mb-1.5">
                <span className="text-sm font-semibold text-[var(--admin-text)]">
                    {libelle}
                </span>
                <span className="text-sm text-[var(--admin-muted)] tabular-nums shrink-0">
                    {annotation ?? `${valeur} / ${total}`}
                </span>
            </div>

            <div
                className="h-2 rounded-full bg-[var(--admin-surface-soft)] overflow-hidden"
                role="progressbar"
                aria-valuenow={valeur}
                aria-valuemin={0}
                aria-valuemax={total}
                aria-label={typeof libelle === 'string' ? libelle : undefined}
            >
                <div
                    className={`h-full rounded-full transition-[width] duration-500
                                ${REMPLISSAGES[ton]}`}
                    style={{ width: `${proportion}%` }}
                />
            </div>

            {insuffisant && manque && (
                <p className="text-xs text-attente-700 mt-1.5">{manque}</p>
            )}
        </div>
    )
}
