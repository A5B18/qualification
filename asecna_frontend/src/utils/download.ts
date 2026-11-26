/**
 * Enregistrement d'un fichier reçu de l'API.
 *
 * Un lien `href` direct vers l'API ne porte pas l'en-tête `Authorization` :
 * les points d'entrée de téléchargement étant authentifiés, un simple
 * `<a href>` recevrait un 401. On passe donc par le client axios — qui injecte
 * le jeton et sait le rafraîchir — puis on remet le contenu reçu au
 * navigateur.
 */

import { apiErrorMessage } from '../api/client'

/** Nom proposé par le serveur dans `Content-Disposition`, s'il en donne un. */
function nomDepuisEnTete(disposition: unknown): string | null {
    if (typeof disposition !== 'string') return null
    // `filename*=UTF-8''…` (RFC 5987) d'abord, `filename="…"` ensuite.
    const etoile = /filename\*=UTF-8''([^;]+)/i.exec(disposition)
    if (etoile) {
        try {
            return decodeURIComponent(etoile[1])
        } catch {
            return etoile[1]
        }
    }
    const simple = /filename="?([^";]+)"?/i.exec(disposition)
    return simple ? simple[1] : null
}

export interface ReponseFichier {
    data: Blob
    headers?: Record<string, unknown> | { [k: string]: unknown }
}

/**
 * Déclenche l'enregistrement du fichier porté par la réponse.
 *
 * @param reponse réponse axios obtenue avec `responseType: 'blob'`
 * @param nomParDefaut nom utilisé si le serveur n'en propose pas
 */
export function enregistrerFichier(reponse: ReponseFichier, nomParDefaut: string): void {
    const nom = nomDepuisEnTete(
        (reponse.headers as Record<string, unknown> | undefined)?.['content-disposition'],
    ) ?? nomParDefaut

    const url = URL.createObjectURL(reponse.data)
    const lien = document.createElement('a')
    lien.href = url
    lien.download = nom
    document.body.appendChild(lien)
    lien.click()
    lien.remove()
    // L'URL d'objet retient le fichier en mémoire tant qu'elle vit.
    URL.revokeObjectURL(url)
}

/**
 * Lit un `Blob` en texte, quel que soit le moteur.
 *
 * `Blob.text()` manque à Safari antérieur à 14, aux Edge d'avant Chromium et
 * au jsdom des tests. Les deux replis couvrent ces cas plutôt que de laisser
 * le message du serveur se perdre là où il est le plus utile : quand un
 * téléchargement échoue.
 */
function viaFileReader(blob: Blob): Promise<string> {
    return new Promise((resoudre, rejeter) => {
        const lecteur = new FileReader()
        lecteur.onload = () => resoudre(String(lecteur.result ?? ''))
        lecteur.onerror = () => rejeter(lecteur.error)
        lecteur.readAsText(blob)
    })
}

async function lireBlob(blob: Blob): Promise<string> {
    // Chaque voie est tentée puis abandonnée en silence : `Blob.text()` manque
    // au jsdom des tests, et `new Response(blob)` refuse un Blob qui ne vient
    // pas de la même implémentation. On ne sait pas laquelle répondra, donc on
    // les essaie dans l'ordre du plus direct au plus ancien.
    const tentatives: Array<() => Promise<string>> = []

    const natif = (blob as { text?: () => Promise<string> }).text
    if (typeof natif === 'function') tentatives.push(() => natif.call(blob))
    if (typeof FileReader === 'function') tentatives.push(() => viaFileReader(blob))
    if (typeof Response === 'function') tentatives.push(() => new Response(blob).text())

    for (const tentative of tentatives) {
        try {
            return await tentative()
        } catch {
            // Voie indisponible : on passe à la suivante.
        }
    }
    return ''
}

/**
 * Récupère et enregistre un fichier, en remontant un message lisible.
 *
 * Le corps d'une erreur arrive ici en `Blob` (puisque la requête demandait un
 * blob) : `apiErrorMessage` n'y lirait rien, et l'utilisateur recevrait
 * « Le fichier n'a pas pu être téléchargé » là où le serveur disait
 * précisément pourquoi. On relit donc ce corps avant d'en extraire le message.
 *
 * @returns `null` si le fichier est enregistré, sinon le message à afficher.
 */
export async function telechargerFichier(
    requete: () => Promise<ReponseFichier>,
    nomParDefaut: string,
    secours = "Le fichier n'a pas pu être téléchargé.",
): Promise<string | null> {
    try {
        enregistrerFichier(await requete(), nomParDefaut)
        return null
    } catch (erreur) {
        const corps = (erreur as { response?: { data?: unknown } })?.response?.data
        if (corps instanceof Blob) {
            try {
                const json = JSON.parse(await lireBlob(corps)) as {
                    error?: { message?: string }
                }
                if (json.error?.message) return json.error.message
            } catch {
                // Corps illisible ou non JSON : message générique.
            }
        }
        return apiErrorMessage(erreur, secours)
    }
}
