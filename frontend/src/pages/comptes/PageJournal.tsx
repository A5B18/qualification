import { useEffect, useState } from 'react'

import { journalApi, messageErreurApi, utilisateursApi } from '../../api'
import type { TraceConnexion, Utilisateur } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { FileClock } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'

// La taille de page est celle de tous les tableaux de l’application :
// vingt enregistrements donnaient deux écrans de défilement.
const TAILLE_PAGE = LIGNES_PAR_PAGE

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
                page_size: TAILLE_PAGE,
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
            // Menu déroulant de filtre : il doit porter tous les comptes.
            // Paginé par vingt, il en cachait sans rien signaler.
            .lister({ page_size: 200 })
            .then((r) => setUtilisateurs(r.data.results ?? []))
            .catch(() => undefined)
    }, [])


    return (
        <div className="space-y-6">
            <PageHeader
                titre="Journal des connexions"
                icone={FileClock}
                sousTitre={<>Toute connexion est journalisée ({total} enregistrement{total > 1 ? 's' : ''})</>}
                fil={[{ label: 'Administration' }, { label: "Journal des connexions" }]}
            />

            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            <section className="card grid gap-3 sm:grid-cols-4">
                <div>
                    <label htmlFor="filtreUtilisateur" className="block text-xs text-[var(--text-muted)] mb-1">
                        Utilisateur
                    </label>
                    <select
                        id="filtreUtilisateur"
                        value={filtreUtilisateur}
                        onChange={(e) => {
                            setFiltreUtilisateur(e.target.value)
                            setPage(1)
                        }}
                        className="w-full form-control"
                    >
                        <option value="">Tous</option>
                        {utilisateurs.map((utilisateur) => (
                            <option key={utilisateur.id} value={utilisateur.id}>
                                {utilisateur.nomComplet}
                            </option>
                        ))}
                    </select>
                </div>
                <div>
                    <label htmlFor="filtreResultat" className="block text-xs text-[var(--text-muted)] mb-1">
                        Résultat
                    </label>
                    <select
                        id="filtreResultat"
                        value={filtreResultat}
                        onChange={(e) => {
                            setFiltreResultat(e.target.value)
                            setPage(1)
                        }}
                        className="w-full form-control"
                    >
                        <option value="">Tous</option>
                        <option value="succes">Succès</option>
                        <option value="echec">Échec</option>
                    </select>
                </div>
                <div>
                    <label htmlFor="depuis" className="block text-xs text-[var(--text-muted)] mb-1">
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
                        className="w-full form-control"
                    />
                </div>
                <div>
                    <label htmlFor="jusqua" className="block text-xs text-[var(--text-muted)] mb-1">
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
                        className="w-full form-control"
                    />
                </div>
            </section>

            <section className="card card-flush overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : traces.length === 0 ? (
                    <EtatVide
                        titre="Aucune connexion trouvée"
                        message="Élargissez la période ou retirez un filtre : toute tentative, réussie ou non, est pourtant journalisée."
                        icone={FileClock}
                    />
                ) : (
                    <table className="table-admin">
                        <caption className="sr-only">Journal des connexions</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Date et heure</th>
                                <th scope="col" className="font-medium">Identifiant saisi</th>
                                <th scope="col" className="font-medium">Utilisateur</th>
                                <th scope="col" className="font-medium">Résultat</th>
                                <th scope="col" className="font-medium">Adresse IP</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {traces.map((trace) => (
                                <tr key={trace.id} className="hover:bg-[var(--surface-muted)]">
                                    <td className="whitespace-nowrap">
                                        {new Date(trace.dateHeure).toLocaleString('fr-FR')}
                                    </td>
                                    <td className="font-mono text-xs">
                                        {trace.identifiantSaisi || '—'}
                                    </td>
                                    <td>
                                        {trace.utilisateurNom ?? '—'}
                                    </td>
                                    <td>
                                        {trace.resultat === 'succes' ? (
                                            <span className="badge badge-success">Succès</span>
                                        ) : (
                                            <span className="badge badge-danger">Échec</span>
                                        )}
                                    </td>
                                    <td className="text-[var(--text-muted)] font-mono text-xs">
                                        {trace.adresseIP ?? '—'}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </section>

            {/* La pagination maison de cet écran a été remplacée par le
                composant partagé : les autres listes longues (banque de
                questions, comptes, formations) montrent désormais la même
                barre, et le décompte y est explicite. */}
            <Pagination
                total={total} page={page} parPage={TAILLE_PAGE}
                onChange={setPage} libelle="enregistrement"
            />
        </div>
    )
}
