import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { copiesApi, evaluationsApi, messageErreurApi } from '../../api'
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
    // RG18 — identifiants des évaluations déjà rendues par l'agent.
    const [rendues, setRendues] = useState<Set<number>>(new Set())

    useEffect(() => {
        let annule = false
        evaluationsApi
            // L'écran scinde la liste en « ouvertes » et « autres » : une
            // pagination serveur mélangerait les deux d'une page à l'autre.
            // On prend donc tout, en veillant à ne rien tronquer.
            .lister({ page_size: 200 })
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

    // RG15 — l'agent ne reçoit que ses propres copies : une copie qui n'est
    // plus « en cours » signe une évaluation déjà rendue. Sans cela, l'écran
    // proposait « Composer » sur une évaluation que le serveur refuse ensuite
    // d'ouvrir (RG18), ce qui menait l'agent sur un écran de refus.
    useEffect(() => {
        let annule = false
        copiesApi
            .lister({ page_size: 200 })
            .then((reponse) => {
                if (annule) return
                setRendues(new Set(
                    (reponse.data.results ?? [])
                        .filter((copie) => copie.statut !== 'enCours')
                        .map((copie) => copie.evaluation),
                ))
            })
            .catch(() => undefined)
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
                sousTitre="Une évaluation n'est accessible qu'entre son heure d'ouverture et son heure de fermeture"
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
                                message="Une évaluation ne se compose que pendant son créneau. Vous verrez ici celles qui vous sont ouvertes."
                                icone={PencilLine}
                            encadre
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
                                    {rendues.has(evaluation.id) ? (
                                        <span className="badge badge-success">
                                            Déjà composée
                                        </span>
                                    ) : (
                                        <Link
                                            to={`/evaluations/composer/${evaluation.id}`}
                                            className="btn btn-primary"
                                        >
                                            Composer
                                        </Link>
                                    )}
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
