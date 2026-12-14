import { useEffect, useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'

import { messageErreurApi, rolesApi, unitesApi, utilisateursApi } from '../../api'
import type { LibelleRole, Role, Unite, Utilisateur } from '../../types'
import { INTITULES_ROLES } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import CelluleAgent from '../../components/ui/CelluleAgent'
import { Users } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'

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

    // Filtres de la liste. La recherche peut arriver par l'URL : c'est ce que
    // fait le champ de recherche de l'en-tête (`?recherche=…`).
    const [parametresUrl] = useSearchParams()
    // Trente-deux comptes dépassent déjà la page de vingt servie par l'API.
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)

    /** Changer un filtre ramène à la première page. */
    function filtrer<T>(poser: (valeur: T) => void) {
        return (valeur: T) => {
            poser(valeur)
            setPage(1)
        }
    }

    const [recherche, setRecherche] = useState(parametresUrl.get('recherche') ?? '')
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
                page_size: LIGNES_PAR_PAGE,
                page,
            })
            setUtilisateurs(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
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
    }, [recherche, filtreUnite, filtreRole, filtreActif, page])

    useEffect(() => {
        const depuisUrl = parametresUrl.get('recherche')
        if (depuisUrl !== null && depuisUrl !== recherche) {
            setRecherche(depuisUrl)
        }
        // `recherche` est volontairement absent des dépendances : on ne
        // réagit qu'à l'arrivée d'un nouveau terme par l'URL, pas à la
        // frappe de l'utilisateur dans le champ de la page.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [parametresUrl])

    useEffect(() => {
        unitesApi.lister().then((r) => setUnites(r.data.results ?? [])).catch(() => undefined)
        rolesApi.lister().then((r) => setRoles(r.data ?? [])).catch(() => undefined)
    }, [])

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Comptes et dossiers"
                icone={Users}
                sousTitre="Administration des agents"
                fil={[{ label: 'Administration' }, { label: 'Comptes et dossiers' }]}
                actions={
                    <button
                        type="button"
                        onClick={() => setFormulaireOuvert((ouvert) => !ouvert)}
                        className="btn btn-primary"
                    >
                        {formulaireOuvert ? 'Fermer le formulaire' : 'Créer un compte'}
                    </button>
                }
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
            <section className="card grid gap-3 sm:grid-cols-4">
                <input
                    type="search"
                    placeholder="Matricule, nom, courriel…"
                    aria-label="Rechercher un agent"
                    value={recherche}
                    onChange={(e) => filtrer(setRecherche)(e.target.value)}
                    className="form-control"
                />
                <select
                    aria-label="Filtrer par unité"
                    value={filtreUnite}
                    onChange={(e) => filtrer(setFiltreUnite)(e.target.value)}
                    className="form-control"
                >
                    <option value="">Toutes les unités</option>
                    {unites.map((unite) => (
                        <option key={unite.id} value={unite.id}>{unite.libelle}</option>
                    ))}
                </select>
                <select
                    aria-label="Filtrer par rôle"
                    value={filtreRole}
                    onChange={(e) => filtrer(setFiltreRole)(e.target.value)}
                    className="form-control"
                >
                    <option value="">Tous les rôles</option>
                    {roles.map((role) => (
                        <option key={role.id} value={role.libelle}>{role.intitule}</option>
                    ))}
                </select>
                <select
                    aria-label="Filtrer par état"
                    value={filtreActif}
                    onChange={(e) => filtrer(setFiltreActif)(e.target.value)}
                    className="form-control"
                >
                    <option value="">Actifs et désactivés</option>
                    <option value="true">Actifs seulement</option>
                    <option value="false">Désactivés seulement</option>
                </select>
            </section>

            {/* ── Liste ────────────────────────────────────────────────── */}
            <section className="card card-flush overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : utilisateurs.length === 0 ? (
                    <EtatVide
                        titre="Aucun compte trouvé"
                        message="Essayez un autre terme, ou retirez les filtres de rôle et d'unité."
                        icone={Users}
                    />
                ) : (
                    <table className="table-admin">
                        <caption className="sr-only">Liste des comptes</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Agent</th>
                                <th scope="col" className="font-medium">Identifiant</th>
                                <th scope="col" className="font-medium">Unité</th>
                                <th scope="col" className="font-medium">Rôles</th>
                                <th scope="col" className="font-medium">État</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {utilisateurs.map((utilisateur) => (
                                <tr key={utilisateur.id} className="hover:bg-[var(--surface-muted)]">
                                    <td>
                                        <CelluleAgent agent={utilisateur} lien />
                                    </td>
                                    <td className="text-[var(--text-muted)]">{utilisateur.identifiant}</td>
                                    <td className="text-[var(--text-muted)]">
                                        {utilisateur.unite?.code ?? '—'}
                                    </td>
                                    <td>
                                        <span className="flex flex-wrap gap-1">
                                            {utilisateur.roles.map((role) => (
                                                <span
                                                    key={role}
                                                    className="rounded bg-asecna-50 text-asecna-800 px-1.5 py-0.5 text-xs"
                                                >
                                                    {INTITULES_ROLES[role] ?? role}
                                                </span>
                                            ))}
                                        </span>
                                    </td>
                                    <td>
                                        {utilisateur.actif ? (
                                            <span className="badge badge-success">Actif</span>
                                        ) : (
                                            <span className="badge badge-danger">Désactivé</span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </section>

            <Pagination
                total={total} page={page} parPage={LIGNES_PAR_PAGE}
                onChange={setPage} libelle="compte"
            />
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
        <form onSubmit={soumettre} className="card space-y-4">
            <h2 className="text-lg font-semibold text-[var(--text-strong)]">Nouveau compte</h2>

            <div className="grid gap-4 sm:grid-cols-2">
                <Champ nom="matricule" libelle="Matricule" requis />
                <Champ nom="identifiant" libelle="Identifiant de connexion" requis />
                <Champ nom="nom" libelle="Nom" requis />
                <Champ nom="prenom" libelle="Prénom" requis />
                <Champ nom="email" libelle="Adresse électronique" type="email" requis />
                <Champ nom="telephone" libelle="Téléphone" />
                <Champ nom="dateRecrutement" libelle="Date de recrutement" type="date" />
                <div>
                    <label htmlFor="unite" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Unité <span className="text-refus-600">*</span>
                    </label>
                    <select
                        id="unite"
                        name="unite"
                        required
                        className="w-full form-control"
                    >
                        <option value="">Choisir une unité…</option>
                        {unites.map((unite) => (
                            <option key={unite.id} value={unite.id}>
                                {unite.code} — {unite.libelle}
                            </option>
                        ))}
                    </select>
                    <p className="text-xs text-[var(--text-muted)] mt-1">
                        Un agent appartient à une seule unité.
                    </p>
                </div>
            </div>

            {/* UC3 — cases à cocher des rôles */}
            <fieldset>
                <legend className="text-sm font-medium text-[var(--text)] mb-2">
                    Rôles <span className="text-refus-600">*</span>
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
                <p className="text-xs text-[var(--text-muted)] mt-1">
                    Plusieurs rôles peuvent être cumulés ; au moins un est obligatoire.
                </p>
            </fieldset>

            <button
                type="submit"
                disabled={enCours || rolesChoisis.length === 0}
                className="btn btn-primary"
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
            <label htmlFor={nom} className="block text-sm font-medium text-[var(--text)] mb-1">
                {libelle} {requis && <span className="text-refus-600">*</span>}
            </label>
            <input
                id={nom}
                name={nom}
                type={type}
                required={requis}
                className="w-full form-control"
            />
        </div>
    )
}
