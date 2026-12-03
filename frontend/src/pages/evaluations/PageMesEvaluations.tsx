import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { evaluationsApi, messageErreurApi } from '../../api'
import type { Evaluation } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { PencilLine } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDateHeure } from '../../utils/dates'

/**
 * Point d'entrée de l'agent vers la composition (UC15).
 *
 * RG23 — seules les évaluations ouvertes sont composables ; les autres sont
 * affichées avec leur état. RG18 — une évaluation déjà composée n'est plus
 * accessible, le serveur le dit à l'ouverture.
 */
export default function PageMesEvaluations() {
    const [evaluations, setEvaluations] = useState<Evaluation[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)

    useEffect(() => {
        let annule = false
        evaluationsApi
            .lister()
            .then((reponse) => {
                if (!annule) setEvaluations(reponse.data.results ?? [])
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
    }, [])

    const ouvertes = evaluations.filter((e) => e.ouverte)
    const autres = evaluations.filter((e) => !e.ouverte)

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Mes évaluations"
                icone={PencilLine}
                sousTitre="UC15 — une évaluation n'est accessible qu'entre son heure d'ouverture et son heure de fermeture (RG23)"
                fil={[{ label: 'Évaluations' }, { label: "Mes évaluations" }]}
            />

            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : (
                <>
                    <section className="space-y-3">
                        <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                            Ouvertes maintenant
                        </h2>
                        {ouvertes.length === 0 ? (
                            <EtatVide
                                titre="Aucune évaluation ouverte"
                                message="Une évaluation ne se compose que pendant son créneau (RG23). Vous verrez ici celles qui vous sont ouvertes."
                                icone={PencilLine}
                            />
                        ) : (
                            ouvertes.map((evaluation) => (
                                <article
                                    key={evaluation.id}
                                    className="card flex flex-wrap
 items-center justify-between gap-4"
                                >
                                    <div>
                                        <h3 className="font-medium text-[var(--text-strong)]">
                                            {evaluation.intitule || evaluation.libelleType}
                                        </h3>
                                        <p className="text-sm text-[var(--text-muted)]">
                                            {evaluation.libelleType} ·{' '}
                                            {evaluation.nombreQuestions} questions · ferme le{' '}
                                            {formaterDateHeure(evaluation.dateHeureFin)}
                                        </p>
                                    </div>
                                    <Link
                                        to={`/evaluations/composer/${evaluation.id}`}
                                        className="btn btn-primary text-white px-4 py-2 text-sm
 font-medium"
                                    >
                                        Composer
                                    </Link>
                                </article>
                            ))
                        )}
                    </section>

                    {autres.length > 0 && (
                        <section>
                            <h2 className="text-lg font-semibold text-[var(--text-strong)] mb-3">
                                Autres évaluations
                            </h2>
                            <div className="card card-flush overflow-x-auto">
                                <table className="table-admin">
                                    <caption className="sr-only">Évaluations non ouvertes</caption>
                                    <thead>
                                        <tr>
                                            <th scope="col" className="font-medium">Type</th>
                                            <th scope="col" className="font-medium">Créneau</th>
                                            <th scope="col" className="font-medium">État</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-[var(--border)]">
                                        {autres.map((evaluation) => (
                                            <tr key={evaluation.id}>
                                                <td>
                                                    {evaluation.intitule || evaluation.libelleType}
                                                </td>
                                                <td className="text-[var(--text-muted)]">
                                                    {formaterDateHeure(evaluation.dateHeureDebut)}
                                                    {' → '}
                                                    {formaterDateHeure(evaluation.dateHeureFin)}
                                                </td>
                                                <td>
                                                    <span className="badge badge-gray">
                                                        {evaluation.libelleEtat}
                                                    </span>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </section>
                    )}
                </>
            )}
        </div>
    )
}
