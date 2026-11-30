import { useEffect, useState, type FormEvent } from 'react'

import { messageErreurApi, unitesApi } from '../../api'
import type { Unite } from '../../types'

/**
 * UC4 — Gérer les unités.
 *
 * Liste et formulaire des unités. ENF9 : aucune unité n'est écrite en dur,
 * l'application est extensible à d'autres unités que la QIP.
 */
export default function PageUnites() {
    const [unites, setUnites] = useState<Unite[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enCours, setEnCours] = useState(false)
    const [enEdition, setEnEdition] = useState<Unite | null>(null)

    async function charger() {
        setChargement(true)
        try {
            const reponse = await unitesApi.lister()
            setUnites(reponse.data.results ?? [])
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }

    useEffect(() => {
        void charger()
    }, [])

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
        if (!window.confirm(`Supprimer l'unité « ${unite.libelle} » ?`)) return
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
            <header>
                <h1 className="text-2xl font-bold text-slate-900">Unités</h1>
                <p className="text-sm text-slate-600">UC4 — gestion des unités d'affectation</p>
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

            <form onSubmit={soumettre} className="bg-white rounded-lg shadow p-5 space-y-4">
                <h2 className="text-lg font-semibold text-slate-900">
                    {enEdition ? `Modifier « ${enEdition.libelle} »` : 'Nouvelle unité'}
                </h2>
                <div className="grid gap-4 sm:grid-cols-2">
                    <Champ nom="code" libelle="Code" requis defaut={enEdition?.code} />
                    <Champ nom="libelle" libelle="Libellé" requis defaut={enEdition?.libelle} />
                    <Champ nom="localisation" libelle="Localisation" defaut={enEdition?.localisation} />
                    <Champ nom="pays" libelle="Pays" defaut={enEdition?.pays} />
                </div>
                <div>
                    <label htmlFor="description" className="block text-sm font-medium text-slate-700 mb-1">
                        Description
                    </label>
                    <textarea
                        id="description"
                        name="description"
                        rows={2}
                        defaultValue={enEdition?.description ?? ''}
                        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                    />
                </div>
                <div className="flex gap-3">
                    <button
                        type="submit"
                        disabled={enCours}
                        className="rounded bg-blue-700 text-white px-4 py-2 text-sm font-medium
                                   hover:bg-blue-800 disabled:bg-slate-300"
                    >
                        {enCours ? 'Enregistrement…' : enEdition ? 'Enregistrer' : "Créer l'unité"}
                    </button>
                    {enEdition && (
                        <button
                            type="button"
                            onClick={() => setEnEdition(null)}
                            className="rounded border border-slate-300 px-4 py-2 text-sm text-slate-700"
                        >
                            Annuler
                        </button>
                    )}
                </div>
            </form>

            <section className="bg-white rounded-lg shadow overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-slate-600">Chargement…</p>
                ) : unites.length === 0 ? (
                    <p className="p-4 text-slate-600">Aucune unité enregistrée.</p>
                ) : (
                    <table className="w-full text-sm">
                        <caption className="sr-only">Liste des unités</caption>
                        <thead className="bg-slate-50 text-left text-slate-700">
                            <tr>
                                <th scope="col" className="px-4 py-2 font-medium">Code</th>
                                <th scope="col" className="px-4 py-2 font-medium">Libellé</th>
                                <th scope="col" className="px-4 py-2 font-medium">Localisation</th>
                                <th scope="col" className="px-4 py-2 font-medium">Agents</th>
                                <th scope="col" className="px-4 py-2 font-medium">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {unites.map((unite) => (
                                <tr key={unite.id} className="hover:bg-slate-50">
                                    <td className="px-4 py-2 font-mono text-xs">{unite.code}</td>
                                    <td className="px-4 py-2">{unite.libelle}</td>
                                    <td className="px-4 py-2 text-slate-600">
                                        {unite.localisation || '—'}
                                    </td>
                                    <td className="px-4 py-2">{unite.nombreAgents ?? 0}</td>
                                    <td className="px-4 py-2">
                                        <div className="flex gap-3">
                                            <button
                                                type="button"
                                                onClick={() => setEnEdition(unite)}
                                                className="text-blue-700 hover:underline"
                                            >
                                                Modifier
                                            </button>
                                            <button
                                                type="button"
                                                onClick={() => supprimer(unite)}
                                                className="text-red-700 hover:underline"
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
            <label htmlFor={nom} className="block text-sm font-medium text-slate-700 mb-1">
                {libelle} {requis && <span className="text-red-600">*</span>}
            </label>
            <input
                id={nom}
                name={nom}
                type="text"
                required={requis}
                // `key` force la réinitialisation du champ quand on passe en édition.
                key={defaut ?? ''}
                defaultValue={defaut ?? ''}
                className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            />
        </div>
    )
}
