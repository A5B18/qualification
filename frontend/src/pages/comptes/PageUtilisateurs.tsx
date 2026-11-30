import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { messageErreurApi, rolesApi, unitesApi, utilisateursApi } from '../../api'
import type { LibelleRole, Role, Unite, Utilisateur } from '../../types'
import { INTITULES_ROLES } from '../../types'

/**
 * UC2 — Gérer les comptes et dossiers des agents (DS19).
 *
 * Liste filtrable des utilisateurs et formulaire de création. L'attribution
 * des rôles (UC3) se fait ici à la création, et depuis la fiche ensuite.
 */
export default function PageUtilisateurs() {
    const [utilisateurs, setUtilisateurs] = useState<Utilisateur[]>([])
    const [unites, setUnites] = useState<Unite[]>([])
    const [roles, setRoles] = useState<Role[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [formulaireOuvert, setFormulaireOuvert] = useState(false)

    // Filtres de la liste
    const [recherche, setRecherche] = useState('')
    const [filtreUnite, setFiltreUnite] = useState('')
    const [filtreRole, setFiltreRole] = useState('')
    const [filtreActif, setFiltreActif] = useState('')

    async function charger() {
        setChargement(true)
        setErreur(null)
        try {
            const reponse = await utilisateursApi.lister({
                recherche: recherche || undefined,
                unite: filtreUnite || undefined,
                role: filtreRole || undefined,
                actif: (filtreActif || undefined) as 'true' | 'false' | undefined,
            })
            setUtilisateurs(reponse.data.results ?? [])
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }

    useEffect(() => {
        void charger()
        // Les filtres déclenchent un rechargement.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [recherche, filtreUnite, filtreRole, filtreActif])

    useEffect(() => {
        unitesApi.lister().then((r) => setUnites(r.data.results ?? [])).catch(() => undefined)
        rolesApi.lister().then((r) => setRoles(r.data ?? [])).catch(() => undefined)
    }, [])

    return (
        <div className="space-y-6">
            <header className="flex flex-wrap items-center justify-between gap-3">
                <div>
                    <h1 className="text-2xl font-bold text-slate-900">Comptes et dossiers</h1>
                    <p className="text-sm text-slate-600">UC2 · UC3 — administration des agents</p>
                </div>
                <button
                    type="button"
                    onClick={() => setFormulaireOuvert((ouvert) => !ouvert)}
                    className="rounded bg-blue-700 text-white px-4 py-2 text-sm font-medium hover:bg-blue-800"
                >
                    {formulaireOuvert ? 'Fermer le formulaire' : 'Créer un compte'}
                </button>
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

            {formulaireOuvert && (
                <FormulaireCreation
                    unites={unites}
                    roles={roles}
                    surSucces={(texte) => {
                        setMessage(texte)
                        setFormulaireOuvert(false)
                        void charger()
                    }}
                    surErreur={setErreur}
                />
            )}

            {/* ── Filtres ──────────────────────────────────────────────── */}
            <section className="bg-white rounded-lg shadow p-4 grid gap-3 sm:grid-cols-4">
                <input
                    type="search"
                    placeholder="Matricule, nom, courriel…"
                    aria-label="Rechercher un agent"
                    value={recherche}
                    onChange={(e) => setRecherche(e.target.value)}
                    className="rounded border border-slate-300 px-3 py-2 text-sm"
                />
                <select
                    aria-label="Filtrer par unité"
                    value={filtreUnite}
                    onChange={(e) => setFiltreUnite(e.target.value)}
                    className="rounded border border-slate-300 px-3 py-2 text-sm"
                >
                    <option value="">Toutes les unités</option>
                    {unites.map((unite) => (
                        <option key={unite.id} value={unite.id}>{unite.libelle}</option>
                    ))}
                </select>
                <select
                    aria-label="Filtrer par rôle"
                    value={filtreRole}
                    onChange={(e) => setFiltreRole(e.target.value)}
                    className="rounded border border-slate-300 px-3 py-2 text-sm"
                >
                    <option value="">Tous les rôles</option>
                    {roles.map((role) => (
                        <option key={role.id} value={role.libelle}>{role.intitule}</option>
                    ))}
                </select>
                <select
                    aria-label="Filtrer par état"
                    value={filtreActif}
                    onChange={(e) => setFiltreActif(e.target.value)}
                    className="rounded border border-slate-300 px-3 py-2 text-sm"
                >
                    <option value="">Actifs et désactivés</option>
                    <option value="true">Actifs seulement</option>
                    <option value="false">Désactivés seulement</option>
                </select>
            </section>

            {/* ── Liste ────────────────────────────────────────────────── */}
            <section className="bg-white rounded-lg shadow overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-slate-600">Chargement…</p>
                ) : utilisateurs.length === 0 ? (
                    <p className="p-4 text-slate-600">Aucun compte ne correspond à ces critères.</p>
                ) : (
                    <table className="w-full text-sm">
                        <caption className="sr-only">Liste des comptes</caption>
                        <thead className="bg-slate-50 text-left text-slate-700">
                            <tr>
                                <th scope="col" className="px-4 py-2 font-medium">Matricule</th>
                                <th scope="col" className="px-4 py-2 font-medium">Nom</th>
                                <th scope="col" className="px-4 py-2 font-medium">Identifiant</th>
                                <th scope="col" className="px-4 py-2 font-medium">Unité</th>
                                <th scope="col" className="px-4 py-2 font-medium">Rôles</th>
                                <th scope="col" className="px-4 py-2 font-medium">État</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {utilisateurs.map((utilisateur) => (
                                <tr key={utilisateur.id} className="hover:bg-slate-50">
                                    <td className="px-4 py-2 font-mono text-xs">
                                        <Link
                                            to={`/comptes/utilisateurs/${utilisateur.id}`}
                                            className="text-blue-700 hover:underline"
                                        >
                                            {utilisateur.matricule}
                                        </Link>
                                    </td>
                                    <td className="px-4 py-2">{utilisateur.nomComplet}</td>
                                    <td className="px-4 py-2 text-slate-600">{utilisateur.identifiant}</td>
                                    <td className="px-4 py-2 text-slate-600">
                                        {utilisateur.unite?.code ?? '—'}
                                    </td>
                                    <td className="px-4 py-2">
                                        <span className="flex flex-wrap gap-1">
                                            {utilisateur.roles.map((role) => (
                                                <span
                                                    key={role}
                                                    className="rounded bg-blue-50 text-blue-800 px-1.5 py-0.5 text-xs"
                                                >
                                                    {INTITULES_ROLES[role] ?? role}
                                                </span>
                                            ))}
                                        </span>
                                    </td>
                                    <td className="px-4 py-2">
                                        {utilisateur.actif ? (
                                            <span className="text-green-700">Actif</span>
                                        ) : (
                                            <span className="text-red-700">Désactivé</span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </section>
        </div>
    )
}

// =============================================================================
// Formulaire de création (DS19)
// =============================================================================

function FormulaireCreation({
    unites,
    roles,
    surSucces,
    surErreur,
}: {
    unites: Unite[]
    roles: Role[]
    surSucces: (message: string) => void
    surErreur: (message: string) => void
}) {
    const [enCours, setEnCours] = useState(false)
    const [rolesChoisis, setRolesChoisis] = useState<LibelleRole[]>(['agent'])

    function basculerRole(libelle: LibelleRole) {
        setRolesChoisis((actuels) =>
            actuels.includes(libelle)
                ? actuels.filter((role) => role !== libelle)
                : [...actuels, libelle],
        )
    }

    async function soumettre(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = new FormData(evenement.currentTarget)
        setEnCours(true)
        try {
            const reponse = await utilisateursApi.creer({
                matricule: formulaire.get('matricule'),
                identifiant: formulaire.get('identifiant'),
                nom: formulaire.get('nom'),
                prenom: formulaire.get('prenom'),
                email: formulaire.get('email'),
                telephone: formulaire.get('telephone') || '',
                dateRecrutement: formulaire.get('dateRecrutement') || null,
                unite: Number(formulaire.get('unite')),
                roles: rolesChoisis,
            })
            const provisoire = reponse.data.motDePasseProvisoire
            surSucces(
                provisoire
                    ? `Compte créé. Mot de passe provisoire à communiquer : ${provisoire}`
                    : 'Compte créé.',
            )
        } catch (exception) {
            surErreur(messageErreurApi(exception))
        } finally {
            setEnCours(false)
        }
    }

    return (
        <form onSubmit={soumettre} className="bg-white rounded-lg shadow p-5 space-y-4">
            <h2 className="text-lg font-semibold text-slate-900">Nouveau compte</h2>

            <div className="grid gap-4 sm:grid-cols-2">
                <Champ nom="matricule" libelle="Matricule" requis />
                <Champ nom="identifiant" libelle="Identifiant de connexion" requis />
                <Champ nom="nom" libelle="Nom" requis />
                <Champ nom="prenom" libelle="Prénom" requis />
                <Champ nom="email" libelle="Adresse électronique" type="email" requis />
                <Champ nom="telephone" libelle="Téléphone" />
                <Champ nom="dateRecrutement" libelle="Date de recrutement" type="date" />
                <div>
                    <label htmlFor="unite" className="block text-sm font-medium text-slate-700 mb-1">
                        Unité <span className="text-red-600">*</span>
                    </label>
                    <select
                        id="unite"
                        name="unite"
                        required
                        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                    >
                        <option value="">Choisir une unité…</option>
                        {unites.map((unite) => (
                            <option key={unite.id} value={unite.id}>
                                {unite.code} — {unite.libelle}
                            </option>
                        ))}
                    </select>
                    <p className="text-xs text-slate-500 mt-1">
                        RG13 — un agent appartient à une seule unité.
                    </p>
                </div>
            </div>

            {/* UC3 — cases à cocher des rôles */}
            <fieldset>
                <legend className="text-sm font-medium text-slate-700 mb-2">
                    Rôles <span className="text-red-600">*</span>
                </legend>
                <div className="flex flex-wrap gap-3">
                    {roles.map((role) => (
                        <label key={role.id} className="flex items-center gap-2 text-sm">
                            <input
                                type="checkbox"
                                checked={rolesChoisis.includes(role.libelle)}
                                onChange={() => basculerRole(role.libelle)}
                            />
                            {role.intitule}
                        </label>
                    ))}
                </div>
                <p className="text-xs text-slate-500 mt-1">
                    RG22 — plusieurs rôles peuvent être cumulés ; au moins un est obligatoire.
                </p>
            </fieldset>

            <button
                type="submit"
                disabled={enCours || rolesChoisis.length === 0}
                className="rounded bg-blue-700 text-white px-4 py-2 text-sm font-medium
                           hover:bg-blue-800 disabled:bg-slate-300"
            >
                {enCours ? 'Création…' : 'Créer le compte'}
            </button>
        </form>
    )
}

function Champ({
    nom,
    libelle,
    type = 'text',
    requis = false,
}: {
    nom: string
    libelle: string
    type?: string
    requis?: boolean
}) {
    return (
        <div>
            <label htmlFor={nom} className="block text-sm font-medium text-slate-700 mb-1">
                {libelle} {requis && <span className="text-red-600">*</span>}
            </label>
            <input
                id={nom}
                name={nom}
                type={type}
                required={requis}
                className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            />
        </div>
    )
}
