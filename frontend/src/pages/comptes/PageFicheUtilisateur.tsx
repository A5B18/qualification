import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { messageErreurApi, rolesApi, utilisateursApi } from '../../api'
import type { LibelleRole, Role, Utilisateur } from '../../types'
import { INTITULES_ROLES } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Users } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'

/**
 * UC2 / UC3 — fiche d'un utilisateur.
 *
 * Affiche l'identité et le rattachement, permet d'attribuer les rôles
 * (cases à cocher, UC3) et de désactiver ou réactiver le compte.
 */
export default function PageFicheUtilisateur() {
    const confirmer = useConfirmation()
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

        // ENF1 — un compte désactivé n'accède plus à rien : l'agent se
        // retrouve dehors sans préavis. On fait recopier le matricule.
        const accepte = utilisateur.actif
            ? await confirmer({
                titre: `Désactiver le compte de ${utilisateur.nomComplet} ?`,
                consequence: "L'agent ne pourra plus se connecter, et perdra "
                    + "l'accès à ses évaluations, ses documents et son carnet "
                    + '(ENF1). Ses données sont conservées.',
                libelleAction: 'Désactiver le compte',
                gravite: 'danger',
                saisieAttendue: utilisateur.matricule,
            })
            : await confirmer({
                titre: `Réactiver le compte de ${utilisateur.nomComplet} ?`,
                message: "L'agent pourra de nouveau se connecter avec son "
                    + 'identifiant habituel.',
                libelleAction: 'Réactiver',
            })
        if (!accepte) return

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
        // Le mot de passe actuel de l'agent cesse de fonctionner aussitôt.
        const accepte = await confirmer({
            titre: 'Réinitialiser le mot de passe ?',
            message: `Un mot de passe provisoire sera engendré pour `
                + `${utilisateur?.nomComplet ?? "l'agent"}.`,
            consequence: 'Son mot de passe actuel cessera immédiatement de '
                + "fonctionner. Le provisoire ne sera affiché qu'une fois : "
                + 'notez-le avant de fermer la page.',
            libelleAction: 'Réinitialiser',
            gravite: 'avertissement',
        })
        if (!accepte) return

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

    if (chargement) return <p className="text-[var(--text-muted)]">Chargement de la fiche…</p>

    if (erreur && !utilisateur) {
        return (
            <div className="space-y-3">
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
                <Link to="/comptes/utilisateurs" className="text-asecna-700 hover:underline text-sm">
                    ← Retour à la liste
                </Link>
            </div>
        )
    }

    if (!utilisateur) return null

    return (
        <div className="space-y-6">
            <PageHeader
                titre={utilisateur.nomComplet}
                icone={Users}
                sousTitre={
                    <span className="font-mono">
                        {utilisateur.matricule} · {utilisateur.identifiant}
                    </span>
                }
                fil={[
                    { label: 'Comptes et dossiers', to: '/comptes/utilisateurs' },
                    { label: utilisateur.nomComplet },
                ]}
            />

            {message && (
                <p className="alerte alerte-succes">
                    {message}
                </p>
            )}
            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            <section className="card overflow-hidden">
                {/* Anatomie de profil du template : bandeau, puis la photo
                    qui déborde dessus. */}
                <div className="profil-banniere" aria-hidden="true" />

                <div className="flex flex-wrap items-end gap-4 mb-5">
                    {utilisateur.photo ? (
                        <img
                            src={utilisateur.photo}
                            alt=""
                            aria-hidden="true"
                            className="avatar avatar-xl profil-photo"
                        />
                    ) : (
                        <span aria-hidden="true" className="avatar avatar-xl profil-photo">
                            {`${utilisateur.prenom[0] ?? ''}${utilisateur.nom[0] ?? ''}`
                                .toUpperCase()}
                        </span>
                    )}

                    <div className="min-w-0 flex-1">
                        <p className="text-lg font-bold text-[var(--admin-text)]">
                            {utilisateur.nomComplet}
                        </p>
                        <p className="text-sm text-[var(--admin-muted)] font-mono">
                            {utilisateur.matricule}
                        </p>
                    </div>

                    <span
                        className={`badge ${
                            utilisateur.actif ? 'badge-success' : 'badge-danger'
                        }`}
                    >
                        {utilisateur.actif ? 'Compte actif' : 'Compte désactivé'}
                    </span>
                </div>

                <dl className="liste-infos sm:grid-cols-2">
                    <div>
                        <dt>Identifiant de connexion</dt>
                        <dd className="font-mono">{utilisateur.identifiant}</dd>
                    </div>
                    <div>
                        <dt>Adresse électronique</dt>
                        <dd className="truncate">{utilisateur.email}</dd>
                    </div>
                    <div>
                        <dt>Téléphone</dt>
                        <dd>{utilisateur.telephone || '—'}</dd>
                    </div>
                    <div>
                        <dt>Date de recrutement</dt>
                        <dd>
                            {utilisateur.dateRecrutement
                                ? new Date(utilisateur.dateRecrutement)
                                    .toLocaleDateString('fr-FR')
                                : '—'}
                        </dd>
                    </div>
                    <div className="sm:col-span-2">
                        <dt>Unité</dt>
                        <dd>
                            {utilisateur.unite
                                ? `${utilisateur.unite.code} — ${utilisateur.unite.libelle}`
                                : '—'}
                        </dd>
                    </div>
                </dl>
            </section>

            {/* UC3 — attribution des rôles */}
            <section className="card">
                <h2 className="text-lg font-semibold text-[var(--text-strong)] mb-1">Rôles</h2>
                <p className="text-xs text-[var(--text-muted)] mb-3">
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
                    className="btn btn-primary text-white px-4 py-2 text-sm font-medium
 disabled:bg-slate-300"
                >
                    {enregistrement ? 'Enregistrement…' : 'Enregistrer les rôles'}
                </button>
            </section>

            <section className="card">
                <h2 className="text-lg font-semibold text-[var(--text-strong)] mb-3">Actions</h2>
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
                        className="rounded border border-[var(--border-strong)] px-4 py-2 text-sm font-medium
 text-[var(--text)] hover:bg-[var(--surface-muted)]"
                    >
                        Réinitialiser le mot de passe
                    </button>
                </div>
                <p className="text-xs text-[var(--text-muted)] mt-3">
                    Un compte ne se supprime pas : la désactivation préserve l'historique (ENF3).
                </p>
            </section>
        </div>
    )
}

