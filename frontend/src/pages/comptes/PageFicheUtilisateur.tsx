import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { messageErreurApi, rolesApi, utilisateursApi } from '../../api'
import type { LibelleRole, Role, Utilisateur } from '../../types'
import { INTITULES_ROLES } from '../../types'

/**
 * UC2 / UC3 — fiche d'un utilisateur.
 *
 * Affiche l'identité et le rattachement, permet d'attribuer les rôles
 * (cases à cocher, UC3) et de désactiver ou réactiver le compte.
 */
export default function PageFicheUtilisateur() {
    const { id } = useParams<{ id: string }>()
    const identifiantNumerique = Number(id)

    const [utilisateur, setUtilisateur] = useState<Utilisateur | null>(null)
    const [roles, setRoles] = useState<Role[]>([])
    const [rolesChoisis, setRolesChoisis] = useState<LibelleRole[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enregistrement, setEnregistrement] = useState(false)

    const charger = useCallback(async () => {
        setChargement(true)
        setErreur(null)
        try {
            const reponse = await utilisateursApi.detail(identifiantNumerique)
            setUtilisateur(reponse.data)
            setRolesChoisis(reponse.data.roles)
        } catch (exception) {
            setErreur(messageErreurApi(exception, "Fiche introuvable ou accès refusé."))
        } finally {
            setChargement(false)
        }
    }, [identifiantNumerique])

    useEffect(() => {
        void charger()
    }, [charger])

    useEffect(() => {
        rolesApi.lister().then((r) => setRoles(r.data ?? [])).catch(() => undefined)
    }, [])

    function basculerRole(libelle: LibelleRole) {
        setRolesChoisis((actuels) =>
            actuels.includes(libelle)
                ? actuels.filter((role) => role !== libelle)
                : [...actuels, libelle],
        )
    }

    async function enregistrerRoles() {
        setEnregistrement(true)
        setErreur(null)
        setMessage(null)
        try {
            const reponse = await utilisateursApi.attribuerRoles(
                identifiantNumerique, rolesChoisis,
            )
            setUtilisateur(reponse.data)
            setMessage('Rôles mis à jour.')
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnregistrement(false)
        }
    }

    async function basculerActivation() {
        if (!utilisateur) return
        setErreur(null)
        setMessage(null)
        try {
            const reponse = utilisateur.actif
                ? await utilisateursApi.desactiver(identifiantNumerique)
                : await utilisateursApi.reactiver(identifiantNumerique)
            setUtilisateur(reponse.data)
            setMessage(reponse.data.actif ? 'Compte réactivé.' : 'Compte désactivé.')
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    async function reinitialiserMotDePasse() {
        setErreur(null)
        setMessage(null)
        try {
            const reponse = await utilisateursApi.reinitialiserMotDePasse(identifiantNumerique)
            setMessage(
                `Mot de passe provisoire à communiquer : ${reponse.data.motDePasseProvisoire}`,
            )
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    if (chargement) return <p className="text-slate-600">Chargement de la fiche…</p>

    if (erreur && !utilisateur) {
        return (
            <div className="space-y-3">
                <p role="alert" className="text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
                    {erreur}
                </p>
                <Link to="/comptes/utilisateurs" className="text-blue-700 hover:underline text-sm">
                    ← Retour à la liste
                </Link>
            </div>
        )
    }

    if (!utilisateur) return null

    return (
        <div className="space-y-6">
            <header>
                <Link to="/comptes/utilisateurs" className="text-sm text-blue-700 hover:underline">
                    ← Comptes et dossiers
                </Link>
                <h1 className="text-2xl font-bold text-slate-900 mt-1">
                    {utilisateur.nomComplet}
                </h1>
                <p className="text-sm text-slate-600 font-mono">{utilisateur.matricule}</p>
            </header>

            {message && (
                <p className="text-sm text-green-800 bg-green-50 border border-green-200 rounded px-3 py-2">
                    {message}
                </p>
            )}
            {erreur && (
                <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
                    {erreur}
                </p>
            )}

            <section className="bg-white rounded-lg shadow p-5">
                <h2 className="text-lg font-semibold text-slate-900 mb-3">Identité</h2>
                <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-2 text-sm">
                    <Ligne libelle="Identifiant de connexion" valeur={utilisateur.identifiant} />
                    <Ligne libelle="Adresse électronique" valeur={utilisateur.email} />
                    <Ligne libelle="Téléphone" valeur={utilisateur.telephone || '—'} />
                    <Ligne
                        libelle="Date de recrutement"
                        valeur={utilisateur.dateRecrutement ?? '—'}
                    />
                    <Ligne
                        libelle="Unité"
                        valeur={
                            utilisateur.unite
                                ? `${utilisateur.unite.code} — ${utilisateur.unite.libelle}`
                                : '—'
                        }
                    />
                    <Ligne
                        libelle="État du compte"
                        valeur={utilisateur.actif ? 'Actif' : 'Désactivé'}
                    />
                </dl>
            </section>

            {/* UC3 — attribution des rôles */}
            <section className="bg-white rounded-lg shadow p-5">
                <h2 className="text-lg font-semibold text-slate-900 mb-1">Rôles</h2>
                <p className="text-xs text-slate-500 mb-3">
                    RG22 — plusieurs rôles peuvent être cumulés ; au moins un est obligatoire.
                </p>
                <div className="flex flex-wrap gap-3 mb-4">
                    {roles.map((role) => (
                        <label key={role.id} className="flex items-center gap-2 text-sm">
                            <input
                                type="checkbox"
                                checked={rolesChoisis.includes(role.libelle)}
                                onChange={() => basculerRole(role.libelle)}
                            />
                            {INTITULES_ROLES[role.libelle] ?? role.intitule}
                        </label>
                    ))}
                </div>
                <button
                    type="button"
                    onClick={enregistrerRoles}
                    disabled={enregistrement || rolesChoisis.length === 0}
                    className="rounded bg-blue-700 text-white px-4 py-2 text-sm font-medium
                               hover:bg-blue-800 disabled:bg-slate-300"
                >
                    {enregistrement ? 'Enregistrement…' : 'Enregistrer les rôles'}
                </button>
            </section>

            <section className="bg-white rounded-lg shadow p-5">
                <h2 className="text-lg font-semibold text-slate-900 mb-3">Actions</h2>
                <div className="flex flex-wrap gap-3">
                    <button
                        type="button"
                        onClick={basculerActivation}
                        className={`rounded px-4 py-2 text-sm font-medium text-white ${
                            utilisateur.actif
                                ? 'bg-red-700 hover:bg-red-800'
                                : 'bg-green-700 hover:bg-green-800'
                        }`}
                    >
                        {utilisateur.actif ? 'Désactiver le compte' : 'Réactiver le compte'}
                    </button>
                    <button
                        type="button"
                        onClick={reinitialiserMotDePasse}
                        className="rounded border border-slate-300 px-4 py-2 text-sm font-medium
                                   text-slate-700 hover:bg-slate-50"
                    >
                        Réinitialiser le mot de passe
                    </button>
                </div>
                <p className="text-xs text-slate-500 mt-3">
                    Un compte ne se supprime pas : la désactivation préserve l'historique (ENF3).
                </p>
            </section>
        </div>
    )
}

function Ligne({ libelle, valeur }: { libelle: string; valeur: string }) {
    return (
        <div className="flex justify-between sm:block">
            <dt className="text-slate-600">{libelle}</dt>
            <dd className="font-medium text-slate-900">{valeur}</dd>
        </div>
    )
}
