import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { formationsApi, messageErreurApi, parcoursApi, utilisateursApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import type { Formation, Utilisateur, ValeurEnumeration } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { GraduationCap } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterPeriode } from '../../utils/dates'

/**
 * UC10 — Enregistrer les formations et les stages (DS05).
 *
 * Liste et formulaire des formations d'un agent. Les quatre types sont ceux
 * du diagramme de classes : pré-qualification, stage qualifiant, stage non
 * qualifiant et maintien (RG9).
 */
export default function PageFormations() {
    const { aUnDesRoles, estAdministrateur } = useAuth()
    const peutSaisir = estAdministrateur || aUnDesRoles('instructeur')

    const [formations, setFormations] = useState<Formation[]>([])
    const [agents, setAgents] = useState<Utilisateur[]>([])
    const [types, setTypes] = useState<ValeurEnumeration[]>([])
    const [filtreType, setFiltreType] = useState('')
    // Vingt-cinq formations dépassent déjà la page servie par l'API.
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await formationsApi.lister({
                ...(filtreType ? { type: filtreType } : {}),
                page,
                page_size: LIGNES_PAR_PAGE,
            })
            setFormations(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [filtreType, page])

    useEffect(() => {
        void charger()
    }, [charger])

    useEffect(() => {
        parcoursApi
            .enumerations()
            .then((r) => setTypes(r.data.typesFormation))
            .catch(() => undefined)
        if (peutSaisir) {
            utilisateursApi
                // Menu déroulant : il doit porter **tous** les agents actifs.
                // Paginé par vingt, il en cachait sans rien signaler.
                .lister({ actif: 'true', page_size: 200 })
                .then((r) => setAgents(r.data.results ?? []))
                .catch(() => undefined)
        }
    }, [peutSaisir])

    async function enregistrer(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)

        setErreur(null)
        setMessage(null)
        try {
            await formationsApi.creer({
                agent: Number(donnees.get('agent')),
                type: donnees.get('type'),
                intitule: donnees.get('intitule'),
                dateDebut: donnees.get('dateDebut'),
                dateFin: donnees.get('dateFin') || null,
                lieu: donnees.get('lieu') || '',
            })
            setMessage('Formation enregistrée.')
            formulaire.reset()
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Formations et stages"
                icone={GraduationCap}
                sousTitre="Pré-qualification, stages qualifiants ou non, et maintien"
                fil={[{ label: 'Parcours' }, { label: "Formations et stages" }]}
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

            {peutSaisir && (
                <form onSubmit={enregistrer} className="card space-y-4">
                    <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                        Enregistrer une formation ou un stage
                    </h2>
                    <div className="grid gap-4 sm:grid-cols-3">
                        <div>
                            <label htmlFor="agent" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Agent <span className="text-refus-600">*</span>
                            </label>
                            <select
                                id="agent" name="agent" required
                                className="w-full form-control"
                            >
                                <option value="">Choisir…</option>
                                {agents.map((agent) => (
                                    <option key={agent.id} value={agent.id}>
                                        {agent.nomComplet}
                                    </option>
                                ))}
                            </select>
                        </div>
                        <div>
                            <label htmlFor="type" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Type <span className="text-refus-600">*</span>
                            </label>
                            <select
                                id="type" name="type" required
                                className="w-full form-control"
                            >
                                <option value="">Choisir…</option>
                                {types.map((type) => (
                                    <option key={type.valeur} value={type.valeur}>{type.libelle}</option>
                                ))}
                            </select>
                        </div>
                        <div>
                            <label htmlFor="intitule" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Intitulé <span className="text-refus-600">*</span>
                            </label>
                            <input
                                id="intitule" name="intitule" type="text" required
                                className="w-full form-control"
                            />
                        </div>
                        <div>
                            <label htmlFor="dateDebut" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Date de début <span className="text-refus-600">*</span>
                            </label>
                            <input
                                id="dateDebut" name="dateDebut" type="date" required
                                className="w-full form-control"
                            />
                        </div>
                        <div>
                            <label htmlFor="dateFin" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Date de fin
                            </label>
                            <input
                                id="dateFin" name="dateFin" type="date"
                                className="w-full form-control"
                            />
                        </div>
                        <div>
                            <label htmlFor="lieu" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Lieu
                            </label>
                            <input
                                id="lieu" name="lieu" type="text"
                                className="w-full form-control"
                            />
                        </div>
                    </div>
                    <button
                        type="submit"
                        className="btn btn-primary"
                    >
                        Enregistrer
                    </button>
                </form>
            )}

            {/* ── Filtre ───────────────────────────────────────────────────
                 Même barre que les autres écrans de liste : seul dans un
                 `<div>`, le menu prenait toute la largeur (`.form-control` est
                 en `width: 100%`). */}
            <section className="card grid gap-3 sm:grid-cols-4">
                <div>
                    <label
                        htmlFor="filtreType"
                        className="block text-xs text-[var(--text-muted)] mb-1"
                    >
                        Type
                    </label>
                    <select
                        id="filtreType"
                        value={filtreType}
                        onChange={(e) => {
                            // Changer de filtre ramène à la première page.
                            setFiltreType(e.target.value)
                            setPage(1)
                        }}
                        className="form-control"
                    >
                        <option value="">Tous les types</option>
                        {types.map((type) => (
                            <option key={type.valeur} value={type.valeur}>{type.libelle}</option>
                        ))}
                    </select>
                </div>
            </section>

            <section className="card card-flush overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : formations.length === 0 ? (
                    <EtatVide
                        titre="Aucune formation"
                        message="Enregistrez une formation ou un stage : la qualification en découlera une fois le résultat saisi."
                        icone={GraduationCap}
                    />
                ) : (
                    <table className="table-admin">
                        <caption className="sr-only">Formations et stages</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Agent</th>
                                <th scope="col" className="font-medium">Type</th>
                                <th scope="col" className="font-medium">Intitulé</th>
                                <th scope="col" className="font-medium">Période</th>
                                <th scope="col" className="font-medium">Résultat</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {formations.map((formation) => (
                                <tr key={formation.id} className="hover:bg-[var(--surface-muted)]">
                                    <td>
                                        <div>{formation.agentDetail?.nomComplet}</div>
                                    </td>
                                    <td>{formation.libelleType}</td>
                                    <td>{formation.intitule}</td>
                                    <td className="text-[var(--text-muted)]">
                                        {formaterPeriode(formation.dateDebut, formation.dateFin)}
                                    </td>
                                    <td>
                                        {formation.resultat === true ? (
                                            <span className="badge badge-success">Admis</span>
                                        ) : formation.resultat === false ? (
                                            <span className="badge badge-warning">Non admis</span>
                                        ) : (
                                            <span className="badge badge-gray">En cours</span>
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
                onChange={setPage} libelle="formation"
            />
        </div>
    )
}
