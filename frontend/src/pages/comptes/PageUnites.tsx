import { useEffect, useState, type FormEvent } from 'react'

import { messageErreurApi, unitesApi } from '../../api'
import type { Unite } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Building2 } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'

/**
 * UC4 — Gérer les unités.
 *
 * Liste et formulaire des unités. ENF9 : aucune unité n'est écrite en dur,
 * l'application est extensible à d'autres unités que la QIP.
 */
export default function PageUnites() {
    const confirmer = useConfirmation()
    const [unites, setUnites] = useState<Unite[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enCours, setEnCours] = useState(false)
    const [enEdition, setEnEdition] = useState<Unite | null>(null)

    async function charger() {
        setChargement(true)
        try {
            const reponse = await unitesApi.lister({
                page, page_size: LIGNES_PAR_PAGE,
            })
            setUnites(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }

    // eslint-disable-next-line react-hooks/exhaustive-deps
    // `charger` est redéfinie à chaque rendu : la dépendance utile est la page.
    useEffect(() => {
        void charger()
    }, [page])

    async function soumettre(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)
        const valeurs: Partial<Unite> = {
            code: String(donnees.get('code') ?? ''),
            libelle: String(donnees.get('libelle') ?? ''),
            localisation: String(donnees.get('localisation') ?? ''),
            pays: String(donnees.get('pays') ?? ''),
            description: String(donnees.get('description') ?? ''),
        }

        setEnCours(true)
        setErreur(null)
        setMessage(null)
        try {
            if (enEdition) {
                await unitesApi.modifier(enEdition.id, valeurs)
                setMessage('Unité modifiée.')
            } else {
                await unitesApi.creer(valeurs)
                setMessage('Unité créée.')
            }
            formulaire.reset()
            setEnEdition(null)
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnCours(false)
        }
    }

    async function supprimer(unite: Unite) {
        // La FK `Utilisateur.unite` est PROTECT : le serveur refuse si l'unité
        // compte encore des agents. On le dit avant, plutôt qu'après l'erreur.
        if (!(await confirmer({
            titre: `Supprimer l'unité « ${unite.libelle} » ?`,
            consequence: 'La suppression est refusée si des agents y sont encore '
                + "rattachés : réaffectez-les d'abord.",
            libelleAction: "Supprimer l'unité",
            gravite: 'danger',
        }))) return
        setErreur(null)
        setMessage(null)
        try {
            await unitesApi.supprimer(unite.id)
            setMessage('Unité supprimée.')
            await charger()
        } catch (exception) {
            // La clé étrangère est PROTECT : l'API refuse si des agents y sont affectés.
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Unités"
                icone={Building2}
                sousTitre="Gestion des unités d'affectation"
                fil={[{ label: 'Administration' }, { label: "Unités" }]}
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

            <form onSubmit={soumettre} className="card space-y-4">
                <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                    {enEdition ? `Modifier « ${enEdition.libelle} »` : 'Nouvelle unité'}
                </h2>
                <div className="grid gap-4 sm:grid-cols-2">
                    <Champ nom="code" libelle="Code" requis defaut={enEdition?.code} />
                    <Champ nom="libelle" libelle="Libellé" requis defaut={enEdition?.libelle} />
                    <Champ nom="localisation" libelle="Localisation" defaut={enEdition?.localisation} />
                    <Champ nom="pays" libelle="Pays" defaut={enEdition?.pays} />
                </div>
                <div>
                    <label htmlFor="description" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Description
                    </label>
                    <textarea
                        id="description"
                        name="description"
                        rows={2}
                        defaultValue={enEdition?.description ?? ''}
                        className="w-full form-control"
                    />
                </div>
                <div className="flex gap-3">
                    <button
                        type="submit"
                        disabled={enCours}
                        className="btn btn-primary"
                    >
                        {enCours ? 'Enregistrement…' : enEdition ? 'Enregistrer' :"Créer l'unité"}
                    </button>
                    {enEdition && (
                        <button
                            type="button"
                            onClick={() => setEnEdition(null)}
                            className="rounded border border-[var(--border-strong)] px-4 py-2 text-sm text-[var(--text)]"
                        >
                            Annuler
                        </button>
                    )}
                </div>
            </form>

            <section className="card card-flush overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : unites.length === 0 ? (
                    <EtatVide
                        titre="Aucune unité"
                        message="Créez la première unité : chaque agent doit être rattaché à une unité, et une seule."
                        icone={Building2}
                    />
                ) : (
                    <table className="table-admin">
                        <caption className="sr-only">Liste des unités</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Code</th>
                                <th scope="col" className="font-medium">Libellé</th>
                                <th scope="col" className="font-medium">Localisation</th>
                                <th scope="col" className="font-medium">Agents</th>
                                <th scope="col" className="font-medium">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {unites.map((unite) => (
                                <tr key={unite.id} className="hover:bg-[var(--surface-muted)]">
                                    <td className="font-mono text-xs">{unite.code}</td>
                                    <td>{unite.libelle}</td>
                                    <td className="text-[var(--text-muted)]">
                                        {unite.localisation || '—'}
                                    </td>
                                    <td>{unite.nombreAgents ?? 0}</td>
                                    <td>
                                        <div className="flex gap-3">
                                            <button
                                                type="button"
                                                onClick={() => setEnEdition(unite)}
                                                className="text-asecna-700 hover:underline"
                                            >
                                                Modifier
                                            </button>
                                            <button
                                                type="button"
                                                onClick={() => supprimer(unite)}
                                                className="text-refus-700 hover:underline"
                                            >
                                                Supprimer
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}

                <Pagination
                    total={total} page={page} parPage={LIGNES_PAR_PAGE}
                    onChange={setPage} libelle="unité"
                />
            </section>
        </div>
    )
}

function Champ({
    nom,
    libelle,
    requis = false,
    defaut,
}: {
    nom: string
    libelle: string
    requis?: boolean
    defaut?: string
}) {
    return (
        <div>
            <label htmlFor={nom} className="block text-sm font-medium text-[var(--text)] mb-1">
                {libelle} {requis && <span className="text-refus-600">*</span>}
            </label>
            <input
                id={nom}
                name={nom}
                type="text"
                required={requis}
                // `key` force la réinitialisation du champ quand on passe en édition.
                key={defaut ?? ''}
                defaultValue={defaut ?? ''}
                className="w-full form-control"
            />
        </div>
    )
}
