/**
 * Mise en forme des nombres affichés.
 *
 * L'API renvoie les décimaux de Django tels quels : « 85.00 », « 66.67 »,
 * « 7.5 ». À l'écran, cela donnait un point décimal anglais et des zéros
 * inutiles. Ces deux fonctions rendent la forme française, sans toucher aux
 * valeurs envoyées au serveur — un champ de saisie garde la forme brute,
 * sans quoi `<input type="number">` refuserait la virgule.
 */

/** « 85.00 » → « 85 » ; « 66.67 » → « 66,67 » ; null → « — ». */
export function formaterNote(
    valeur: string | number | null | undefined,
    absent = '—',
): string {
    if (valeur === null || valeur === undefined || valeur === '') return absent
    const nombre = typeof valeur === 'number' ? valeur : Number(valeur)
    if (Number.isNaN(nombre)) return String(valeur)
    return nombre.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
}

/** « 7.5 » → « 7,5 h » ; 0 → « 0 h ». */
export function formaterHeures(valeur: string | number | null | undefined): string {
    const nombre = typeof valeur === 'number' ? valeur : Number(valeur ?? 0)
    if (Number.isNaN(nombre)) return '—'
    return `${nombre.toLocaleString('fr-FR', { maximumFractionDigits: 1 })} h`
}
