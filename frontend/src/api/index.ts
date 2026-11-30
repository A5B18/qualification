/**
 * Fonctions d'appel à l'API, regroupées par module de la conception.
 *
 * LOT 1 : seules les routes du module « comptes » sont couvertes
 * (UC1 à UC5). Les routes des lots 2 à 7 seront ajoutées à leur lot.
 *
 * Routes exposées par le back-end :
 *   /comptes/csrf/                  → dépose le cookie CSRF
 *   /comptes/connexion/             → UC1, ouvre la session
 *   /comptes/deconnexion/           → ferme la session
 *   /comptes/moi/                   → profil de l'utilisateur connecté
 *   /comptes/moi/mot-de-passe/      → changement de mot de passe
 *   /comptes/tableau-de-bord/       → un bloc par rôle détenu
 *   /comptes/utilisateurs/          → UC2, UC3
 *   /comptes/unites/                → UC4
 *   /comptes/roles/                 → libellés des rôles
 *   /comptes/journal-connexions/    → UC5
 */

import type {
    BlocTableauDeBord,
    PageApi,
    Role,
    TableauDeBord,
    TraceConnexion,
    Unite,
    Utilisateur,
} from '../types'
import api from './client'

export { assurerJetonCsrf, messageErreurApi } from './client'
export type { BlocTableauDeBord, TableauDeBord }

// ─── UC1 — Authentification ──────────────────────────────────────────────────

export const authentificationApi = {
    /** DS01 — saisirIdentifiants(identifiant, motDePasse). */
    connexion: (identifiant: string, motDePasse: string) =>
        api.post<Utilisateur>('/comptes/connexion/', { identifiant, motDePasse }),

    deconnexion: () => api.post('/comptes/deconnexion/'),

    moi: () => api.get<Utilisateur>('/comptes/moi/'),

    modifierMonProfil: (donnees: FormData | Partial<Utilisateur>) =>
        api.patch<Utilisateur>('/comptes/moi/', donnees),

    changerMotDePasse: (ancienMotDePasse: string, nouveauMotDePasse: string) =>
        api.post('/comptes/moi/mot-de-passe/', { ancienMotDePasse, nouveauMotDePasse }),

    tableauDeBord: () => api.get<TableauDeBord>('/comptes/tableau-de-bord/'),
}

// ─── UC2 / UC3 — Comptes et rôles ────────────────────────────────────────────

export interface FiltresUtilisateurs {
    recherche?: string
    unite?: number | string
    role?: string
    actif?: 'true' | 'false'
    page?: number
}

export const utilisateursApi = {
    lister: (filtres: FiltresUtilisateurs = {}) =>
        api.get<PageApi<Utilisateur>>('/comptes/utilisateurs/', { params: filtres }),

    detail: (id: number) => api.get<Utilisateur>(`/comptes/utilisateurs/${id}/`),

    creer: (donnees: Record<string, unknown>) =>
        api.post<Utilisateur & { motDePasseProvisoire?: string }>(
            '/comptes/utilisateurs/', donnees,
        ),

    modifier: (id: number, donnees: Record<string, unknown>) =>
        api.patch<Utilisateur>(`/comptes/utilisateurs/${id}/`, donnees),

    /** UC3 — cases à cocher des rôles dans la fiche utilisateur. */
    attribuerRoles: (id: number, roles: string[]) =>
        api.put<Utilisateur>(`/comptes/utilisateurs/${id}/roles/`, { roles }),

    desactiver: (id: number) =>
        api.post<Utilisateur>(`/comptes/utilisateurs/${id}/desactiver/`),

    reactiver: (id: number) =>
        api.post<Utilisateur>(`/comptes/utilisateurs/${id}/reactiver/`),

    reinitialiserMotDePasse: (id: number) =>
        api.post<{ motDePasseProvisoire: string }>(
            `/comptes/utilisateurs/${id}/reinitialiser-mot-de-passe/`,
        ),
}

// ─── UC4 — Unités ────────────────────────────────────────────────────────────

export const unitesApi = {
    lister: () => api.get<PageApi<Unite>>('/comptes/unites/'),
    detail: (id: number) => api.get<Unite>(`/comptes/unites/${id}/`),
    creer: (donnees: Partial<Unite>) => api.post<Unite>('/comptes/unites/', donnees),
    modifier: (id: number, donnees: Partial<Unite>) =>
        api.patch<Unite>(`/comptes/unites/${id}/`, donnees),
    supprimer: (id: number) => api.delete(`/comptes/unites/${id}/`),
}

export const rolesApi = {
    lister: () => api.get<Role[]>('/comptes/roles/'),
}

// ─── UC5 — Journal des connexions ────────────────────────────────────────────

export interface FiltresJournal {
    utilisateur?: number | string
    resultat?: 'succes' | 'echec'
    depuis?: string
    jusqua?: string
    page?: number
}

export const journalApi = {
    lister: (filtres: FiltresJournal = {}) =>
        api.get<PageApi<TraceConnexion>>('/comptes/journal-connexions/', { params: filtres }),
}

export default api
