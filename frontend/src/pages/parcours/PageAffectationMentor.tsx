import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { mentoratsApi, messageErreurApi, utilisateursApi } from '../../api'
import type { Mentorat, Utilisateur } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { formaterNote } from '../../utils/nombres'
import { UserRoundPlus } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterDate } from '../../utils/dates'

interface MentorDisponible {
    id: number
    matricule: string
    nomComplet: string
    unite: string | null
}

/**
 * UC8 — Affecter un mentor (DS03).
 *
 * Le mentor est choisi parmi les utilisateurs ayant ce rôle
 * (listerParRole("Mentor")).
 *
 * RG8 — l'affectation est refusée si l'agent n'a aucune période d'essai
 * concluante ; RG19 — elle est refusée s'il a déjà un mentorat en cours.
 * Les deux contrôles sont faits par le serveur, qui renvoie le motif exact.
 */
export default function PageAffectationMentor() {
    const confirmer = useConfirmation()
    const [mentorats, setMentorats] = useState<Mentorat[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [mentors, setMentors] = useState<MentorDisponible[]>([])
    const [agents, setAgents] = useState<Utilisateur[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [envoiEnCours, setEnvoiEnCours] = useState(false)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await mentoratsApi.lister({
                page, page_size: LIGNES_PAR_PAGE,
            })
            setMentorats(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [page])

    useEffect(() => {
        void charger()
        mentoratsApi
            .mentorsDisponibles()
            .then((r) => setMentors(r.data))
            .catch(() => undefined)
        utilisateursApi
            // Menu déroulant : il doit porter **tous** les agents actifs.
            // Paginé par vingt, il en cachait sans rien signaler.
            .lister({ actif: 'true', page_size: 200 })
            .then((r) => setAgents(r.data.results ?? []))
            .catch(() => undefined)
    }, [charger])

    async function affecter(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)

        // RG19 — un mentor ne suit qu'un mentoré à la fois : l'affecter ici
        // le rend indisponible pour les autres.
        if (!(await confirmer({
            titre: 'Affecter ce mentor ?',
            consequence: "Le mentor ne pourra plus être affecté à un autre agent "
                + "tant que ce mentorat n'est pas terminé.",
            libelleAction: 'Affecter',
        }))) return

        setErreur(null)
        setMessage(null)
        setEnvoiEnCours(true)
        try {
            await mentoratsApi.affecter({
                agent: Number(donnees.get('agent')),
                mentor: Number(donnees.get('mentor')),
                dateDebut: String(donnees.get('dateDebut')),
                objectifs: String(donnees.get('objectifs')),
            })
            setMessage('Mentor affecté.')
            formulaire.reset()
            await charger()
        } catch (exception) {
            // RG8 ou RG19 : le serveur renvoie le motif précis du refus.
            setErreur(messageErreurApi(exception))
        } finally {
            setEnvoiEnCours(false)
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Affectation des mentors"
                icone={UserRoundPlus}
                sousTitre="Après une période d'essai concluante, un seul mentor à la fois"
                fil={[{ label: 'Parcours' }, { label: "Affectation des mentors" }]}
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

            <form onSubmit={affecter} className="card space-y-4">
                <h2 className="text-lg font-semibold text-[var(--text-strong)]">Affecter un mentor</h2>

                <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                        <label htmlFor="agent" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Agent mentoré <span className="text-refus-600">*</span>
                        </label>
                        <select
                            id="agent" name="agent" required
                            className="w-full form-control"
                        >
                            <option value="">Choisir un agent…</option>
                            {agents.map((agent) => (
                                <option key={agent.id} value={agent.id}>
                                    {agent.nomComplet}
                                </option>
                            ))}
                        </select>
                        <p className="text-xs text-[var(--text-muted)] mt-1">
                            Une période d'essai concluante est exigée.
                        </p>
                    </div>

                    <div>
                        <label htmlFor="mentor" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Mentor <span className="text-refus-600">*</span>
                        </label>
                        <select
                            id="mentor" name="mentor" required
                            className="w-full form-control"
                        >
                            <option value="">Choisir un mentor…</option>
                            {mentors.map((mentor) => (
                                <option key={mentor.id} value={mentor.id}>
                                    {mentor.nomComplet}
                                </option>
                            ))}
                        </select>
                        {mentors.length === 0 && (
                            <p className="text-xs text-attente-700 mt-1">
                                Aucun utilisateur ne détient le rôle Mentor dans cette unité.
                            </p>
                        )}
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
                        <label htmlFor="objectifs" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Objectifs du mentorat <span className="text-refus-600">*</span>
                        </label>
                        <textarea
                            id="objectifs" name="objectifs" rows={3} required
                            className="w-full form-control"
                        />
                    </div>
                </div>

                <button
                    type="submit"
                    disabled={envoiEnCours}
                    className="btn btn-primary"
                >
                    {envoiEnCours ? 'Affectation…' : 'Affecter le mentor'}
                </button>
            </form>

            <section className="card card-flush overflow-x-auto">
                <h2 className="text-lg font-semibold text-[var(--text-strong)] px-4 pt-4">Mentorats</h2>
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : mentorats.length === 0 ? (
                    <EtatVide
                        titre="Aucun mentorat"
                        message="Un mentor ne s'affecte qu'à un agent dont la période d'essai est concluante."
                        icone={UserRoundPlus}
                    />
                ) : (
                    <table className="table-admin mt-2">
                        <caption className="sr-only">Liste des mentorats</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Mentoré</th>
                                <th scope="col" className="font-medium">Mentor</th>
                                <th scope="col" className="font-medium">Début</th>
                                <th scope="col" className="font-medium">Fin</th>
                                <th scope="col" className="font-medium">Note</th>
                                <th scope="col" className="font-medium">État</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {mentorats.map((mentorat) => (
                                <tr key={mentorat.id} className="hover:bg-[var(--surface-muted)]">
                                    <td>{mentorat.mentoreDetail?.nomComplet}</td>
                                    <td>{mentorat.mentorDetail?.nomComplet}</td>
                                    <td className="text-[var(--text-muted)]">
                                        {formaterDate(mentorat.dateDebut)}
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {mentorat.dateFin ? formaterDate(mentorat.dateFin) : '—'}
                                    </td>
                                    <td>{formaterNote(mentorat.note)}</td>
                                    <td>
                                        {mentorat.enCours ? (
                                            <span className="badge badge-info">En cours</span>
                                        ) : mentorat.reussi === true ? (
                                            <span className="badge badge-success">Réussi</span>
                                        ) : mentorat.reussi === false ? (
                                            <span className="badge badge-warning">Non réussi</span>
                                        ) : (
                                            <span className="badge badge-gray">Terminé</span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}

                <Pagination
                    total={total} page={page} parPage={LIGNES_PAR_PAGE}
                    onChange={setPage} libelle="mentorat"
                />
            </section>
        </div>
    )
}
