import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { compositionApi, messageErreurApi, type ReponsesSaisies } from '../../api'
import type { SujetComposition } from '../../types'
import { useConfirmation } from '../../components/ui/confirmationContext'
import { FileX2 } from 'lucide-react'
import EcranErreur from '../../components/ui/EcranErreur'

/** RG23 — intervalle de la sauvegarde périodique, en millisecondes. */
const PERIODE_SAUVEGARDE = 20_000

/**
 * UC15 — Composer une évaluation (DS09).
 *
 * RG23 — trois exigences, toutes tenues ici :
 *   1. l'accès n'est possible qu'entre l'heure d'ouverture et celle de
 *      fermeture — le serveur refuse, l'écran affiche le motif ;
 *   2. les réponses sont **sauvegardées périodiquement**, pour qu'une
 *      déconnexion ne fasse rien perdre ;
 *   3. à l'heure de fin, la copie est **soumise automatiquement**.
 *
 * RG16 — après la soumission, aucune note n'est affichée : l'agent attend la
 * validation de l'évaluateur.
 */
export default function PageComposition() {
    const { id } = useParams<{ id: string }>()
    const evaluationId = Number(id)
    const naviguer = useNavigate()
    const confirmer = useConfirmation()

    const [sujet, setSujet] = useState<SujetComposition | null>(null)
    const [reponses, setReponses] = useState<ReponsesSaisies>({})
    const [secondesRestantes, setSecondesRestantes] = useState(0)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [derniereSauvegarde, setDerniereSauvegarde] = useState<Date | null>(null)
    const [soumise, setSoumise] = useState(false)
    const [enCoursDEnvoi, setEnCoursDEnvoi] = useState(false)

    // Référence toujours à jour, pour les minuteries qui ne doivent pas
    // capturer un état périmé.
    const reponsesRef = useRef<ReponsesSaisies>({})
    reponsesRef.current = reponses

    // ── Ouverture du sujet ──────────────────────────────────────────────────
    useEffect(() => {
        let annule = false
        compositionApi
            .ouvrir(evaluationId)
            .then((reponse) => {
                if (annule) return
                setSujet(reponse.data)
                setSecondesRestantes(reponse.data.secondesRestantes)
                const dejaRepondu: ReponsesSaisies = {}
                for (const ligne of reponse.data.reponses) {
                    dejaRepondu[String(ligne.question)] = ligne.propositionsChoisies
                }
                setReponses(dejaRepondu)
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
    }, [evaluationId])

    const sauvegarder = useCallback(async () => {
        if (soumise || Object.keys(reponsesRef.current).length === 0) return
        try {
            await compositionApi.enregistrer(evaluationId, reponsesRef.current)
            setDerniereSauvegarde(new Date())
        } catch {
            // Une sauvegarde ratée ne doit pas interrompre la composition :
            // la suivante réessaiera, et la soumission renvoie tout.
        }
    }, [evaluationId, soumise])

    const soumettre = useCallback(
        async (automatique = false) => {
            if (soumise) return
            setEnCoursDEnvoi(true)
            try {
                const reponse = await compositionApi.soumettre(
                    evaluationId, reponsesRef.current,
                )
                setSoumise(true)
                setMessage(
                    automatique
                        ?"Le temps est écoulé : votre copie a été soumise automatiquement (RG23)."
                          + reponse.data.message
                        : reponse.data.message,
                )
            } catch (exception) {
                setErreur(messageErreurApi(exception))
            } finally {
                setEnCoursDEnvoi(false)
            }
        },
        [evaluationId, soumise],
    )

    // ── RG23 — sauvegarde périodique ────────────────────────────────────────
    useEffect(() => {
        if (!sujet || soumise) return
        const minuterie = window.setInterval(() => void sauvegarder(), PERIODE_SAUVEGARDE)
        return () => window.clearInterval(minuterie)
    }, [sujet, soumise, sauvegarder])

    // ── RG23 — compte à rebours et soumission automatique ───────────────────
    useEffect(() => {
        if (!sujet || soumise) return
        const minuterie = window.setInterval(() => {
            setSecondesRestantes((restant) => {
                if (restant <= 1) {
                    window.clearInterval(minuterie)
                    void soumettre(true)
                    return 0
                }
                return restant - 1
            })
        }, 1000)
        return () => window.clearInterval(minuterie)
    }, [sujet, soumise, soumettre])

    // Dernière sauvegarde si l'agent ferme l'onglet.
    useEffect(() => {
        function avantFermeture(evenement: BeforeUnloadEvent) {
            if (!soumise && Object.keys(reponsesRef.current).length > 0) {
                void sauvegarder()
                evenement.preventDefault()
            }
        }
        window.addEventListener('beforeunload', avantFermeture)
        return () => window.removeEventListener('beforeunload', avantFermeture)
    }, [soumise, sauvegarder])

    function choisir(questionId: number, propositionId: number) {
        setReponses((actuelles) => ({
            ...actuelles,
            // Une seule proposition par question dans cette version ; le
            // modèle accepte un ensemble, pour les questions à réponses
            // multiples.
            [String(questionId)]: [propositionId],
        }))
    }

    if (chargement) return <p className="text-[var(--text-muted)]">Ouverture du sujet…</p>

    if (erreur && !sujet) {
        return (
            <EcranErreur
                titre="Sujet indisponible"
                icone={FileX2}
                message={erreur}
                action={{
                    libelle: 'Retour à mes évaluations',
                    vers: '/evaluations/mes-evaluations',
                }}
            />
        )
    }

    if (!sujet) return null

    if (soumise) {
        return (
            <div className="space-y-4">
                <h1 className="content-title">Copie soumise</h1>
                {/* Les verts de Tailwind ne suivaient pas le mode sombre :
                    l'encart restait vert clair sur fond marine. */}
                <p role="status" className="alerte alerte-succes">
                    {message}
                </p>
                <button
                    type="button"
                    onClick={() => naviguer('/evaluations/mes-notes')}
                    className="btn btn-primary"
                >
                    Voir mes notes
                </button>
            </div>
        )
    }

    const repondues = Object.keys(reponses).length
    const urgent = secondesRestantes < 300
    const manquantes = sujet.questions.length - repondues

    /**
     * RG18 — une évaluation ne se compose qu'une seule fois : l'agent doit
     * savoir qu'il n'y reviendra pas, et combien de questions il laisse sans
     * réponse.
     */
    async function demanderPuisSoumettre() {
        const accepte = await confirmer({
            titre: 'Soumettre votre copie ?',
            message: manquantes > 0
                ? `Il reste ${manquantes} question${manquantes > 1 ? 's' : ''} `
                  + 'sans réponse.'
                : 'Toutes les questions ont une réponse.',
            consequence: "Une évaluation ne se compose qu'une seule fois : "
                + 'vous ne pourrez plus y revenir ni modifier vos réponses (RG18).',
            libelleAction: 'Soumettre définitivement',
            gravite: manquantes > 0 ? 'danger' : 'avertissement',
        })
        if (accepte) await soumettre(false)
    }

    return (
        <div className="space-y-6">
            {/* ── Bandeau : compte à rebours et sauvegarde (RG23) ────────── */}
            <div className="sticky top-0 z-10 card flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-lg font-bold text-[var(--text-strong)]">
                        {sujet.evaluation.libelleType}
                    </h1>
                    <p className="text-sm text-[var(--text-muted)]">
                        {repondues} / {sujet.questions.length} questions répondues
                        {derniereSauvegarde && (
                            <> · enregistré à {derniereSauvegarde.toLocaleTimeString('fr-FR')}</>
                        )}
                    </p>
                </div>
                <div
                    className={`text-right ${urgent ? 'text-refus-700' : 'text-[var(--text-strong)]'}`}
                    role="timer"
                    aria-live="polite"
                    aria-label="Temps restant"
                >
                    <div className="text-2xl font-bold tabular-nums">
                        {formaterDuree(secondesRestantes)}
                    </div>
                    <div className="text-xs">temps restant</div>
                </div>
            </div>

            {urgent && (
                <p role="alert" className="alerte alerte-alerte">
                    Moins de cinq minutes. À l'heure de fin, votre copie sera soumise
                    automatiquement avec les réponses enregistrées (RG23).
                </p>
            )}
            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            {/* ── Questionnaire ─────────────────────────────────────────────
                 RG4 — les questions arrivent groupées par partie. Un
                 intertitre l'annonce à chaque changement : sur cent
                 questions, l'agent doit savoir où il en est dans l'épreuve,
                 et combien il reste de questions dans la partie en cours. */}
            <ol className="space-y-4">
                {sujet.questions.map((question, indice) => (
                    <li key={question.id} className="card">
                        {question.libelleType !== sujet.questions[indice - 1]?.libelleType && (
                            <p className="text-xs font-bold tracking-wide uppercase
                                          text-[var(--text-muted)] -mt-1 mb-3
                                          pb-2 border-b border-[var(--border)]">
                                {question.libelleType}
                                {' — '}
                                {sujet.questions.filter(
                                    (autre) => autre.libelleType === question.libelleType,
                                ).length} question
                                {sujet.questions.filter(
                                    (autre) => autre.libelleType === question.libelleType,
                                ).length > 1 ? 's' : ''}
                            </p>
                        )}
                        <fieldset>
                            <legend className="font-medium text-[var(--text-strong)]">
                                {indice + 1}. {question.enonce}
                            </legend>
                            <p className="text-xs text-[var(--text-muted)] mt-1 mb-3">
                                {question.libelleType} · {question.points} point
                                {question.points > 1 ? 's' : ''}
                            </p>
                            <div className="space-y-2">
                                {question.propositions.map((proposition) => (
                                    <label
                                        key={proposition.id}
                                        className="flex items-start gap-3 text-sm cursor-pointer"
                                    >
                                        <input
                                            type="radio"
                                            name={`question-${question.id}`}
                                            checked={
                                                reponses[String(question.id)]?.includes(
                                                    proposition.id,
                                                ) ?? false
                                            }
                                            onChange={() => choisir(question.id, proposition.id)}
                                            className="mt-0.5"
                                        />
                                        <span>{proposition.texte}</span>
                                    </label>
                                ))}
                            </div>
                        </fieldset>
                    </li>
                ))}
            </ol>

            <div className="flex flex-wrap gap-3 items-center">
                <button
                    type="button"
                    onClick={() => void sauvegarder()}
                    className="rounded border border-[var(--border-strong)] px-4 py-2 text-sm text-[var(--text)] hover:bg-[var(--surface-muted)]"
                >
                    Enregistrer maintenant
                </button>
                <button
                    type="button"
                    disabled={enCoursDEnvoi}
                    onClick={() => void demanderPuisSoumettre()}
                    className="btn btn-primary"
                >
                    {enCoursDEnvoi ? 'Envoi…' : 'Soumettre la copie'}
                </button>
                <p className="text-xs text-[var(--text-muted)]">
                    Une évaluation ne se compose qu'une seule fois (RG18).
                </p>
            </div>
        </div>
    )
}

/**
 * Le temps restant avant la fermeture du créneau (RG23).
 *
 * Au-delà d'un jour, le compte à rebours s'affichait « 167:41:46 » : un
 * nombre d'heures qu'il faut diviser de tête pour comprendre qu'il reste une
 * semaine. Passé vingt-quatre heures, on annonce donc les jours et les
 * heures ; en deçà, le compte à rebours reprend, à la seconde près — c'est
 * là qu'il compte vraiment.
 */
function formaterDuree(secondes: number): string {
    const deuxChiffres = (n: number) => String(n).padStart(2, '0')
    const jours = Math.floor(secondes / 86400)
    const heures = Math.floor((secondes % 86400) / 3600)
    const minutes = Math.floor((secondes % 3600) / 60)
    const reste = secondes % 60

    if (jours > 0) {
        return `${jours} j ${heures} h`
    }
    return heures > 0
        ? `${heures}:${deuxChiffres(minutes)}:${deuxChiffres(reste)}`
        : `${deuxChiffres(minutes)}:${deuxChiffres(reste)}`
}
