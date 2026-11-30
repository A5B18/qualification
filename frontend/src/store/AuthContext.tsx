import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { assurerJetonCsrf, authentificationApi } from '../api'
import type { LibelleRole, Utilisateur } from '../types'
import { ROLES_APPROBATEUR } from '../types'
import { AuthContext, type ContexteAuthentification } from './authContextValue'

/**
 * Fournisseur de session.
 *
 * L'authentification repose sur la **session Django** : il n'y a aucun jeton à
 * stocker côté navigateur. La session vit dans un cookie `HttpOnly` que le
 * code JavaScript ne peut pas lire ; l'état React ne conserve donc que le
 * profil renvoyé par `/comptes/moi/`.
 *
 * Au démarrage, on dépose le cookie CSRF puis on interroge `/comptes/moi/` :
 * si une session est encore ouverte, l'utilisateur reste connecté après un
 * rechargement de page.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
    const [utilisateur, setUtilisateur] = useState<Utilisateur | null>(null)
    const [chargementInitial, setChargementInitial] = useState(true)
    const [connexionEnCours, setConnexionEnCours] = useState(false)

    // Restauration de la session au démarrage.
    useEffect(() => {
        let annule = false

        async function restaurerSession() {
            try {
                // Sans ce cookie, la première écriture (la connexion) serait
                // refusée par la protection CSRF de Django.
                await assurerJetonCsrf()
                const reponse = await authentificationApi.moi()
                if (!annule) setUtilisateur(reponse.data)
            } catch {
                // Aucune session ouverte : cas normal au premier chargement.
                if (!annule) setUtilisateur(null)
            } finally {
                if (!annule) setChargementInitial(false)
            }
        }

        void restaurerSession()
        return () => {
            annule = true
        }
    }, [])

    const connexion = useCallback(async (identifiant: string, motDePasse: string) => {
        setConnexionEnCours(true)
        try {
            await assurerJetonCsrf()
            const reponse = await authentificationApi.connexion(identifiant, motDePasse)
            setUtilisateur(reponse.data)
        } finally {
            setConnexionEnCours(false)
        }
    }, [])

    const deconnexion = useCallback(async () => {
        try {
            await authentificationApi.deconnexion()
        } catch {
            // On déconnecte localement même si l'appel échoue.
        }
        setUtilisateur(null)
    }, [])

    const rafraichirProfil = useCallback(async () => {
        const reponse = await authentificationApi.moi()
        setUtilisateur(reponse.data)
    }, [])

    const aRole = useCallback(
        (role: LibelleRole) => Boolean(utilisateur?.roles?.includes(role)),
        [utilisateur],
    )

    const aUnDesRoles = useCallback(
        (...roles: LibelleRole[]) => roles.some((role) => aRole(role)),
        [aRole],
    )

    const valeur = useMemo<ContexteAuthentification>(
        () => ({
            utilisateur,
            chargementInitial,
            connexionEnCours,
            connexion,
            deconnexion,
            rafraichirProfil,
            aRole,
            aUnDesRoles,
            // Rôle abstrait « Approbateur » : chef d'unité ou responsable.
            estApprobateur:
                utilisateur?.estApprobateur ??
                ROLES_APPROBATEUR.some((role) => aRole(role)),
            estAdministrateur:
                utilisateur?.estAdministrateur ?? aRole('administrateur'),
        }),
        [
            utilisateur, chargementInitial, connexionEnCours,
            connexion, deconnexion, rafraichirProfil, aRole, aUnDesRoles,
        ],
    )

    return <AuthContext.Provider value={valeur}>{children}</AuthContext.Provider>
}
