import axios, { AxiosError } from 'axios'

/**
 * Module unique d'appel à l'API (exigence du dossier : « un module unique
 * d'appel à l'API »).
 *
 * Authentification par **session Django + jeton CSRF**. Le dossier interdit
 * explicitement les jetons : « N'utilise pas de jetons (JWT) ». Il n'y a donc
 * plus ni stockage de jeton, ni intercepteur de rafraîchissement.
 *
 * React et l'API partageant la même origine (relais Vite en développement,
 * Nginx en exploitation), l'URL de base est relative : le cookie de session
 * et le cookie CSRF circulent naturellement.
 */

export const API_BASE = '/api/v1'

const api = axios.create({
    baseURL: API_BASE,
    headers: { 'Content-Type': 'application/json' },
    // Indispensable pour que le navigateur joigne le cookie de session.
    withCredentials: true,
    // Django attend le jeton CSRF dans cet en-tête, lu depuis ce cookie.
    xsrfCookieName: 'csrftoken',
    xsrfHeaderName: 'X-CSRFToken',
})

// ─── Jeton CSRF ──────────────────────────────────────────────────────────────

/** Lit une valeur de cookie côté navigateur. */
function lireCookie(nom: string): string | null {
    const prefixe = `${nom}=`
    const trouve = document.cookie
        .split(';')
        .map((morceau) => morceau.trim())
        .find((morceau) => morceau.startsWith(prefixe))
    return trouve ? decodeURIComponent(trouve.slice(prefixe.length)) : null
}

/**
 * S'assure que le cookie `csrftoken` est posé.
 *
 * À appeler au démarrage de l'application : sans ce cookie, la toute première
 * écriture — la connexion elle-même — serait refusée par Django.
 */
export async function assurerJetonCsrf(): Promise<void> {
    if (lireCookie('csrftoken')) return
    await api.get('/comptes/csrf/')
}

// Axios ne pose l'en-tête X-CSRFToken que si le cookie existe au moment de la
// requête ; on le relit donc systématiquement avant chaque écriture.
const METHODES_ECRITURE = ['post', 'put', 'patch', 'delete']

api.interceptors.request.use(async (config) => {
    const methode = (config.method ?? 'get').toLowerCase()
    if (METHODES_ECRITURE.includes(methode)) {
        let jeton = lireCookie('csrftoken')
        if (!jeton) {
            await assurerJetonCsrf()
            jeton = lireCookie('csrftoken')
        }
        if (jeton) {
            config.headers.set('X-CSRFToken', jeton)
        }
    }
    // Laisser le navigateur poser le bon Content-Type (avec sa frontière)
    // lorsqu'on téléverse un fichier.
    if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
        config.headers.delete('Content-Type')
    }
    return config
})

// ─── Session expirée ─────────────────────────────────────────────────────────

/** Renvoie vers la page de connexion sans provoquer de boucle de redirection. */
function renvoyerVersConnexion() {
    if (!window.location.pathname.startsWith('/connexion')) {
        window.location.href = '/connexion'
    }
}

api.interceptors.response.use(
    (reponse) => reponse,
    (erreur: AxiosError) => {
        const code = erreur.response?.status
        const url = erreur.config?.url ?? ''
        // 401/403 sur une route authentifiée = session expirée ou fermée.
        // On ne redirige pas depuis les routes de connexion elles-mêmes, ni
        // depuis un refus de rôle (ENF2), qui doit rester affiché à l'écran.
        const routeDeConnexion =
            url.includes('/comptes/connexion/') || url.includes('/comptes/csrf/')
        const refusDeRole =
            code === 403 &&
            typeof erreur.response?.data === 'object' &&
            (erreur.response?.data as Record<string, unknown>)?.detail === undefined

        if (code === 401 && !routeDeConnexion) {
            renvoyerVersConnexion()
        } else if (code === 403 && !routeDeConnexion && !refusDeRole) {
            renvoyerVersConnexion()
        }
        return Promise.reject(erreur)
    },
)

// ─── Messages d'erreur ───────────────────────────────────────────────────────

/**
 * Extrait un message lisible d'une erreur de l'API.
 *
 * Le back-end normalise ses erreurs en `{ error: { code, message, details } }`
 * (voir core/exceptions.py).
 */
export function messageErreurApi(
    erreur: unknown,
    repli = "Une erreur est survenue.",
): string {
    const donnees = (erreur as AxiosError<Record<string, any>>)?.response?.data
    if (!donnees) {
        const message = (erreur as Error)?.message
        return message && message !== 'Network Error' ? message : repli
    }
    if (typeof donnees === 'string') return donnees
    if (donnees.error?.message) {
        const details = donnees.error.details
        if (details && typeof details === 'object') {
            const premier = Object.entries(details)[0]
            if (premier) {
                const [champ, valeur] = premier
                const texte = Array.isArray(valeur) ? valeur[0] : valeur
                return `${donnees.error.message} (${champ} : ${texte})`
            }
        }
        return donnees.error.message
    }
    if (donnees.detail) return String(donnees.detail)
    // Erreurs de validation brutes de DRF : { champ: ["message"] }
    const premier = Object.entries(donnees)[0]
    if (premier) {
        const [champ, valeur] = premier
        const texte = Array.isArray(valeur) ? valeur[0] : valeur
        return champ === 'non_field_errors' ? String(texte) : `${champ} : ${texte}`
    }
    return repli
}

export default api
