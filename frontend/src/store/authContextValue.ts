import { createContext, useContext } from 'react'

import type { LibelleRole, Utilisateur } from '../types'
import { ROLES_APPROBATEUR } from '../types'

export interface ContexteAuthentification {
    /** Utilisateur connecte, ou null. */
    utilisateur: Utilisateur | null
    /** Vrai tant que la session n'a pas ete verifiee au demarrage. */
    chargementInitial: boolean
    /** Vrai pendant une connexion en cours. */
    connexionEnCours: boolean
    connexion: (identifiant: string, motDePasse: string) => Promise<void>
    deconnexion: () => Promise<void>
    rafraichirProfil: () => Promise<void>
    /** Vrai si l'utilisateur detient ce role. */
    aRole: (role: LibelleRole) => boolean
    /** Vrai si l'utilisateur detient au moins un des roles donnes. */
    aUnDesRoles: (...roles: LibelleRole[]) => boolean
    /** Role abstrait « Approbateur » : chef d'unite ou responsable. */
    estApprobateur: boolean
    estAdministrateur: boolean
}

export const AuthContext = createContext<ContexteAuthentification | null>(null)

export function useAuth(): ContexteAuthentification {
    const contexte = useContext(AuthContext)
    if (contexte === null) {
        throw new Error("useAuth doit etre utilise a l'interieur de <AuthProvider>.")
    }
    return contexte
}

/** Role abstrait « Approbateur » (section 3 du dossier). */
export function estRoleApprobateur(role: LibelleRole): boolean {
    return ROLES_APPROBATEUR.includes(role)
}
