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
 * Messages pour les pannes qui ne viennent pas de l'application, mais de ce
 * qui se trouve entre le navigateur et elle : le relais Vite en
 * développement, Nginx en exploitation, ou Django tombé avant d'avoir pu
 * répondre en JSON.
 *
 * Dans ces cas-là le serveur applicatif n'a rien à dire — il n'a pas été
 * joint, ou il n'a pas atteint le code qui formule les erreurs. Le numéro
 * reste dans la phrase : c'est ce que l'utilisateur rapportera au support.
 */
const MESSAGES_PAR_STATUT: Record<number, string> = {
    413: "Le fichier dépasse la taille autorisée.",
    429: "Trop de demandes en peu de temps. Patientez avant de réessayer.",
    500: "Le serveur n'a pas pu traiter la demande (erreur 500). "
        + "Réessayez ; si cela se reproduit, prévenez l'administrateur.",
    502: "Le serveur ne répond pas (erreur 502). "
        + "Vérifiez qu'il est démarré, puis réessayez.",
    503: "Le service est momentanément indisponible (erreur 503). "
        + "Réessayez dans un instant.",
    504: "Le serveur met trop de temps à répondre (erreur 504). Réessayez.",
}

/**
 * Forme du corps d'erreur, telle que `core/exceptions.py` la normalise.
 *
 * `[champ: string]` couvre les erreurs de validation brutes de DRF, qui
 * arrivent sous la forme `{ champ: ["message"] }` quand une vue répond sans
 * passer par le gestionnaire global.
 */
interface CorpsErreur {
    error?: { message?: string; details?: Record<string, unknown> | null }
    detail?: unknown
    [champ: string]: unknown
}

/**
 * Vrai si le corps de la réponse est une page web, et non un message.
 *
 * Django en `DEBUG` répond en HTML dès que l'erreur échappe à DRF : 3 877
 * octets pour une simple adresse inconnue sous `/api/`, **et la liste des
 * routes de l'application** avec. Nginx et le relais Vite ont leurs propres
 * pages. Rendue telle quelle dans une boîte d'alerte, cette page remplissait
 * l'écran et donnait à lire la plomberie.
 */
function estUnePageWeb(corps: string): boolean {
    const debut = corps.trimStart().slice(0, 200).toLowerCase()
    return debut.startsWith('<!doctype')
        || debut.startsWith('<html')
        || debut.includes('<title')
}

/**
 * Extrait un message lisible d'une erreur de l'API.
 *
 * Le back-end normalise ses erreurs en `{ error: { code, message, details } }`
 * (voir core/exceptions.py) : c'est le cas courant, traité en dernier ici.
 *
 * Les cas traités avant sont ceux où **il n'y a pas de message du serveur**,
 * et où la fonction rendait jusqu'ici ce qu'elle trouvait sous la main :
 *
 * - *aucune réponse* — le serveur n'a pas été joint. Axios pose alors son
 *   propre texte, en anglais ;
 * - *réponse sans corps exploitable* — quand Django est arrêté, le relais
 *   Vite répond `500`, `text/plain`, **zéro octet** (mesuré). `response.data`
 *   valait `''`, la fonction retombait sur `erreur.message` et l'écran de
 *   connexion affichait « Request failed with status code 500 » ;
 * - *réponse en HTML* — rendue intégralement, page de débogage comprise.
 *
 * Le `repli` du demandeur reste employé pour les statuts sans phrase dédiée.
 * Il cède en revanche aux messages de transport : sur l'écran de connexion il
 * vaut « Identifiants invalides. », et serveur éteint, cette phrase accuserait
 * l'utilisateur d'une faute qu'il n'a pas commise.
 */
export function messageErreurApi(
    erreur: unknown,
    repli = "Une erreur est survenue.",
): string {
    // Une erreur qui ne vient pas d'Axios vient de notre propre code : son
    // message est déjà écrit pour être lu.
    if (!axios.isAxiosError(erreur)) {
        return (erreur as Error)?.message || repli
    }

    const reponse = (erreur as AxiosError<CorpsErreur | string>).response
    if (!reponse) {
        return erreur.code === 'ECONNABORTED'
            ? "Le serveur met trop de temps à répondre. Réessayez."
            : "Impossible de joindre le serveur. "
              + "Vérifiez qu'il est démarré, puis réessayez."
    }

    const repliDuStatut = () => MESSAGES_PAR_STATUT[reponse.status] ?? repli

    const donnees = reponse.data
    if (!donnees) return repliDuStatut()
    if (typeof donnees === 'string') {
        const texte = donnees.trim()
        return !texte || estUnePageWeb(texte) ? repliDuStatut() : texte
    }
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
