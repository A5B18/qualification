import { useEffect, useState } from 'react'

import { copiesApi, messageErreurApi } from '../../api'
import type { AvisCorrection, CopieAgent } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { formaterNote } from '../../utils/nombres'
import { Download, Medal } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDate, formaterDateHeure } from '../../utils/dates'

/**
 * UC18 — Consulter ses notes.
 *
 * RG16 — seules les copies **validées** portent une note communicable :
 * l'API ne renvoie que celles-là, et masque la note des autres.
 *
 * La copie corrigée est éditée en PDF à la demande, pour impression et
 * signature (EF27). Le serveur applique la même règle : une copie dont la
 * correction n'est pas validée n'est pas téléchargeable.
 */
export default function PageMesNotes() {
    const [copies, setCopies] = useState<CopieAgent[]>([])
    const [enAttente, setEnAttente] = useState<CopieAgent[]>([])
    const [avis, setAvis] = useState<Record<number, AvisCorrection[]>>({})
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enCours, setEnCours] = useState<number | null>(null)

    async function telecharger(copie: CopieAgent) {
        setEnCours(copie.id)
        setErreur(null)
        setMessage(null)
        try {
            const nom = await copiesApi.telecharger(copie.id)
            setMessage(`« ${nom} » téléchargé : il reste à l'imprimer et à le signer.`)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnCours(null)
        }
    }

    useEffect(() => {
        let annule = false

        // Les deux listes se recoupent pour déduire les copies en attente :
        // une pagination les décalerait l'une par rapport à l'autre.
        Promise.all([copiesApi.mesNotes(), copiesApi.lister({ page_size: 200 })])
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
                sousTitre="Une note n'est communiquée qu'après validation de la correction"
                fil={[{ label: 'Évaluations' }, { label: "Mes notes" }]}
            />

            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            {message && (
                <p role="status" className="alerte alerte-succes">
                    {message}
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
                                message="Une note n'apparaît qu'une fois la correction validée par l'évaluateur."
                                icone={Medal}
                            encadre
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
                                                    {formaterDate(copie.dateSoumission)}</>
                                                )}
                                            </p>
                                        </div>
                                        <div className="flex items-start gap-4">
                                            <div className="text-right">
                                                <div className="content-title">
                                                    {formaterNote(copie.note)} / 100
                                                </div>
                                                <span
                                                    className={`badge ${
                                                        copie.reussi ? 'badge-success' : 'badge-warning'
                                                    }`}
                                                >
                                                    {copie.reussi ? 'Réussi' : 'Non réussi'}
                                                </span>
                                            </div>
                                            {/* UC18 — la copie corrigée, éditée en PDF (EF27). */}
                                            <button
                                                type="button"
                                                onClick={() => telecharger(copie)}
                                                disabled={enCours === copie.id || !copie.telechargeable}
                                                className="btn btn-accent btn-sm shrink-0"
                                            >
                                                <Download size={16} aria-hidden="true" />
                                                {enCours === copie.id
                                                    ? 'Édition…'
                                                    : 'Télécharger la copie'}
                                            </button>
                                        </div>
                                    </header>

                                    {(avis[copie.id] ?? []).length > 0 && (
                                        <div className="mt-4 border-t border-[var(--border)] pt-3 space-y-2">
                                            <h3 className="text-sm font-medium text-[var(--text)]">
                                                Avis sur la correction
                                            </h3>
                                            {/* L'avis éclaire la note ; il ne désigne pas
                                                qui l'a portée. Le serveur ne renvoie
                                                d'ailleurs plus l'approbateur à l'agent. */}
                                            {avis[copie.id].map((unAvis) => (
                                                <p key={unAvis.id} className="text-sm text-[var(--text-muted)]">
                                                    « {unAvis.commentaire} »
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
                                                    non communiquée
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
