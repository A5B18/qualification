import { useEffect, useState } from 'react'

import { copiesApi, messageErreurApi } from '../../api'
import type { AvisCorrection, CopieAgent } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Medal } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'

/**
 * UC18 — Consulter ses notes.
 *
 * RG16 — seules les copies **validées** portent une note communicable :
 * l'API ne renvoie que celles-là, et masque la note des autres.
 */
export default function PageMesNotes() {
    const [copies, setCopies] = useState<CopieAgent[]>([])
    const [enAttente, setEnAttente] = useState<CopieAgent[]>([])
    const [avis, setAvis] = useState<Record<number, AvisCorrection[]>>({})
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)

    useEffect(() => {
        let annule = false

        Promise.all([copiesApi.mesNotes(), copiesApi.lister()])
            .then(([notes, toutes]) => {
                if (annule) return
                setCopies(notes.data.results ?? [])
                const validees = new Set((notes.data.results ?? []).map((c) => c.id))
                setEnAttente(
                    ((toutes.data.results ?? []) as CopieAgent[]).filter(
                        (c) => !validees.has(c.id),
                    ),
                )
                // Les avis portés sur chaque copie validée.
                return Promise.all(
                    (notes.data.results ?? []).map((copie) =>
                        copiesApi
                            .lireAvis(copie.id)
                            .then((r) => [copie.id, r.data] as const)
                            .catch(() => [copie.id, []] as const),
                    ),
                )
            })
            .then((paires) => {
                if (annule || !paires) return
                setAvis(Object.fromEntries(paires))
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

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Mes notes"
                icone={Medal}
                sousTitre="UC18 — une note n'est communiquée qu'après validation de la correction (RG16)"
                fil={[{ label: 'Évaluations' }, { label: "Mes notes" }]}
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
                        {copies.length === 0 ? (
                            <EtatVide
                                titre="Aucune note"
                                message="Une note n'apparaît qu'une fois la correction validée par l'évaluateur (RG16)."
                                icone={Medal}
                            />
                        ) : (
                            copies.map((copie) => (
                                <article key={copie.id} className="card">
                                    <header className="flex flex-wrap items-start justify-between gap-3">
                                        <div>
                                            <h2 className="font-medium text-[var(--text-strong)]">
                                                {copie.evaluationDetail.intitule
                                                    || copie.evaluationDetail.libelleType}
                                            </h2>
                                            <p className="text-sm text-[var(--text-muted)]">
                                                {copie.evaluationDetail.libelleType}
                                                {copie.dateSoumission && (
                                                    <> · soumise le{' '}
                                                    {new Date(copie.dateSoumission).toLocaleDateString('fr-FR')}</>
                                                )}
                                            </p>
                                        </div>
                                        <div className="text-right">
                                            <div className="content-title">
                                                {copie.note} / 100
                                            </div>
                                            <div
                                                className={
                                                    copie.reussi ? 'text-green-700 text-sm font-medium'
                                                                 : 'text-orange-700 text-sm font-medium'
                                                }
                                            >
                                                {copie.reussi ? 'Réussi' : 'Non réussi'}
                                            </div>
                                        </div>
                                    </header>

                                    {(avis[copie.id] ?? []).length > 0 && (
                                        <div className="mt-4 border-t border-[var(--border)] pt-3 space-y-2">
                                            <h3 className="text-sm font-medium text-[var(--text)]">
                                                Avis sur la correction
                                            </h3>
                                            {avis[copie.id].map((unAvis) => (
                                                <p key={unAvis.id} className="text-sm text-[var(--text-muted)]">
                                                    « {unAvis.commentaire} » —{' '}
                                                    {unAvis.approbateurDetail?.nomComplet}
                                                </p>
                                            ))}
                                        </div>
                                    )}
                                </article>
                            ))
                        )}
                    </section>

                    {enAttente.length > 0 && (
                        <section>
                            <h2 className="text-lg font-semibold text-[var(--text-strong)] mb-3">
                                En attente de validation
                            </h2>
                            <div className="card card-flush overflow-x-auto">
                                <table className="table-admin">
                                    <caption className="sr-only">Copies en attente</caption>
                                    <thead>
                                        <tr>
                                            <th scope="col" className="font-medium">Évaluation</th>
                                            <th scope="col" className="font-medium">Soumise le</th>
                                            <th scope="col" className="font-medium">État</th>
                                            <th scope="col" className="font-medium">Note</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-[var(--border)]">
                                        {enAttente.map((copie) => (
                                            <tr key={copie.id}>
                                                <td>
                                                    {copie.evaluationDetail.intitule
                                                        || copie.evaluationDetail.libelleType}
                                                </td>
                                                <td className="text-[var(--text-muted)]">
                                                    {copie.dateSoumission
                                                        ? formaterDateHeure(copie.dateSoumission)
                                                        : '—'}
                                                </td>
                                                <td>{copie.libelleStatut}</td>
                                                <td className="text-[var(--text-muted)]">
                                                    non communiquée (RG16)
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
