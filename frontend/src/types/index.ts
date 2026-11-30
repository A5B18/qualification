/**
 * Types de l'application de suivi des agents QIP.
 *
 * Les noms reprennent ceux du diagramme de classes (section 4 du dossier).
 * LOT 1 : seuls les types du module « comptes » sont définis ; ceux des lots
 * 2 à 7 seront ajoutés à leur lot.
 */

// ─── Rôles (section 3) ───────────────────────────────────────────────────────

/** Les 7 rôles concrets stockés dans la table Role. */
export type LibelleRole =
    | 'administrateur'
    | 'agent'
    | 'mentor'
    | 'evaluateur'
    | 'instructeur'
    | 'chefUnite'
    | 'responsable'

export const INTITULES_ROLES: Record<LibelleRole, string> = {
    administrateur: 'Administrateur',
    agent: 'Agent',
    mentor: 'Mentor',
    evaluateur: 'Évaluateur',
    instructeur: 'Instructeur',
    chefUnite: "Chef d'unité",
    responsable: 'Responsable',
}

/**
 * « Approbateur » est un rôle **abstrait** : le chef d'unité et le responsable
 * en héritent tous les droits. Il n'est jamais stocké en base.
 */
export const ROLES_APPROBATEUR: LibelleRole[] = ['chefUnite', 'responsable']

export interface Role {
    id: number
    libelle: LibelleRole
    intitule: string
}

// ─── Unite ───────────────────────────────────────────────────────────────────

export interface Unite {
    id: number
    code: string
    libelle: string
    localisation?: string
    pays?: string
    description?: string
    active?: boolean
    nombreAgents?: number
}

// ─── Utilisateur ─────────────────────────────────────────────────────────────

export interface Utilisateur {
    id: number
    matricule: string
    identifiant: string
    nom: string
    prenom: string
    nomComplet: string
    email: string
    telephone?: string
    photo?: string | null
    dateRecrutement?: string | null
    /** RG13 — un agent appartient à une seule unité. */
    unite: Unite | null
    /** RG22 — un utilisateur peut cumuler plusieurs rôles. */
    roles: LibelleRole[]
    actif: boolean
    dateCreation?: string
    /** Présents sur /comptes/moi/ uniquement. */
    estAdministrateur?: boolean
    estApprobateur?: boolean
}

// ─── Tableau de bord (UC1) ───────────────────────────────────────────────────

export interface IndicateurTableauDeBord {
    libelle: string
    valeur: number | string
}

export interface BlocTableauDeBord {
    role: LibelleRole
    titre: string
    description: string
    chemin: string
    indicateurs: IndicateurTableauDeBord[]
}

export interface TableauDeBord {
    utilisateur: Utilisateur
    blocs: BlocTableauDeBord[]
}

// ─── Journal des connexions (UC5) ────────────────────────────────────────────

export type ResultatConnexion = 'succes' | 'echec'

export interface TraceConnexion {
    id: number
    utilisateur: number | null
    utilisateurMatricule: string | null
    utilisateurNom: string | null
    identifiantSaisi: string
    resultat: ResultatConnexion
    adresseIP: string | null
    navigateur: string
    dateHeure: string
}

// ─── Pagination de l'API ─────────────────────────────────────────────────────

export interface PageApi<T> {
    count: number
    next: string | null
    previous: string | null
    results: T[]
}
