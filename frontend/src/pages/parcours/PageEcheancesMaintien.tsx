import { useEffect, useState } from 'react'

import { messageErreurApi, qualificationsApi } from '../../api'
import type { Qualification } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import Jauge from '../../components/ui/Jauge'
import { CalendarClock } from 'lucide-react'
import CelluleAgent from '../../components/ui/CelluleAgent'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterDate } from '../../utils/dates'

/**
 * UC12 — Suivre les échéances de maintien (DS17).
 *
 * RG20 — le maintien est dû 2 ans après la qualification ou le dernier
 * maintien réussi ; une alerte s'affiche à partir de 3 mois avant l'échéance.
 * La liste est triée par échéance la plus proche (trierParEcheance).
 */
/** RG20 — le maintien de qualification est dû tous les deux ans. */
const CYCLE_MAINTIEN_JOURS = 730

export default function PageEcheancesMaintien() {
    const [qualifications, setQualifications] = useState<Qualification[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [alertesSeulement, setAlertesSeulement] = useState(false)

    useEffect(() => {
        let annule = false
        setChargement(true)

        // L'action « échéances » sert la liste entière des alertes, courte par
        // nature (moins de trois mois) et non paginée côté serveur. Seule la
        // liste complète des qualifications se pagine.
        const requete = alertesSeulement
            ? qualificationsApi.echeances()
            : qualificationsApi.lister({ page, page_size: LIGNES_PAR_PAGE })

        requete
            .then((reponse) => {
                if (annule) return
                setQualifications(reponse.data.results ?? [])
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
    }, [alertesSeulement, page])

    const enAlerte = qualifications.filter((q) => q.enAlerte).length
    const echues = qualifications.filter((q) => q.echue).length

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Échéances de maintien de qualification"
                icone={CalendarClock}
                sousTitre="Maintien tous les 2 ans, alerte 3 mois avant"
                fil={[{ label: 'Parcours' }, { label: "Échéances de maintien de qualification" }]}
            />

            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            <section className="grid gap-4 sm:grid-cols-3">
                <Indicateur libelle="Qualifications suivies" valeur={qualifications.length} />
                <Indicateur libelle="En alerte (moins de 3 mois)" valeur={enAlerte} ton="orange" />
                <Indicateur libelle="Échéances dépassées" valeur={echues} ton="rouge" />
            </section>

            <label className="flex items-center gap-2 text-sm text-[var(--text)]">
                <input
                    type="checkbox"
                    checked={alertesSeulement}
                    onChange={(e) => setAlertesSeulement(e.target.checked)}
                />
                N'afficher que les échéances à moins de 3 mois
            </label>

            <section className="card card-flush overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : qualifications.length === 0 ? (
                    <p className="p-4 text-[var(--text-muted)]">
                        {alertesSeulement
                            ?"Aucune échéance dans les trois prochains mois."
                            : 'Aucune qualification enregistrée.'}
                    </p>
                ) : (
                    <table className="table-admin">
                        <caption className="sr-only">Échéances de maintien</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Agent</th>
                                <th scope="col" className="font-medium">Unité</th>
                                <th scope="col" className="font-medium">Qualification</th>
                                <th scope="col" className="font-medium">Obtenue le</th>
                                <th scope="col" className="font-medium">Échéance</th>
                                <th scope="col" className="font-medium">État</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {qualifications.map((qualification) => (
                                <tr
                                    key={qualification.id}
                                    className={
                                        qualification.echue
                                            ? 'bg-refus-50'
                                            : qualification.enAlerte
                                                ? 'bg-attente-50'
                                                : 'hover:bg-[var(--surface-muted)]'
                                    }
                                >
                                    <td>
                                        <CelluleAgent agent={qualification.agentDetail} />
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {qualification.agentDetail?.unite ?? '—'}
                                    </td>
                                    <td>{qualification.intituleFormation}</td>
                                    <td className="text-[var(--text-muted)]">
                                        {formaterDate(qualification.dateObtention)}
                                    </td>
                                    <td className="font-medium">
                                        {formaterDate(qualification.dateEcheanceMaintien)}
                                        {/* RG20 — le cycle court sur deux ans : la
                                            jauge montre la part déjà écoulée. */}
                                        <div className="mt-1.5 w-40">
                                            <Jauge
                                                libelle=""
                                                valeur={Math.max(
                                                    0,
                                                    CYCLE_MAINTIEN_JOURS
                                                    - qualification.joursAvantEcheance,
                                                )}
                                                total={CYCLE_MAINTIEN_JOURS}
                                                ton={
                                                    qualification.echue ? 'refus'
                                                    : qualification.enAlerte ? 'attente'
                                                    : 'succes'
                                                }
                                                annotation={
                                                    qualification.echue
                                                        ? `Dépassée de ${-qualification.joursAvantEcheance} j`
                                                        : `${qualification.joursAvantEcheance} j restants`
                                                }
                                            />
                                        </div>
                                    </td>
                                    <td>
                                        <EtatEcheance qualification={qualification} />
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}

                {/* Les alertes arrivent d'un bloc : rien à paginer. */}
                {!alertesSeulement && (
                    <Pagination
                        total={total} page={page} parPage={LIGNES_PAR_PAGE}
                        onChange={setPage} libelle="qualification"
                    />
                )}
            </section>
        </div>
    )
}

function EtatEcheance({ qualification }: { qualification: Qualification }) {
    if (qualification.echue) {
        return (
            <span className="badge badge-danger">
                Dépassée de {-qualification.joursAvantEcheance} j
            </span>
        )
    }
    if (qualification.enAlerte) {
        return (
            <span className="badge badge-warning">
                Dans {qualification.joursAvantEcheance} j
            </span>
        )
    }
    return (
        <span className="badge badge-gray">
            Dans {qualification.joursAvantEcheance} j
        </span>
    )
}

function Indicateur({
    libelle,
    valeur,
    ton = 'neutre',
}: {
    libelle: string
    valeur: number
    ton?: 'neutre' | 'orange' | 'rouge'
}) {
    const couleurs = {
        neutre: 'text-[var(--text-strong)]',
        orange: 'text-attente-700',
        rouge: 'text-refus-700',
    }[ton]
    return (
        <div className="card">
            <div className={`text-2xl font-bold ${couleurs}`}>{valeur}</div>
            <div className="text-sm text-[var(--text-muted)] mt-1">{libelle}</div>
        </div>
    )
}
