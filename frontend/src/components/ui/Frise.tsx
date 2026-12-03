import type { ReactNode } from 'react'
import { AlertTriangle, Check, CircleSlash, Minus, type LucideIcon } from 'lucide-react'

/**
 * Frise d'avancement — les étapes d'un parcours, du départ à l'arrivée.
 *
 * Reprise du `timeline-stepper` du template DAPPN (`suivi.html`) :
 * cercles reliés par un trait, le trait franchi se colore, l'étape courante
 * ressort. Réimplémentée en Tailwind, le template étant écrit pour Bootstrap.
 *
 * Deux dispositions, selon la place :
 *   - horizontale à partir de 768 px, comme dans le template ;
 *   - verticale en dessous, parce qu'une frise horizontale de six étapes
 *     devient illisible sur un téléphone.
 *
 * Les quatre états d'une étape :
 *   `franchie`  elle est derrière nous — coche
 *   `courante`  c'est là qu'on en est — pastille pleine, anneau coloré
 *   `avenir`    pas encore atteinte — cercle vide, numéro
 *   `sautee`    le parcours est passé outre : l'agent a atteint un jalon
 *               plus avancé sans passer par celui-ci. Marquer « franchi »
 *               un jalon qui n'a jamais eu lieu ferait dire à la frise
 *               quelque chose de faux.
 *   `alerte`    atteinte, mais quelque chose cloche (essai non concluant,
 *               maintien échu, contrat rompu) — triangle, teinte d'alerte
 */

export type EtatEtape =
    | 'franchie' | 'courante' | 'avenir' | 'alerte' | 'barree' | 'sautee'

export interface EtapeFrise {
    /** Libellé affiché sous le cercle. */
    libelle: string
    /** Précision sous le libellé : une date, un état, un reste à faire. */
    detail?: ReactNode
    etat: EtatEtape
    /** Icône de l'étape ; remplacée par la coche quand l'étape est franchie. */
    icone?: LucideIcon
}

export interface FriseProps {
    etapes: EtapeFrise[]
    /** Intitulé lu par les lecteurs d'écran. */
    intitule?: string
}

/** Cercle, trait et libellé : ce qui change d'un état à l'autre. */
const APPARENCE: Record<EtatEtape, {
    cercle: string
    trait: string
    libelle: string
}> = {
    franchie: {
        cercle: 'bg-succes-600 border-succes-600 text-white',
        trait: 'bg-succes-600',
        libelle: 'text-[var(--admin-text)]',
    },
    courante: {
        cercle: 'bg-asecna-600 border-asecna-600 text-white ring-4 ring-asecna-600/15',
        trait: 'bg-[var(--admin-border)]',
        libelle: 'text-asecna-700 font-bold',
    },
    alerte: {
        cercle: 'bg-attente-500 border-attente-500 text-attente-900 ring-4 ring-attente-500/20',
        trait: 'bg-attente-500',
        libelle: 'text-attente-700 font-bold',
    },
    barree: {
        cercle: 'bg-refus-600 border-refus-600 text-white ring-4 ring-refus-600/15',
        trait: 'bg-refus-600',
        libelle: 'text-refus-700 font-bold',
    },
    avenir: {
        cercle: 'bg-[var(--admin-surface)] border-[var(--admin-border)] text-[var(--admin-muted)]',
        trait: 'bg-[var(--admin-border)]',
        libelle: 'text-[var(--admin-muted)]',
    },
    // Jalon sauté : le trait reste celui du chemin parcouru — l'agent est bien
    // passé par là chronologiquement — mais le cercle dit qu'il n'a pas eu lieu.
    sautee: {
        cercle: 'bg-[var(--admin-surface-soft)] border-[var(--admin-border)] '
            + 'border-dashed text-[var(--admin-muted)]',
        trait: 'bg-succes-600',
        libelle: 'text-[var(--admin-muted)]',
    },
}

/** Ce que porte le cercle : coche, icône, triangle ou numéro. */
function contenuCercle(etape: EtapeFrise, rang: number) {
    if (etape.etat === 'franchie') return <Check size={20} aria-hidden="true" />
    if (etape.etat === 'alerte') return <AlertTriangle size={18} aria-hidden="true" />
    if (etape.etat === 'barree') return <CircleSlash size={18} aria-hidden="true" />
    if (etape.etat === 'sautee') return <Minus size={18} aria-hidden="true" />
    if (etape.icone) {
        const Icone = etape.icone
        return <Icone size={18} aria-hidden="true" />
    }
    return <span aria-hidden="true">{rang}</span>
}

/** Mot lu par les lecteurs d'écran, pour que l'état ne tienne pas qu'à la couleur. */
const MOT_ETAT: Record<EtatEtape, string> = {
    franchie: 'étape franchie',
    courante: 'étape en cours',
    alerte: 'étape en alerte',
    barree: 'parcours interrompu',
    avenir: 'étape à venir',
    sautee: 'étape non suivie',
}

export default function Frise({ etapes, intitule = 'Avancement du parcours' }: FriseProps) {
    return (
        <ol className="md:flex md:items-start" aria-label={intitule}>
            {etapes.map((etape, index) => {
                const apparence = APPARENCE[etape.etat]
                const premier = index === 0
                // Le trait qui précède une étape prend la couleur de l'étape
                // précédente : c'est le chemin déjà parcouru qu'il montre.
                const traitAmont = premier
                    ? null
                    : APPARENCE[etapes[index - 1].etat].trait

                return (
                    <li
                        key={etape.libelle}
                        className="relative flex md:flex-col md:flex-1 md:items-center
                                   md:text-center gap-3 md:gap-0 pb-6 md:pb-0 last:pb-0"
                    >
                        {/* ── Trait, horizontal au-dessus de 768 px ───────── */}
                        {!premier && (
                            <span
                                aria-hidden="true"
                                className={`hidden md:block absolute h-1 rounded-full
                                            ${traitAmont}`}
                                style={{ top: 23, left: '-50%', right: '50%' }}
                            />
                        )}

                        {/* ── Trait, vertical en dessous de 768 px ────────── */}
                        {index < etapes.length - 1 && (
                            <span
                                aria-hidden="true"
                                className={`md:hidden absolute w-1 rounded-full
                                            ${apparence.trait}`}
                                style={{ left: 23, top: 48, bottom: 0 }}
                            />
                        )}

                        <span
                            className={`relative z-10 shrink-0 grid place-items-center
                                        w-12 h-12 rounded-full border-[3px] font-bold
                                        transition-colors md:mb-3 ${apparence.cercle}`}
                        >
                            {contenuCercle(etape, index + 1)}
                        </span>

                        <span className="min-w-0 md:px-1">
                            <span className={`block text-sm leading-snug ${apparence.libelle}`}>
                                {etape.libelle}
                            </span>
                            {etape.detail && (
                                <span className="block text-xs text-[var(--admin-muted)] mt-0.5">
                                    {etape.detail}
                                </span>
                            )}
                            <span className="sr-only"> — {MOT_ETAT[etape.etat]}</span>
                        </span>
                    </li>
                )
            })}
        </ol>
    )
}
