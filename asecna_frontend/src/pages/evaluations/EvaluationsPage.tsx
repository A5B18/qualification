import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { evaluationsApi, trainingApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import {
    Award, AlertTriangle,
    ThumbsUp, ThumbsDown, Plus, ChevronRight, PenLine,
} from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiErrorMessage } from '../../api/client'
import type { User, ExamSession, Exam, Training } from '../../types'
import { hasAnyRole } from '../../utils/roles'
import Modal from '../../components/ui/Modal'
import { clickableCard } from '../../utils/clickableRow'
import Button from '../../components/ui/Button'
import PageHeader from '../../components/ui/PageHeader'

const SESSION_STATUS_LABELS: Record<string, string> = {
    IN_PROGRESS: 'En cours',
    SUBMITTED: 'Soumise',
    CORRECTING: 'En correction',
    PENDING_APPROVAL: 'En attente chef',
    GRADED: 'Validée ✓',
    REJECTED: 'Rejetée',
}
const SESSION_STATUS_COLORS: Record<string, string> = {
    IN_PROGRESS: 'bg-info-100 text-info-700 dark:bg-info-500/20 dark:text-info-400',
    SUBMITTED: 'bg-warning-100 text-warning-700 dark:bg-warning-500/20 dark:text-warning-400',
    CORRECTING: 'bg-warning-100 text-warning-700 dark:bg-warning-500/20 dark:text-warning-400',
    PENDING_APPROVAL: 'bg-accent-100 text-accent-700 dark:bg-accent-500/20 dark:text-accent-400',
    GRADED: 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400',
    REJECTED: 'bg-danger-100 text-danger-700 dark:bg-danger-500/20 dark:text-danger-400',
}

/** Composition d'un examen — backend : `IsEvaluatorOrInstructor`. */
const canCreateExam = (user: User | null) => hasAnyRole(user, 'EVALUATOR', 'INSTRUCTOR')

/** Validation d'une correction — backend : `IsApproverOrUnitChief`. */
const canApprove = (user: User | null) => hasAnyRole(user, 'UNIT_CHIEF', 'APPROVER')

export default function EvaluationsPage() {
    const { user } = useAuth()
    const qc = useQueryClient()
    const navigate = useNavigate()

    // États
    const [showCreateExam, setShowCreateExam] = useState(false)
    const [rejectSessionId, setRejectSessionId] = useState<number | null>(null)
    const [rejectReason, setRejectReason] = useState('')
    const [actionMsg, setActionMsg] = useState<{ text: string; type: 'success' | 'error' } | null>(null)

    // Formulaire création examen
    const [examForm, setExamForm] = useState({
        title: '', description: '', passing_score: 70, training: '',
    })

    const flash = (text: string, type: 'success' | 'error' = 'success') => {
        setActionMsg({ text, type })
        setTimeout(() => setActionMsg(null), 4000)
    }

    // ── Queries ──────────────────────────────────────────────────────────────
    const { data: examsData, isLoading: loadingExams } = useQuery({
        queryKey: ['exams'],
        queryFn: () => evaluationsApi.exams().then(r => r.data),
    })
    const { data: sessionsData, isLoading: loadingSessions } = useQuery({
        queryKey: ['sessions'],
        queryFn: () => evaluationsApi.sessions().then(r => r.data),
    })
    const { data: trainingsData } = useQuery({
        queryKey: ['trainings-select'],
        queryFn: () => trainingApi.trainings().then(r => r.data),
        enabled: showCreateExam,
    })

    const exams = examsData?.results ?? []
    const sessions = sessionsData?.results ?? []
    const trainings = trainingsData?.results ?? []

    const pendingApproval = sessions.filter((s: ExamSession) => s.session_status === 'PENDING_APPROVAL')
    const graded = sessions.filter((s: ExamSession) => s.session_status === 'GRADED')
    const avgScore = graded.length > 0
        ? Math.round(graded.reduce((acc: number, s: ExamSession) => acc + Number(s.score ?? 0), 0) / graded.length)
        : 0

    // ── Mutations ─────────────────────────────────────────────────────────────

    const approveMut = useMutation({
        mutationFn: (id: number) => evaluationsApi.approveSession(id),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['sessions'] })
            flash('✅ Session approuvée')
        },
    })

    const rejectMut = useMutation({
        mutationFn: ({ id, reason }: { id: number; reason: string }) =>
            evaluationsApi.rejectSession(id, { reason }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['sessions'] })
            setRejectSessionId(null)
            setRejectReason('')
            flash('Session rejetée — l\'évaluateur doit recorriger')
        },
    })

    const submitApprovalMut = useMutation({
        mutationFn: (id: number) => evaluationsApi.submitForApproval(id),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['sessions'] })
            flash('📤 Correction soumise au chef d\'unité')
        },
    })

    const handleCreateExam = async (e: React.FormEvent) => {
        e.preventDefault()
        try {
            await evaluationsApi.create({
                title: examForm.title,
                description: examForm.description,
                passing_score: Number(examForm.passing_score),
                training: examForm.training ? Number(examForm.training) : null,
            })
            qc.invalidateQueries({ queryKey: ['exams'] })
            setShowCreateExam(false)
            setExamForm({ title: '', description: '', passing_score: 70, training: '' })
            flash('✅ Examen créé avec succès')
        } catch (err: unknown) {
            flash(apiErrorMessage(err, '❌ Erreur lors de la création'), 'error')
        }
    }

    return (
        <div className="space-y-6">
            {/* En-tête */}
            <PageHeader
                titre="Évaluations"
                icone={Award}
                fil={[{ label: 'Évaluations' }]}
                sousTitre={`${examsData?.count ?? 0} examens · ${sessionsData?.count ?? 0} sessions`}
                actions={
                    canCreateExam(user) ? (
                        <Button icon={Plus} onClick={() => setShowCreateExam(true)}>
                            Créer un examen
                        </Button>
                    ) : undefined
                }
            />

            {/* Notification */}
            {actionMsg && (
                <div className={`p-3 rounded-xl text-sm font-medium border ${actionMsg.type === 'success'
                        ? 'bg-success-50 border-success-200 text-success-800 dark:bg-success-500/15 dark:text-success-400 dark:border-success-500/30'
                        : 'bg-danger-50 border-danger-200 text-danger-800 dark:bg-danger-500/15 dark:text-danger-400 dark:border-danger-500/30'
                    }`}>
                    {actionMsg.text}
                </div>
            )}

            {/* KPIs */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {[
                    { label: 'Examens', value: examsData?.count ?? 0, color: 'bg-asecna-50 border-asecna-200 text-asecna-700 dark:bg-asecna-500/15 dark:text-asecna-400 dark:border-asecna-500/30' },
                    { label: 'Sessions', value: sessionsData?.count ?? 0, color: 'bg-info-50 border-info-200 text-info-700 dark:bg-info-500/15 dark:text-info-400 dark:border-info-500/30' },
                    { label: 'En attente approbation', value: pendingApproval.length, color: pendingApproval.length > 0 ? 'bg-accent-50 border-accent-300 text-accent-700 dark:bg-accent-500/15 dark:text-accent-400' : 'bg-gray-50 border-gray-200 text-gray-500 dark:bg-white/[0.03] dark:border-gray-800' },
                    { label: 'Score moyen validé', value: graded.length > 0 ? `${avgScore}%` : '—', color: avgScore >= 70 ? 'bg-success-50 border-success-200 text-success-700' : 'bg-gray-50 border-gray-200 text-gray-500 dark:bg-white/[0.03] dark:border-gray-800' },
                ].map(({ label, value, color }) => (
                    <div key={label} className={`rounded-xl border p-5 ${color}`}>
                        <div className="text-2xl font-bold">{value}</div>
                        <div className="text-sm mt-1">{label}</div>
                    </div>
                ))}
            </div>

            {/* Corrections en attente (chef d'unité / approbateur) */}
            {canApprove(user) && pendingApproval.length > 0 && (
                <div className="card border-l-4 border-accent-500">
                    <h2 className="card-title mb-3">
                        <AlertTriangle size={18} className="text-accent-600" />
                        Corrections à valider ({pendingApproval.length})
                    </h2>
                    <div className="space-y-3">
                        {pendingApproval.map((session: ExamSession) => (
                            <div key={session.id} className="flex items-center justify-between p-3 rounded-xl bg-accent-50 border border-accent-100 dark:bg-accent-500/15">
                                <div>
                                    <div className="text-sm font-medium text-gray-900 dark:text-white">
                                        {session.agent_detail?.first_name} {session.agent_detail?.last_name}
                                        <span className="ml-2 text-xs text-gray-500">({session.agent_detail?.matricule})</span>
                                    </div>
                                    <div className="text-xs text-gray-500 mt-0.5">
                                        {session.exam_detail?.title} — Score provisoire :
                                        <strong className={`ml-1 ${Number(session.score ?? 0) >= (session.exam_detail?.passing_score ?? 70) ? 'text-success-600' : 'text-danger-600'}`}>
                                            {session.score ?? '?'}/100
                                        </strong>
                                    </div>
                                    {session.graded_by_detail && (
                                        <div className="text-xs text-accent-600 mt-0.5">
                                            Corrigé par : {session.graded_by_detail?.first_name} {session.graded_by_detail?.last_name}
                                        </div>
                                    )}
                                </div>
                                <div className="flex items-center gap-2">
                                    <button
                                        onClick={() => approveMut.mutate(session.id)}
                                        disabled={approveMut.isPending}
                                        title={approveMut.isPending
                                            ? 'Approbation en cours…'
                                            : 'Rendre le score officiel'}
                                        className="btn btn-success btn-sm"
                                    >
                                        <ThumbsUp size={12} /> Approuver
                                    </button>
                                    <button
                                        onClick={() => { setRejectSessionId(session.id); setRejectReason('') }}
                                        className="btn btn-danger btn-sm"
                                    >
                                        <ThumbsDown size={12} /> Rejeter
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                {/* Examens */}
                <div className="card">
                    <h2 className="card-title mb-4">Examens disponibles</h2>
                    {loadingExams ? (
                        <div className="flex items-center justify-center h-24">
                            <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-asecna-600" />
                        </div>
                    ) : exams.length === 0 ? (
                        <div className="text-center py-10 text-gray-400">
                            <Award size={36} className="mx-auto mb-2 opacity-30" />
                            <p className="text-sm">Aucun examen créé</p>
                            {canCreateExam(user) && (
                                <button
                                    onClick={() => setShowCreateExam(true)}
                                    className="mt-3 text-sm text-asecna-600 hover:underline"
                                >
                                    Créer le premier examen →
                                </button>
                            )}
                        </div>
                    ) : (
                        <div className="space-y-2">
                            {exams.map((exam: Exam) => (
                                <div key={exam.id} className="flex items-center justify-between gap-2 p-3 rounded-xl bg-gray-50 hover:bg-gray-100 transition-colors dark:bg-white/[0.03] dark:hover:bg-white/10">
                                    <div className="min-w-0">
                                        <div className="text-sm font-medium text-gray-900 dark:text-white">{exam.title}</div>
                                        <div className="text-xs text-gray-500">
                                            {exam.training_detail?.title ?? 'Sans formation'} · Seuil {exam.passing_score ?? 70}%
                                            {exam.questions_count !== undefined && ` · ${exam.questions_count} question${exam.questions_count > 1 ? 's' : ''}`}
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-2 shrink-0">
                                        <span className={`badge text-xs ${exam.exam_status === 'PUBLISHED' ? 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400' : 'bg-gray-100 text-gray-500 dark:bg-white/5'}`}>
                                            {exam.exam_status === 'PUBLISHED' ? 'Publié' : 'Brouillon'}
                                        </span>
                                        {/* Un évaluateur compose l'examen ; un agent le passe. */}
                                        {canCreateExam(user) ? (
                                            <Link
                                                to={`/evaluations/exams/${exam.id}`}
                                                title="Composer l'examen (questions, publication)"
                                                className="text-xs px-2 py-1 bg-asecna-50 text-asecna-700 hover:bg-asecna-100 rounded-lg transition-colors flex items-center gap-1 dark:bg-asecna-500/15 dark:text-asecna-400 dark:hover:bg-asecna-500/25"
                                            >
                                                <PenLine size={12} /> Composer
                                            </Link>
                                        ) : exam.exam_status === 'PUBLISHED' && (
                                            <Link
                                                to={`/evaluations/exams/${exam.id}/compose`}
                                                className="text-xs px-2 py-1 bg-asecna-600 text-white hover:bg-asecna-700 rounded-lg transition-colors"
                                            >
                                                Passer l'épreuve
                                            </Link>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Sessions */}
                <div className="card">
                    <h2 className="card-title mb-4">Suivi des sessions</h2>
                    {loadingSessions ? (
                        <div className="flex items-center justify-center h-24">
                            <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-asecna-600" />
                        </div>
                    ) : sessions.length === 0 ? (
                        <p className="text-gray-400 text-sm text-center py-10">Aucune session enregistrée</p>
                    ) : (
                        <div className="space-y-2">
                            {sessions.slice(0, 10).map((session: ExamSession) => {
                                const st = session.session_status as string
                                const pending = session.pending_correction_count ?? 0
                                // La soumission n'est acceptée que depuis CORRECTING ou
                                // REJECTED, et seulement si tout est corrigé. L'ancien
                                // bouton ignorait le second point : il partait donc vers
                                // un 400 « N réponse(s) non corrigées ». La ligne mène
                                // désormais à l'écran de correction, qui permet justement
                                // de les corriger.
                                const canSubmit =
                                    (st === 'CORRECTING' || st === 'REJECTED') && pending === 0
                                return (
                                    <div
                                        key={session.id}
                                        {...clickableCard(
                                            () => navigate(`/evaluations/sessions/${session.id}`),
                                            `Ouvrir la copie de ${session.agent_detail?.matricule ?? `l'agent #${session.agent}`}`,
                                        )}
                                        className="flex items-center justify-between gap-2 p-3 rounded-xl bg-gray-50 hover:bg-gray-100 cursor-pointer transition-colors dark:bg-white/[0.03] dark:hover:bg-white/10"
                                    >
                                        <div className="min-w-0">
                                            <div className="text-sm font-medium text-gray-900 dark:text-white">
                                                {session.agent_detail?.matricule ?? `Agent #${session.agent}`}
                                            </div>
                                            <div className="text-xs text-gray-500">
                                                {session.exam_detail?.title ?? '—'}
                                                {session.score != null &&
                                                    <span className={`ml-2 font-semibold ${Number(session.score) >= (session.exam_detail?.passing_score ?? 70) ? 'text-success-600' : 'text-danger-500'}`}>
                                                        {session.score}/100
                                                    </span>
                                                }
                                                {pending > 0 && (
                                                    <span className="ml-2 text-warning-600">
                                                        {pending} réponse(s) à corriger
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-2 shrink-0">
                                            {canSubmit && canCreateExam(user) && (
                                                <button
                                                    onClick={(e) => {
                                                        e.stopPropagation()
                                                        submitApprovalMut.mutate(session.id)
                                                    }}
                                                    disabled={submitApprovalMut.isPending}
                                                    title={submitApprovalMut.isPending
                                                        ? 'Envoi en cours…'
                                                        : "Soumettre la correction au chef d'unité"}
                                                    className="btn btn-soft-accent btn-sm"
                                                >
                                                    Soumettre
                                                </button>
                                            )}
                                            <span className={`badge text-xs ${SESSION_STATUS_COLORS[st] ?? 'bg-gray-100 text-gray-600 dark:bg-white/5'}`}>
                                                {SESSION_STATUS_LABELS[st] ?? st}
                                            </span>
                                            <ChevronRight size={15} className="text-gray-300" />
                                        </div>
                                    </div>
                                )
                            })}
                        </div>
                    )}
                </div>
            </div>

            {/* ── Modal : Créer un examen ─────────────────────────────────────────── */}
            {showCreateExam && (
                <Modal
                    titre="Créer un examen"
                    onClose={() => setShowCreateExam(false)}
                >
                    <form onSubmit={handleCreateExam} className="space-y-4">
                        <div>
                            <label className="form-label">Titre *</label>
                            <input
                                type="text" required
                                className="form-control"
                                placeholder="Ex: QCM CNS/ATM — Niveau 1"
                                value={examForm.title}
                                onChange={e => setExamForm(f => ({ ...f, title: e.target.value }))}
                            />
                        </div>
                        <div>
                            <label className="form-label">Formation associée</label>
                            <select
                                className="form-control"
                                value={examForm.training}
                                onChange={e => setExamForm(f => ({ ...f, training: e.target.value }))}
                            >
                                <option value="">— Aucune formation —</option>
                                {trainings.map((t: Training) => (
                                    <option key={t.id} value={t.id}>{t.title}</option>
                                ))}
                            </select>
                        </div>
                        <div>
                            <label className="form-label">Score minimal de réussite (%)</label>
                            <input
                                type="number" min="0" max="100"
                                className="form-control"
                                value={examForm.passing_score}
                                onChange={e => setExamForm(f => ({ ...f, passing_score: Number(e.target.value) }))}
                            />
                        </div>
                        <div>
                            <label className="form-label">Description</label>
                            <textarea
                                className="form-control min-h-[80px] resize-none"
                                placeholder="Description de l'examen..."
                                value={examForm.description}
                                onChange={e => setExamForm(f => ({ ...f, description: e.target.value }))}
                            />
                        </div>
                        <div className="flex gap-3 justify-end pt-2">
                            <button
                                type="button"
                                onClick={() => setShowCreateExam(false)}
                                className="btn btn-ghost"
                            >
                                Annuler
                            </button>
                            <button
                                type="submit"
                                className="btn btn-primary"
                            >
                                Créer l'examen
                            </button>
                        </div>
                    </form>
                </Modal>
            )}

            {/* ── Modal : Rejeter ────────────────────────────────────────────────── */}
            {rejectSessionId !== null && (
                <Modal
                    titre="Motif de rejet"
                    onClose={() => setRejectSessionId(null)}
                >
                    <textarea
                        className="form-control min-h-[100px] resize-none"
                        placeholder="Expliquer pourquoi la correction est rejetée..."
                        value={rejectReason}
                        onChange={e => setRejectReason(e.target.value)}
                    />
                    <div className="flex gap-3 mt-4 justify-end">
                        <button
                            onClick={() => setRejectSessionId(null)}
                            className="btn btn-ghost"
                        >
                            Annuler
                        </button>
                        <button
                            onClick={() => rejectSessionId && rejectMut.mutate({ id: rejectSessionId, reason: rejectReason })}
                            disabled={!rejectReason.trim() || rejectMut.isPending}
                            title={rejectReason.trim()
                                ? 'Confirmer le rejet'
                                : "Le motif est obligatoire : il est transmis à l'évaluateur."}
                            className="btn btn-danger"
                        >
                            Confirmer le rejet
                        </button>
                    </div>
                </Modal>
            )}
        </div>
    )
}
