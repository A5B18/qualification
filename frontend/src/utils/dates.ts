import { useState } from 'react'

const MS_PER_DAY = 86_400_000

/**
 * Horodatage stable pour la durée de vie du composant.
 *
 * `Date.now()` appelé directement pendant le rendu est une fonction impure :
 * deux rendus successifs peuvent produire des valeurs différentes, et deux
 * lignes d'une même liste peuvent être calculées sur des instants différents.
 * On fige donc la référence une seule fois par montage du composant.
 */
export function useNow(): number {
    const [now] = useState(() => Date.now())
    return now
}

/**
 * Nombre de jours (arrondi au supérieur) entre `now` et `date`.
 * Valeur positive = échéance future, négative = échéance dépassée.
 */
export function daysUntil(date: string | null | undefined, now: number): number {
    if (!date) return Number.NaN
    const target = new Date(date).getTime()
    if (Number.isNaN(target)) return Number.NaN
    return Math.ceil((target - now) / MS_PER_DAY)
}

/** Seuil métier ASECNA : l'évaluation de fin de période est déclenchée à J-14. */
export const EVALUATION_ALERT_DAYS = 14

/** True si l'échéance tombe dans la fenêtre d'alerte (J-14) et n'est pas dépassée. */
export function isWithinAlertWindow(daysLeft: number): boolean {
    return !Number.isNaN(daysLeft) && daysLeft <= EVALUATION_ALERT_DAYS && daysLeft > 0
}

/**
 * Formate une date ISO en jj/mm/aaaa, ou '—' si absente/invalide.
 *
 * Conservé pour les écrans mis de côté (lots 2 à 7) ; le code actif appelle
 * `formaterDate`, dont celui-ci reprend l'implémentation.
 */
export function formatDate(date: string | null | undefined): string {
    return formaterDate(date)
}

/** Reconnaît une date seule, sans heure : « 2026-10-02 ». */
const DATE_SEULE = /^(\d{4})-(\d{2})-(\d{2})$/

/**
 * Formate une date en jj/mm/aaaa, ou « — » si elle est absente.
 *
 * Une date seule ne porte pas de fuseau : la confier à `Date` la ramène à
 * minuit UTC, et un navigateur réglé à l'ouest de Greenwich afficherait la
 * veille. On la réécrit donc telle quelle, sans passer par `Date`.
 */
export function formaterDate(valeur: string | null | undefined): string {
    if (!valeur) return '—'

    const seule = DATE_SEULE.exec(valeur)
    if (seule) return `${seule[3]}/${seule[2]}/${seule[1]}`

    const date = new Date(valeur)
    return Number.isNaN(date.getTime()) ? '—' : date.toLocaleDateString('fr-FR')
}

/**
 * Formate un horodatage en « jj/mm/aaaa à hh:mm ».
 *
 * Les secondes sont écartées : elles n'aident à rien pour une remise de copie
 * ou une production de document. Le journal des connexions, lui, les garde —
 * c'est une trace de sécurité, où la seconde compte (RG12).
 */
export function formaterDateHeure(valeur: string | null | undefined): string {
    if (!valeur) return '—'

    const date = new Date(valeur)
    if (Number.isNaN(date.getTime())) return '—'

    const heure = date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
    return `${date.toLocaleDateString('fr-FR')} à ${heure}`
}

/** Formate un intervalle ; une fin encore inconnue se lit « en cours ». */
export function formaterPeriode(
    debut: string | null | undefined,
    fin: string | null | undefined,
): string {
    return `${formaterDate(debut)} → ${fin ? formaterDate(fin) : 'en cours'}`
}
