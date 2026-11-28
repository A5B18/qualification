import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { probationApi, agentsApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import {
    ClipboardList, AlertTriangle, CheckCircle, Plus, Star,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { useState } from 'react'
import { apiErrorMessage } from '../../api/client'
import { useNow, daysUntil, isWithinAlertWindow } from '../../utils/dates'
import type { User, ProbationPeriod } from '../../types'
import { hasAnyRole } from '../../utils/roles'
import { useToast } from '../../components/ui/toastContext'
import Modal from '../../components/ui/Modal'
import PageHeader from '../../components/ui/PageHeader'
import Button from '../../components/ui/Button'

const STATUS_LABELS: Record<string, string> = {
    IN_PROGRESS: 'En cours', PASSED: 'Réussie ✓', FAILED: 'Échouée',
}
const STATUS_COLORS: Record<string, string> = {
    IN_PROGRESS: 'bg-info-100 text-info-700 dark:bg-info-500/20 dark:text-info-400',
    PASSED: 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400',
    FAILED: 'bg-danger-100 text-danger-700 dark:bg-danger-500/20 dark:text-danger-400',
}

/** Ouverture d'une période — backend : `IsApproverOrUnitChief`. */
const canCreate = (user: User | null) => hasAnyRole(user, 'UNIT_CHIEF', 'APPROVER')

/** Saisie du score final — backend : `IsEvaluator`. */
const canFinalize = (user: User | null) => hasAnyRole(user, 'EVALUATOR', 'UNIT_CHIEF')

export default function ProbationPage() {
    const { user } = useAuth()
    const qc = useQueryClient()
    // Référence temporelle figée : évite que deux lignes du tableau soient
    // calculées sur des instants différents (et le calcul reste pur)
    const now = useNow()

    const [statusFilter, setStatusFilter] = useState('ALL')
    const [showCreate, setShowCreate] = useState(false)
    const [finalizeId, setFinalizeId] = useState<number | null>(null)
    const [score, setScore] = useState<number>(70)
    const [comment, setComment] = useState('')
    const [createForm, setCreateForm] = useState({ agent: '', start_date: '', end_date: '' })

    // Les messages passent par la pile partagée (components/ui/Toast) :
    // la confirmation reste visible même quand l'action part du bas de la
    // page, là où l'ancien bandeau en tête de contenu était hors écran.
    const { notify: pushToast } = useToast()
    const notify = (text: string, ok = true) =>
        pushToast(text, ok ? 'success' : 'error')

    const { data, isLoading } = useQuery({
        queryKey: ['probations-all', statusFilter],
        queryFn: () => probationApi.list(statusFilter !== 'ALL' ? { probation_status: statusFilter } : {}).then(r => r.data),
    })
    const { data: agentsData } = useQuery({
        queryKey: ['agents-select-prob'],
        queryFn: () => agentsApi.list().then(r => r.data),
        enabled: showCreate,
    })

    const probations = data?.results ?? []
    const agents = agentsData?.results ?? []
    const inProgress = probations.filter((p: ProbationPeriod) => p.probation_status === 'IN_PROGRESS').length
    const passed = probations.filter((p: ProbationPeriod) => p.probation_status === 'PASSED').length
    const failed = probations.filter((p: ProbationPeriod) => p.probation_status === 'FAILED').length

    const createMut = useMutation({
        mutationFn: (data: Record<string, string>) => probationApi.create({ ...data, agent: Number(data.agent), attempt_number: 1 }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['probations-all'] })
            setShowCreate(false)
            setCreateForm({ agent: '', start_date: '', end_date: '' })
            notify('Période d\'essai créée')
        },
        onError: (e: unknown) => notify(apiErrorMessage(e, 'Erreur lors de la création'), false),
    })

    const finalizeMut = useMutation({
        mutationFn: ({ id, score, comment }: { id: number; score: number; comment: string }) =>
            probationApi.finalize(id, { score, unit_chief_comment: comment }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['probations-all'] })
            setFinalizeId(null)
            notify(`✅ Évaluation enregistrée — Score : ${score}/100`)
        },
        onError: (e: unknown) => notify(apiErrorMessage(e, 'Erreur lors de la finalisation'), false),
    })

    const dueAlert = probations.filter((p: ProbationPeriod) => {
        if (p.probation_status !== 'IN_PROGRESS') return false
        return isWithinAlertWindow(daysUntil(p.end_date, now))
    })

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Périodes d'essai"
                icone={ClipboardList}
                fil={[{ label: 'Probation' }]}
                sousTitre={`${data?.count ?? 0} périodes enregistrées`}
                actions={canCreate(user) && (
                    <Button variant="warning" icon={Plus} onClick={() => setShowCreate(true)}>
                        Nouvelle période
                    </Button>
                )}
            />


            {/* Alerte J-14 */}
            {dueAlert.length > 0 && (
                <div className="flex items-center gap-3 p-3 bg-danger-50 border-l-4 border-danger-500 rounded-xl text-sm dark:bg-danger-500/15">
                    <AlertTriangle size={16} className="text-danger-600 flex-shrink-0" />
                    <span className="text-danger-800 font-medium dark:text-danger-400">
                        ⚠️ {dueAlert.length} période(s) d'essai se terminent dans moins de 14 jours — Évaluation requise !
                    </span>
                </div>
            )}

            {/* KPIs */}
            <div className="grid grid-cols-3 gap-4">
                {[
                    { label: 'En cours', value: inProgress, s: 'IN_PROGRESS', color: 'bg-info-50 border-info-200 text-info-700 dark:bg-info-500/15 dark:text-info-400 dark:border-info-500/30' },
                    { label: 'Réussies', value: passed, s: 'PASSED', color: 'bg-success-50 border-success-200 text-success-700 dark:bg-success-500/15 dark:text-success-400 dark:border-success-500/30' },
                    { label: 'Échouées', value: failed, s: 'FAILED', color: 'bg-danger-50 border-danger-200 text-danger-700 dark:bg-danger-500/15 dark:text-danger-400 dark:border-danger-500/30' },
                ].map(({ label, value, s, color }) => (
                    <button key={s} onClick={() => setStatusFilter(statusFilter === s ? 'ALL' : s)}
                        className={`rounded-xl border p-4 text-left transition-all ${color} ${statusFilter === s ? 'ring-2 ring-offset-1 ring-warning-400' : ''}`}>
                        <div className="text-2xl font-bold">{value}</div>
                        <div className="text-sm">{label}</div>
                    </button>
                ))}
            </div>

            {/* Table */}
            <div className="card p-0 overflow-hidden">
                {isLoading ? (
                    <div className="flex items-center justify-center h-40">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-warning-600" />
                    </div>
                ) : probations.length === 0 ? (
                    <div className="text-center py-12 text-gray-400">
                        <ClipboardList size={40} className="mx-auto mb-2 opacity-30" />
                        <p>Aucune période d'essai enregistrée</p>
                    </div>
                ) : (
                    <table className="table-admin">
                        <thead>
                            <tr>
                                {['Agent', 'Tentative', 'Début', 'Fin', 'Jours restants', 'Score', 'Statut', 'Actions'].map(h => (
                                    <th key={h}>{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {probations.map((p: ProbationPeriod) => {
                                const daysLeft = daysUntil(p.end_date, now)
                                const urgent = isWithinAlertWindow(daysLeft) && p.probation_status === 'IN_PROGRESS'
                                return (
                                    <tr key={p.id} className={urgent ? 'bg-danger-50/50' : ''}>
                                        <td>
                                            <Link to={`/agents/${p.agent}`} className="font-medium text-asecna-700 hover:underline font-mono text-xs dark:text-asecna-400">
                                                {p.agent_detail?.matricule ?? `#${p.agent}`}
                                            </Link>
                                            <div className="text-xs text-gray-400">
                                                {p.agent_detail?.first_name} {p.agent_detail?.last_name}
                                            </div>
                                        </td>
                                        <td className="text-gray-600 dark:text-gray-300">#{p.attempt_number}</td>
                                        <td className="text-gray-600 dark:text-gray-300">{new Date(p.start_date).toLocaleDateString('fr-FR')}</td>
                                        <td className="text-gray-600 dark:text-gray-300">{new Date(p.end_date).toLocaleDateString('fr-FR')}</td>
                                        <td>
                                            {p.probation_status === 'IN_PROGRESS' && daysLeft > 0 ? (
                                                <span className={`font-bold ${urgent ? 'text-danger-600' : daysLeft < 30 ? 'text-warning-500' : 'text-gray-600'}`}>
                                                    {urgent && '⚠️ '}{daysLeft}j
                                                </span>
                                            ) : '—'}
                                        </td>
                                        <td>
                                            {p.score != null ? (
                                                <span className={`font-semibold flex items-center gap-1 ${Number(p.score) >= 70 ? 'text-success-600' : 'text-danger-500'}`}>
                                                    <Star size={12} /> {p.score}/100
                                                </span>
                                            ) : '—'}
                                        </td>
                                        <td>
                                            <span className={`badge text-xs ${STATUS_COLORS[p.probation_status]}`}>
                                                {STATUS_LABELS[p.probation_status]}
                                            </span>
                                        </td>
                                        <td>
                                            {p.probation_status === 'IN_PROGRESS' && canFinalize(user) && (
                                                <button
                                                    onClick={() => { setFinalizeId(p.id); setScore(70); setComment('') }}
                                                    className="btn btn-soft-warning btn-sm">
                                                    <CheckCircle size={11} /> Évaluer
                                                </button>
                                            )}
                                        </td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                )}
            </div>

            {/* Modal : Créer */}
            {showCreate && (
                <Modal
                    titre="Nouvelle période d'essai"
                    onClose={() => setShowCreate(false)}
                >
                    <form onSubmit={e => { e.preventDefault(); createMut.mutate(createForm) }} className="space-y-4">
                        <div>
                            <label className="form-label">Agent *</label>
                            <select required value={createForm.agent} onChange={e => setCreateForm(f => ({ ...f, agent: e.target.value }))}
                                className="form-control">
                                <option value="">— Choisir —</option>
                                {agents.map((a: User) => (
                                    <option key={a.id} value={a.id}>{a.first_name} {a.last_name} ({a.matricule})</option>
                                ))}
                            </select>
                        </div>
                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="form-label">Date début *</label>
                                <input required type="date" value={createForm.start_date}
                                    onChange={e => setCreateForm(f => ({ ...f, start_date: e.target.value }))}
                                    className="form-control" />
                            </div>
                            <div>
                                <label className="form-label">Date fin *</label>
                                <input required type="date" value={createForm.end_date}
                                    onChange={e => setCreateForm(f => ({ ...f, end_date: e.target.value }))}
                                    className="form-control" />
                            </div>
                        </div>
                        <div className="flex gap-3 justify-end pt-2">
                            <button type="button" onClick={() => setShowCreate(false)} className="btn btn-ghost">Annuler</button>
                            <button type="submit" disabled={createMut.isPending}
                                title="Créer la période d'essai"
                                className="btn btn-warning">
                                {createMut.isPending ? 'Création...' : 'Créer'}
                            </button>
                        </div>
                    </form>
                </Modal>
            )}

            {/* Modal : Finaliser / Évaluer */}
            {finalizeId !== null && (
                <Modal
                    titre="Évaluation de la période d'essai"
                    onClose={() => setFinalizeId(null)}
                >
                    <div className="space-y-4">
                        <div>
                            <label className="form-label">
                                Score final : <span className={`font-bold text-lg ${score >= 70 ? 'text-success-600' : 'text-danger-500'}`}>{score}/100</span>
                                {score < 70 && <span className="ml-2 text-xs text-danger-500">(Échec — seuil 70/100)</span>}
                            </label>
                            <input type="range" min={0} max={100} value={score}
                                onChange={e => setScore(Number(e.target.value))}
                                className="w-full accent-warning-500" />
                            <div className="flex justify-between text-xs text-gray-400 mt-1">
                                <span>0</span><span>50</span><span>100</span>
                            </div>
                        </div>
                        <div>
                            <label className="form-label">Commentaire</label>
                            <textarea value={comment} onChange={e => setComment(e.target.value)}
                                rows={3} placeholder="Observations sur la période d'essai..."
                                className="form-control resize-none" />
                        </div>
                        {score >= 70 ? (
                            <div className="p-3 bg-success-50 border border-success-200 rounded-xl text-sm text-success-700 dark:bg-success-500/15 dark:text-success-400 dark:border-success-500/30">
                                ✅ L'agent sera marqué comme <strong>Réussi</strong> — statut mis à jour.
                            </div>
                        ) : (
                            <div className="p-3 bg-danger-50 border border-danger-200 rounded-xl text-sm text-danger-700 dark:bg-danger-500/15 dark:text-danger-400 dark:border-danger-500/30">
                                ⚠️ Score inférieur à 70/100 — La période d'essai sera marquée comme <strong>Échouée</strong>.
                            </div>
                        )}
                    </div>
                    <div className="flex gap-3 mt-5 justify-end">
                        <button onClick={() => setFinalizeId(null)} className="btn btn-ghost">Annuler</button>
                        <button
                            disabled={finalizeMut.isPending}
                            title="Enregistrer le score et clôturer la période"
                            onClick={() => finalizeMut.mutate({ id: finalizeId!, score, comment })}
                            className="btn btn-warning">
                            {finalizeMut.isPending ? 'Enregistrement...' : 'Valider l\'évaluation'}
                        </button>
                    </div>
                </Modal>
            )}
        </div>
    )
}
