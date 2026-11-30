import { useEffect, useState } from 'react'

import { journalApi, messageErreurApi, utilisateursApi } from '../../api'
import type { TraceConnexion, Utilisateur } from '../../types'

const TAILLE_PAGE = 20

/**
 * UC5 — Consulter le journal des connexions (EF28).
 *
 * Journal paginé, filtrable par utilisateur et par date. RG12 : toute
 * connexion, réussie ou non, y figure. Réservé à l'administrateur (ENF2).
 */
export default function PageJournal() {
    const [traces, setTraces] = useState<TraceConnexion[]>([])
    const [total, setTotal] = useState(0)
    const [page, setPage] = useState(1)
    const [utilisateurs, setUtilisateurs] = useState<Utilisateur[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)

    const [filtreUtilisateur, setFiltreUtilisateur] = useState('')
    const [filtreResultat, setFiltreResultat] = useState('')
    const [depuis, setDepuis] = useState('')
    const [jusqua, setJusqua] = useState('')

    useEffect(() => {
        let annule = false
        setChargement(true)
        setErreur(null)

        journalApi
            .lister({
                utilisateur: filtreUtilisateur || undefined,
                resultat: (filtreResultat || undefined) as 'succes' | 'echec' | undefined,
                depuis: depuis || undefined,
                jusqua: jusqua || undefined,
                page,
            })
            .then((reponse) => {
                if (annule) return
                setTraces(reponse.data.results ?? [])
                setTotal(reponse.data.count ?? 0)
            })
            .catch((exception) => {
                if (!annule) setErreur(messageErreurApi(exception))
            })
            .finally(() => {
                if (!annule) setChargement(false)
            })

        return () => {
            annule = true
        }
    }, [filtreUtilisateur, filtreResultat, depuis, jusqua, page])

    useEffect(() => {
        utilisateursApi
            .lister()
            .then((r) => setUtilisateurs(r.data.results ?? []))
            .catch(() => undefined)
    }, [])

    const nombreDePages = Math.max(1, Math.ceil(total / TAILLE_PAGE))

    return (
        <div className="space-y-6">
            <header>
                <h1 className="text-2xl font-bold text-slate-900">Journal des connexions</h1>
                <p className="text-sm text-slate-600">
                    UC5 — RG12 : toute connexion est journalisée ({total} enregistrement
                    {total > 1 ? 's' : ''})
                </p>
            </header>

            {erreur && (
                <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
                    {erreur}
                </p>
            )}

            <section className="bg-white rounded-lg shadow p-4 grid gap-3 sm:grid-cols-4">
                <div>
                    <label htmlFor="filtreUtilisateur" className="block text-xs text-slate-600 mb-1">
                        Utilisateur
                    </label>
                    <select
                        id="filtreUtilisateur"
                        value={filtreUtilisateur}
                        onChange={(e) => {
                            setFiltreUtilisateur(e.target.value)
                            setPage(1)
                        }}
                        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                    >
                        <option value="">Tous</option>
                        {utilisateurs.map((utilisateur) => (
                            <option key={utilisateur.id} value={utilisateur.id}>
                                {utilisateur.matricule} — {utilisateur.nomComplet}
                            </option>
                        ))}
                    </select>
                </div>
                <div>
                    <label htmlFor="filtreResultat" className="block text-xs text-slate-600 mb-1">
                        Résultat
                    </label>
                    <select
                        id="filtreResultat"
                        value={filtreResultat}
                        onChange={(e) => {
                            setFiltreResultat(e.target.value)
                            setPage(1)
                        }}
                        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                    >
                        <option value="">Tous</option>
                        <option value="succes">Succès</option>
                        <option value="echec">Échec</option>
                    </select>
                </div>
                <div>
                    <label htmlFor="depuis" className="block text-xs text-slate-600 mb-1">
                        Du
                    </label>
                    <input
                        id="depuis"
                        type="date"
                        value={depuis}
                        onChange={(e) => {
                            setDepuis(e.target.value)
                            setPage(1)
                        }}
                        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                    />
                </div>
                <div>
                    <label htmlFor="jusqua" className="block text-xs text-slate-600 mb-1">
                        Au
                    </label>
                    <input
                        id="jusqua"
                        type="date"
                        value={jusqua}
                        onChange={(e) => {
                            setJusqua(e.target.value)
                            setPage(1)
                        }}
                        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                    />
                </div>
            </section>

            <section className="bg-white rounded-lg shadow overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-slate-600">Chargement…</p>
                ) : traces.length === 0 ? (
                    <p className="p-4 text-slate-600">Aucune connexion pour ces critères.</p>
                ) : (
                    <table className="w-full text-sm">
                        <caption className="sr-only">Journal des connexions</caption>
                        <thead className="bg-slate-50 text-left text-slate-700">
                            <tr>
                                <th scope="col" className="px-4 py-2 font-medium">Date et heure</th>
                                <th scope="col" className="px-4 py-2 font-medium">Identifiant saisi</th>
                                <th scope="col" className="px-4 py-2 font-medium">Utilisateur</th>
                                <th scope="col" className="px-4 py-2 font-medium">Résultat</th>
                                <th scope="col" className="px-4 py-2 font-medium">Adresse IP</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {traces.map((trace) => (
                                <tr key={trace.id} className="hover:bg-slate-50">
                                    <td className="px-4 py-2 whitespace-nowrap">
                                        {new Date(trace.dateHeure).toLocaleString('fr-FR')}
                                    </td>
                                    <td className="px-4 py-2 font-mono text-xs">
                                        {trace.identifiantSaisi || '—'}
                                    </td>
                                    <td className="px-4 py-2">
                                        {trace.utilisateurNom ?? '—'}
                                    </td>
                                    <td className="px-4 py-2">
                                        {trace.resultat === 'succes' ? (
                                            <span className="text-green-700">Succès</span>
                                        ) : (
                                            <span className="text-red-700">Échec</span>
                                        )}
                                    </td>
                                    <td className="px-4 py-2 text-slate-600 font-mono text-xs">
                                        {trace.adresseIP ?? '—'}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </section>

            {nombreDePages > 1 && (
                <nav className="flex items-center justify-center gap-4" aria-label="Pagination">
                    <button
                        type="button"
                        onClick={() => setPage((p) => Math.max(1, p - 1))}
                        disabled={page <= 1}
                        className="rounded border border-slate-300 px-3 py-1 text-sm disabled:opacity-40"
                    >
                        Précédent
                    </button>
                    <span className="text-sm text-slate-600">
                        Page {page} sur {nombreDePages}
                    </span>
                    <button
                        type="button"
                        onClick={() => setPage((p) => Math.min(nombreDePages, p + 1))}
                        disabled={page >= nombreDePages}
                        className="rounded border border-slate-300 px-3 py-1 text-sm disabled:opacity-40"
                    >
                        Suivant
                    </button>
                </nav>
            )}
        </div>
    )
}
