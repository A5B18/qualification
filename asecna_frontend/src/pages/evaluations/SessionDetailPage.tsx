/**
 * Détail d'une session d'examen — l'écran qui porte le workflow en 4 étapes.
 *
 * C'était la pièce manquante du projet : `grade-answer` attend un `answer_id`,
 * mais aucun écran n'affichait les réponses d'une session. L'évaluateur ne
 * pouvait donc pas corriger depuis l'interface, et le bouton « Soumettre »
 * partait systématiquement vers un 400 « N réponse(s) non corrigées ».
 *
 * Le même écran sert trois lectures, selon le rôle et l'état de la session :
 *   • ÉVALUATEUR, session SUBMITTED / CORRECTING / REJECTED → saisie des notes
 *   • CHEF D'UNITÉ, session PENDING_APPROVAL                → approuver / rejeter
 *   • AGENT                                                 → relecture de sa copie
 *     (sans le corrigé, que le backend ne lui envoie pas)
 */

import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
    CheckCircle2, XCircle, Send, ShieldCheck,
    AlertTriangle, FileText, Clock, User as UserIcon,
} from 'lucide-react'

import { evaluationsApi } from '../../api'
import { apiErrorMessage } from '../../api/client'
import { useAuth } from '../../store/authContextValue'
import {
    SessionStatusLabels, SessionStatusColors,
    QuestionTypeLabels,
    type Answer, type ExamSession, type SessionAnswers,
    type SessionStatus, type QuestionType,
} from '../../types'
import { formatDate } from '../../utils/dates'
import { hasRole } from '../../utils/roles'
import { useToast } from '../../components/ui/toastContext'
import PageHeader from '../../components/ui/PageHeader'

// ─── Habilitations ────────────────────────────────────────────────────────────

/** États dans lesquels le backend accepte une correction. */
const GRADABLE: SessionStatus[] = ['SUBMITTED', 'CORRECTING', 'REJECTED']

// ─── Saisie d'une note ────────────────────────────────────────────────────────

type GradePayload = {
    answer_id: number
    is_correct: boolean
    evaluator_score: number
    feedback: string
}

function AnswerCard({
    answer, index, canGrade, onGrade, isSaving,
}: {
    answer: Answer
    index: number
    canGrade: boolean
    onGrade: (payload: GradePayload) => void
    isSaving: boolean
}) {
    const question = answer.question_detail
    const maxPoints = question?.points ?? 0
    const alreadyGraded = answer.evaluator_score !== null

    // Un QCM se corrige par comparaison : l'option retenue est la bonne ou
    // elle ne l'est pas. On ne note donc pas a la place de l'evaluateur — le
    // bareme et le visa du chef restent sa responsabilite — mais on lui
    // propose le resultat de la comparaison en un clic.
    const expected = (question?.correct_answer ?? '').trim()
    const given = (answer.response ?? '').trim()
    const suggestion = expected === '' ? null : {
        isCorrect: expected.toLowerCase() === given.toLowerCase(),
        score: expected.toLowerCase() === given.toLowerCase() ? maxPoints : 0,
    }

    const [score, setScore] = useState<string>(
        answer.evaluator_score !== null ? String(answer.evaluator_score) : '',
    )
    const [isCorrect, setIsCorrect] = useState<boolean>(answer.is_correct ?? false)
    const [feedback, setFeedback] = useState(answer.feedback ?? '')

    // Le backend borne la note au barème de la question et répond 400 sinon.
    // On prévient la saisie fautive ici pour ne pas faire un aller-retour.
    const numericScore = Number(score)
    const scoreIsValid =
        score.trim() !== '' && Number.isFinite(numericScore)
        && numericScore >= 0 && numericScore <= maxPoints

    const scoreError =
        score.trim() === '' ? null
            : !Number.isFinite(numericScore) ? 'Le score doit être un nombre.'
                : numericScore < 0 || numericScore > maxPoints
                    ? `Le score doit être compris entre 0 et ${maxPoints} (barème de la question).`
                    : null

    return (
        <div className={`card p-5 border-l-4 ${alreadyGraded ? 'border-l-success-500' : 'border-l-warning-400'}`}>
            <div className="flex items-start justify-between gap-4 mb-3">
                <div className="min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs font-semibold text-gray-400">Question {index + 1}</span>
                        {question?.question_type && (
                            <span className="badge bg-gray-100 text-gray-600 dark:text-gray-300 dark:bg-white/5">
                                {QuestionTypeLabels[question.question_type as QuestionType] ?? question.question_type}
                            </span>
                        )}
                        <span className="badge bg-asecna-50 text-asecna-700 dark:bg-asecna-500/15 dark:text-asecna-400">{maxPoints} pt{maxPoints > 1 ? 's' : ''}</span>
                    </div>
                    <p className="text-sm font-medium text-gray-900 dark:text-white">{question?.text ?? '(énoncé indisponible)'}</p>
                </div>
                {alreadyGraded && (
                    <span className="shrink-0 text-sm font-semibold text-success-700 dark:text-success-400">
                        {answer.evaluator_score} / {maxPoints}
                    </span>
                )}
            </div>

            <div className="rounded-lg bg-gray-50 border border-gray-100 p-3 mb-3 dark:bg-white/[0.03] dark:border-gray-800">
                <p className="text-xs uppercase tracking-wide text-gray-400 mb-1">Réponse de l'agent</p>
                {/* Les options du QCM, avec le choix de l'agent et — pour un
                    correcteur — la bonne réponse. Sans elles on ne voyait pas
                    ce qui était proposé, donc pas ce qui a été écarté. */}
                {question?.options && question.options.length > 0 ? (
                    <ul className="space-y-1">
                        {question.options.map((opt, oi) => {
                            const chosen = opt.trim().toLowerCase() === given.toLowerCase()
                            const correct = expected !== ''
                                && opt.trim().toLowerCase() === expected.toLowerCase()
                            return (
                                <li key={oi} className="text-sm flex items-center gap-2">
                                    <span className={`w-4 shrink-0 text-center ${chosen ? 'text-asecna-700 dark:text-asecna-400' : 'text-transparent'}`}>●</span>
                                    <span className={correct ? 'text-success-800 font-medium' : 'text-gray-700 dark:text-gray-200'}>
                                        {opt}
                                    </span>
                                    {chosen && (
                                        <span className="badge text-xs bg-asecna-50 text-asecna-700 dark:bg-asecna-500/15 dark:text-asecna-400">choix de l'agent</span>
                                    )}
                                    {correct && (
                                        <span className="badge text-xs bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400">bonne réponse</span>
                                    )}
                                </li>
                            )
                        })}
                    </ul>
                ) : (
                    <p className="text-sm text-gray-800 whitespace-pre-wrap dark:text-gray-100">
                        {answer.response || <span className="text-gray-400 italic">Aucune réponse saisie</span>}
                    </p>
                )}
            </div>

            {/* Le corrigé n'est présent que si le backend nous l'a envoyé,
                c'est-à-dire pour un profil habilité à corriger. Quand les
                options sont là, il y est déjà signalé : pas de doublon. */}
            {question?.correct_answer && !(question.options && question.options.length > 0) && (
                <div className="rounded-lg bg-success-50 border border-success-100 p-3 mb-3 dark:bg-success-500/15">
                    <p className="text-xs uppercase tracking-wide text-success-600 mb-1">Réponse attendue</p>
                    <p className="text-sm text-success-900 whitespace-pre-wrap">{question.correct_answer}</p>
                </div>
            )}

            {canGrade ? (
                <form
                    className="space-y-3 pt-3 border-t border-gray-100 dark:border-gray-800"
                    onSubmit={(e) => {
                        e.preventDefault()
                        if (!scoreIsValid) return
                        onGrade({
                            answer_id: answer.id,
                            is_correct: isCorrect,
                            evaluator_score: numericScore,
                            feedback,
                        })
                    }}
                >
                    {/* La comparaison est automatique, la décision reste
                        à l'évaluateur : il applique, puis enregistre. */}
                    {suggestion && (
                        <div className="flex flex-wrap items-center gap-2 text-xs">
                            <span className={suggestion.isCorrect ? 'text-success-700 dark:text-success-400' : 'text-danger-700 dark:text-danger-400'}>
                                Comparaison QCM : option{' '}
                                {suggestion.isCorrect ? 'correcte' : 'erronée'}
                                {' '}→ {suggestion.score} / {maxPoints}
                            </span>
                            <button
                                type="button"
                                onClick={() => {
                                    setScore(String(suggestion.score))
                                    setIsCorrect(suggestion.isCorrect)
                                }}
                                className="btn btn-secondary"
                            >
                                Appliquer
                            </button>
                        </div>
                    )}

                    <div className="flex flex-wrap items-end gap-3">
                        <div>
                            <label className="form-label">
                                Note (0 à {maxPoints})
                            </label>
                            <input
                                type="number" step="0.25" min={0} max={maxPoints}
                                value={score}
                                onChange={(e) => setScore(e.target.value)}
                                className="form-control w-28"
                                placeholder="0"
                            />
                        </div>
                        <div>
                            <label className="form-label">Appréciation</label>
                            <div className="flex rounded-lg overflow-hidden border border-gray-200 dark:border-gray-800">
                                <button
                                    type="button"
                                    onClick={() => setIsCorrect(true)}
                                    className={`px-3 py-2 text-sm flex items-center gap-1.5 transition-colors ${isCorrect ? 'bg-success-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'}`}
                                >
                                    <CheckCircle2 size={14} /> Correcte
                                </button>
                                <button
                                    type="button"
                                    onClick={() => setIsCorrect(false)}
                                    className={`px-3 py-2 text-sm flex items-center gap-1.5 transition-colors ${!isCorrect ? 'bg-danger-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'}`}
                                >
                                    <XCircle size={14} /> Incorrecte
                                </button>
                            </div>
                        </div>
                        <button
                            type="submit"
                            disabled={!scoreIsValid || isSaving}
                            title={scoreError
                                ?? (score.trim() === ''
                                    ? `Saisir une note comprise entre 0 et ${maxPoints}.`
                                    : 'Enregistrer la note')}
                            className="btn btn-primary"
                        >
                            {alreadyGraded ? 'Modifier la note' : 'Enregistrer la note'}
                        </button>
                    </div>

                    {scoreError && (
                        <p className="text-xs text-danger-600 flex items-center gap-1">
                            <AlertTriangle size={12} /> {scoreError}
                        </p>
                    )}

                    <textarea
                        value={feedback}
                        onChange={(e) => setFeedback(e.target.value)}
                        rows={2}
                        placeholder="Commentaire à l'attention de l'agent (facultatif)"
                        className="form-control"
                    />
                </form>
            ) : (
                (answer.feedback || alreadyGraded) && (
                    <div className="pt-3 border-t border-gray-100 dark:border-gray-800">
                        {alreadyGraded && (
                            <p className="text-sm">
                                <span className="text-gray-500">Note attribuée : </span>
                                <span className="font-semibold">{answer.evaluator_score} / {maxPoints}</span>
                                {answer.is_correct !== null && (
                                    <span className={`ml-2 badge ${answer.is_correct ? 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400' : 'bg-danger-100 text-danger-700 dark:bg-danger-500/20 dark:text-danger-400'}`}>
                                        {answer.is_correct ? 'Correcte' : 'Incorrecte'}
                                    </span>
                                )}
                            </p>
                        )}
                        {answer.feedback && (
                            <p className="text-sm text-gray-600 mt-1 italic dark:text-gray-300">« {answer.feedback} »</p>
                        )}
                    </div>
                )
            )}
        </div>
    )
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function SessionDetailPage() {
    const { id } = useParams<{ id: string }>()
    const sessionId = Number(id)
    const qc = useQueryClient()
    const { user } = useAuth()

    const [rejectOpen, setRejectOpen] = useState(false)
    const [rejectReason, setRejectReason] = useState('')

    // Les messages passent par la pile partagée (components/ui/Toast) :
    // la confirmation reste visible même quand l'action part du bas de la
    // page, là où l'ancien bandeau en tête de contenu était hors écran.
    const { notify: pushToast } = useToast()
    const notify = (text: string, ok = true) =>
        pushToast(text, ok ? 'success' : 'error')

    const { data: session, isLoading: loadingSession, isError } = useQuery<ExamSession>({
        queryKey: ['session', sessionId],
        queryFn: () => evaluationsApi.session(sessionId).then(r => r.data),
        enabled: Number.isFinite(sessionId),
    })

    const { data: copie, isLoading: loadingAnswers } = useQuery<SessionAnswers>({
        queryKey: ['session-answers', sessionId],
        queryFn: () => evaluationsApi.sessionAnswers(sessionId).then(r => r.data),
        enabled: Number.isFinite(sessionId),
    })

    const refresh = () => {
        qc.invalidateQueries({ queryKey: ['session', sessionId] })
        qc.invalidateQueries({ queryKey: ['session-answers', sessionId] })
        qc.invalidateQueries({ queryKey: ['sessions'] })
    }

    const gradeMut = useMutation({
        mutationFn: (payload: GradePayload) => evaluationsApi.gradeAnswer(sessionId, payload),
        onSuccess: () => { refresh(); notify('Note enregistrée.') },
        onError: (err) => notify(apiErrorMessage(err, "La note n'a pas pu être enregistrée."), false),
    })

    const submitMut = useMutation({
        mutationFn: () => evaluationsApi.submitForApproval(sessionId),
        onSuccess: (res) => {
            refresh()
            notify(`Correction soumise au chef d'unité — score calculé : ${res.data.score}/100`)
        },
        onError: (err) => notify(apiErrorMessage(err, 'Soumission impossible.'), false),
    })

    const approveMut = useMutation({
        mutationFn: () => evaluationsApi.approveSession(sessionId),
        onSuccess: () => { refresh(); notify('Correction approuvée — le score est officiel.') },
        onError: (err) => notify(apiErrorMessage(err, 'Approbation impossible.'), false),
    })

    const rejectMut = useMutation({
        mutationFn: (reason: string) => evaluationsApi.rejectSession(sessionId, { reason }),
        onSuccess: () => {
            refresh(); setRejectOpen(false); setRejectReason('')
            notify("Correction rejetée — l'évaluateur doit la reprendre.")
        },
        onError: (err) => notify(apiErrorMessage(err, 'Rejet impossible.'), false),
    })

    if (loadingSession || loadingAnswers) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-asecna-600" />
            </div>
        )
    }

    if (isError || !session) {
        return (
            <div className="card text-center py-12">
                <AlertTriangle size={36} className="mx-auto text-gray-300 mb-3" />
                <p className="text-gray-600 dark:text-gray-300">Session introuvable, ou vous n'y avez pas accès.</p>
                <Link to="/evaluations" className="text-asecna-600 text-sm mt-3 inline-block">
                    Retour aux évaluations
                </Link>
            </div>
        )
    }

    const status = session.session_status
    const answers = copie?.results ?? []
    const unanswered = copie?.unanswered ?? []
    const pending = copie?.pending_correction ?? 0

    const isEvaluator = hasRole(user, 'EVALUATOR')
    const isChief = hasRole(user, 'UNIT_CHIEF') || hasRole(user, 'APPROVER')

    const canGrade = isEvaluator && GRADABLE.includes(status)
    // Le backend n'accepte la soumission que depuis CORRECTING ou REJECTED,
    // et seulement si plus aucune réponse n'attend de note.
    const canSubmit = isEvaluator && (status === 'CORRECTING' || status === 'REJECTED') && pending === 0
    const canDecide = isChief && status === 'PENDING_APPROVAL'

    const maxTotal = [...answers.map(a => a.question_detail?.points ?? 0),
    ...unanswered.map(q => q.points)].reduce((a, b) => a + b, 0)
    const earned = answers.reduce((acc, a) => acc + Number(a.evaluator_score ?? 0), 0)

    return (
        <div className="space-y-5">
            <PageHeader
                titre={session.exam_detail?.title ?? `Examen #${session.exam}`}
                icone={FileText}
                fil={[{ label: 'Évaluations', to: '/evaluations' },
                    { label: session.exam_detail?.title ?? `Examen #${session.exam}` }]}
                sousTitre={<span className="flex items-center gap-3 flex-wrap">
                    <span className="flex items-center gap-1">
                        <UserIcon size={13} aria-hidden="true" />
                        {session.agent_detail
                            ? `${session.agent_detail.first_name} ${session.agent_detail.last_name} (${session.agent_detail.matricule})`
                            : `Agent #${session.agent}`}
                    </span>
                    {session.submitted_at && (
                        <span className="flex items-center gap-1">
                            <Clock size={13} aria-hidden="true" /> Copie rendue le {formatDate(session.submitted_at)}
                        </span>
                    )}
                </span>}
                actions={
                    <span className={`badge ${SessionStatusColors[status]} text-sm px-3 py-1`}>
                        {SessionStatusLabels[status]}
                    </span>
                }
            />


            {status === 'REJECTED' && session.rejection_reason && (
                <div className="rounded-lg px-4 py-3 bg-danger-50 border border-danger-200 text-sm text-danger-800 dark:bg-danger-500/15 dark:text-danger-400 dark:border-danger-500/30">
                    <span className="font-semibold">Motif du rejet par le chef d'unité : </span>
                    {session.rejection_reason}
                </div>
            )}

            {/* Avancement de la correction */}
            <div className="card p-4">
                <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="flex items-center gap-6 text-sm">
                        <div>
                            <p className="text-gray-400 text-xs uppercase tracking-wide">Réponses corrigées</p>
                            <p className="font-semibold text-gray-900 dark:text-white">
                                {answers.length - pending} / {answers.length}
                            </p>
                        </div>
                        <div>
                            <p className="text-gray-400 text-xs uppercase tracking-wide">Points attribués</p>
                            <p className="font-semibold text-gray-900 dark:text-white">{earned} / {maxTotal}</p>
                        </div>
                        <div>
                            <p className="text-gray-400 text-xs uppercase tracking-wide">
                                {status === 'GRADED' ? 'Score officiel' : 'Score provisoire'}
                            </p>
                            <p className="font-semibold text-gray-900 dark:text-white">
                                {session.score !== null ? `${session.score} / 100` : '—'}
                                {session.is_passed !== null && (
                                    <span className={`ml-2 badge ${session.is_passed ? 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400' : 'bg-danger-100 text-danger-700 dark:bg-danger-500/20 dark:text-danger-400'}`}>
                                        {session.is_passed ? 'Admis' : 'Non admis'}
                                    </span>
                                )}
                            </p>
                        </div>
                    </div>

                    <div className="flex items-center gap-2">
                        {isEvaluator && (status === 'CORRECTING' || status === 'REJECTED') && (
                            <button
                                onClick={() => submitMut.mutate()}
                                disabled={!canSubmit || submitMut.isPending}
                                title={pending > 0
                                    ? `${pending} réponse(s) restent à corriger`
                                    : "Soumettre la correction au chef d'unité"}
                                className="btn btn-accent"
                            >
                                <Send size={15} /> Soumettre au chef d'unité
                            </button>
                        )}
                        {canDecide && (
                            <>
                                <button
                                    onClick={() => approveMut.mutate()}
                                    disabled={approveMut.isPending}
                                    title={approveMut.isPending
                                        ? 'Approbation en cours…'
                                        : 'Rendre le score officiel'}
                                    className="btn btn-success"
                                >
                                    <ShieldCheck size={15} /> Approuver
                                </button>
                                <button
                                    onClick={() => setRejectOpen(true)}
                                    className="px-4 py-2 rounded-lg text-sm font-medium bg-white border border-danger-200 text-danger-700 hover:bg-danger-50 transition-colors dark:bg-gray-900 dark:text-danger-400 dark:border-danger-500/30"
                                >
                                    Rejeter
                                </button>
                            </>
                        )}
                    </div>
                </div>

                {isEvaluator && pending > 0 && (status === 'CORRECTING' || status === 'REJECTED') && (
                    <p className="text-xs text-warning-700 mt-3 flex items-center gap-1 dark:text-warning-400">
                        <AlertTriangle size={12} />
                        {pending} réponse(s) n'ont pas encore été corrigées — la soumission restera
                        refusée tant qu'il en reste.
                    </p>
                )}
            </div>

            {/* Formulaire de rejet */}
            {rejectOpen && (
                <div className="card p-5 border border-danger-200 dark:border-danger-500/30">
                    <h3 className="card-title mb-2">Motif du rejet</h3>
                    <p className="text-sm text-gray-500 mb-3">
                        Le motif est obligatoire : il est transmis à l'évaluateur, qui pourra
                        reprendre sa correction.
                    </p>
                    <textarea
                        value={rejectReason}
                        onChange={(e) => setRejectReason(e.target.value)}
                        rows={3}
                        className="form-control"
                        placeholder="Expliquer pourquoi la correction est rejetée…"
                    />
                    <div className="flex gap-2 mt-3">
                        <button
                            onClick={() => rejectMut.mutate(rejectReason)}
                            disabled={!rejectReason.trim() || rejectMut.isPending}
                            title={rejectReason.trim()
                                ? 'Confirmer le rejet'
                                : "Le motif est obligatoire : il est transmis à l'évaluateur."}
                            className="btn btn-danger"
                        >
                            Confirmer le rejet
                        </button>
                        <button
                            onClick={() => { setRejectOpen(false); setRejectReason('') }}
                            className="btn btn-ghost"
                        >
                            Annuler
                        </button>
                    </div>
                </div>
            )}

            {/* Copie */}
            <div className="space-y-3">
                <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
                    Copie de l'agent ({answers.length} réponse{answers.length > 1 ? 's' : ''})
                </h2>

                {answers.length === 0 ? (
                    <div className="card text-center py-10 text-gray-400">
                        <FileText size={34} className="mx-auto mb-2 opacity-30" />
                        <p>Aucune réponse n'a été soumise pour cette session.</p>
                    </div>
                ) : (
                    answers.map((answer, i) => (
                        <AnswerCard
                            // Le `key` intègre la correction : il force le remontage
                            // du formulaire après enregistrement, pour que les champs
                            // reflètent la note réellement retenue par le serveur.
                            key={`${answer.id}-${answer.evaluator_score ?? 'vide'}`}
                            answer={answer}
                            index={i}
                            canGrade={canGrade}
                            isSaving={gradeMut.isPending}
                            onGrade={(payload) => gradeMut.mutate(payload)}
                        />
                    ))
                )}

                {/* Les questions sans réponse comptent pour 0 dans le score : les
                    masquer laisserait croire que la copie est complète. */}
                {unanswered.length > 0 && (
                    <div className="card p-4 bg-gray-50 border-dashed dark:bg-white/[0.03]">
                        <h3 className="text-sm font-semibold text-gray-600 mb-2 dark:text-gray-300">
                            {unanswered.length} question(s) laissée(s) sans réponse
                        </h3>
                        <p className="text-xs text-gray-500 mb-3">
                            Elles comptent pour 0 dans le score : le barème retenu est celui de
                            l'examen complet, pas celui des seules questions traitées.
                        </p>
                        <ul className="space-y-1.5">
                            {unanswered.map(q => (
                                <li key={q.id} className="text-sm text-gray-700 flex items-start gap-2 dark:text-gray-200">
                                    <span className="badge bg-gray-200 text-gray-600 shrink-0 dark:text-gray-300 dark:bg-white/10">{q.points} pt</span>
                                    <span>{q.text}</span>
                                </li>
                            ))}
                        </ul>
                    </div>
                )}
            </div>
        </div>
    )
}
