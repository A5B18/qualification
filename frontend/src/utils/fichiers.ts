/**
 * Mise en forme des tailles de fichier.
 *
 * Les pièces du dossier et les supports de cours affichaient leur taille en
 * mégaoctets arrondis au centième : un PDF de 3 Ko — ce que pèsent les
 * documents engendrés par l'application — s'y lisait « 0.00 Mo ». L'unité
 * suit désormais la taille réelle, et la virgule est celle du français.
 */

/** Un nombre en français : virgule décimale, pas de zéros inutiles. */
function nombre(valeur: number, decimales: number): string {
    return valeur.toLocaleString('fr-FR', {
        minimumFractionDigits: 0,
        maximumFractionDigits: decimales,
    })
}

/**
 * Rend une taille en octets lisible : « 842 o », « 4,1 Ko », « 2,35 Mo ».
 * RG24 plafonne les téléversements à 5 Mo, l'échelle s'arrête donc là.
 */
export function formaterTaille(octets: number | null | undefined): string {
    if (octets === null || octets === undefined || Number.isNaN(octets)) return '—'
    if (octets < 1024) return `${nombre(octets, 0)} o`
    if (octets < 1024 * 1024) return `${nombre(octets / 1024, 1)} Ko`
    return `${nombre(octets / 1024 / 1024, 2)} Mo`
}
