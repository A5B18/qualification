import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { mentoratsApi, messageErreurApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import type { Mentorat } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { HeartHandshake } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDate } from '../../utils/dates'

/**
 * UC9 — Évaluer le mentorat (DS04).
 *
 * Le mentor saisit une note et une appréciation ; le résultat est **calculé**
 * par le serveur (RG5 : réussi à partir de 70/100) et renvoyé immédiatement.
 */
export default function PageEvaluationMentorat() {
    const { utilisateur } = useAuth()
    const [mentorats, setMentorats] = useState<Mentorat[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await mentoratsApi.lister()
            // Le mentor n'évalue que les mentorats dont il est le mentor.
            setMentorats(
                (reponse.data.results ?? []).filter((m) => m.mentor === utilisateur?.id),
            )
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [utilisateur?.id])

    useEffect(() => {
        void charger()
    }, [charger])

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Mes mentorés"
                icone={HeartHandshake}
                sousTitre="UC9 — note et appréciation ; le résultat est calculé (RG5 : 70/100)"
                fil={[{ label: 'Parcours' }, { label: "Mes mentorés" }]}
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

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : mentorats.length === 0 ? (
                <EtatVide
                    titre="Aucun mentoré"
                    message="C'est le chef d'unité qui affecte les mentors. Vous ne suivez qu'un mentoré à la fois (RG19)."
                    icone={HeartHandshake}
                />
            ) : (
                <section className="space-y-4">
                    {mentorats.map((mentorat) => (
                        <FicheMentorat
                            key={mentorat.id}
                            mentorat={mentorat}
                            surSucces={(texte) => {
                                setMessage(texte)
                                setErreur(null)
                                void charger()
                            }}
                            surErreur={(texte) => {
                                setErreur(texte)
                                setMessage(null)
                            }}
                        />
                    ))}
                </section>
            )}
        </div>
    )
}

function FicheMentorat({
    mentorat,
    surSucces,
    surErreur,
}: {
    mentorat: Mentorat
    surSucces: (message: string) => void
    surErreur: (message: string) => void
}) {
    const confirmer = useConfirmation()
    const [enCours, setEnCours] = useState(false)
    const dejaEvalue = mentorat.note !== null

    async function evaluer(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const donnees = new FormData(evenement.currentTarget)
        const note = String(donnees.get('note'))

        // RG5 — le seuil est à 70/100, ici comme ailleurs.
        if (!(await confirmer({
            titre: 'Enregistrer votre évaluation du mentorat ?',
            message: `Note retenue : ${note}/100 — le mentorat sera `
                + `${Number(note) >= 70 ? 'réussi' : 'non réussi'} (RG5).`,
            consequence: "Votre appréciation sera jointe au dossier de l'agent, "
                + 'avec votre nom et la date.',
            libelleAction: "Enregistrer l'évaluation",
            gravite: Number(note) >= 70 ? 'normal' : 'avertissement',
        }))) return

        setEnCours(true)
        try {
            const reponse = await mentoratsApi.evaluer(mentorat.id, {
                note: String(donnees.get('note')),
                appreciation: String(donnees.get('appreciation') ?? ''),
            })
            surSucces(
                reponse.data.reussi
                    ? `Évaluation enregistrée : mentorat réussi (${reponse.data.note}/100).`
                    : `Évaluation enregistrée : mentorat non réussi (${reponse.data.note}/100, seuil 70).`,
            )
        } catch (exception) {
            surErreur(messageErreurApi(exception))
        } finally {
            setEnCours(false)
        }
    }

    return (
        <article className="card">
            <header className="flex flex-wrap items-start justify-between gap-3">
                <div>
                    <h2 className="font-semibold text-[var(--text-strong)]">
                        {mentorat.mentoreDetail?.nomComplet}
                    </h2>
                    <p className="text-xs font-mono text-[var(--text-muted)]">
                        {mentorat.mentoreDetail?.matricule}
                    </p>
                </div>
                {dejaEvalue && (
                    <span
                        className={`rounded px-2 py-1 text-xs font-medium ${
                            mentorat.reussi
                                ? 'bg-green-50 text-green-800'
                                : 'bg-orange-50 text-orange-800'
                        }`}
                    >
                        {mentorat.reussi ? 'Réussi' : 'Non réussi'} — {mentorat.note}/100
                    </span>
                )}
            </header>

            <dl className="mt-4 grid gap-x-6 gap-y-2 sm:grid-cols-3 text-sm">
                <div>
                    <dt className="text-[var(--text-muted)] text-xs">Début</dt>
                    <dd className="font-medium">{formaterDate(mentorat.dateDebut)}</dd>
                </div>
                <div>
                    <dt className="text-[var(--text-muted)] text-xs">Fin</dt>
                    <dd className="font-medium">
                        {mentorat.dateFin ? formaterDate(mentorat.dateFin) : 'en cours'}
                    </dd>
                </div>
                <div>
                    <dt className="text-[var(--text-muted)] text-xs">Objectifs</dt>
                    <dd>{mentorat.objectifs}</dd>
                </div>
            </dl>

            {mentorat.appreciation && (
                <p className="mt-3 text-sm">
                    <span className="text-[var(--text-muted)]">Appréciation :</span> {mentorat.appreciation}
                </p>
            )}

            {!dejaEvalue && (
                <form onSubmit={evaluer} className="mt-5 border-t border-[var(--border)] pt-4 space-y-3">
                    <div className="grid gap-3 sm:grid-cols-3">
                        <div>
                            <label
                                htmlFor={`note-${mentorat.id}`}
                                className="block text-sm font-medium text-[var(--text)] mb-1"
                            >
                                Note /100 <span className="text-red-600">*</span>
                            </label>
                            <input
                                id={`note-${mentorat.id}`} name="note" type="number"
                                min="0" max="100" step="0.01" required
                                className="w-full form-control"
                            />
                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                RG5 — réussi à partir de 70/100.
                            </p>
                        </div>
                        <div className="sm:col-span-2">
                            <label
                                htmlFor={`appreciation-${mentorat.id}`}
                                className="block text-sm font-medium text-[var(--text)] mb-1"
                            >
                                Appréciation
                            </label>
                            <textarea
                                id={`appreciation-${mentorat.id}`} name="appreciation" rows={3}
                                className="w-full form-control"
                            />
                        </div>
                    </div>
                    <button
                        type="submit"
                        disabled={enCours}
                        className="btn btn-primary text-white px-4 py-2 text-sm font-medium
 disabled:bg-slate-300"
                    >
                        {enCours ? 'Enregistrement…' :"Enregistrer l'évaluation"}
                    </button>
                </form>
            )}
        </article>
    )
}
