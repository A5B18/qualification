import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { trainingApi } from '../../api'
import { ShieldCheck, AlertTriangle, Clock, CheckCircle, XCircle, MinusCircle } from 'lucide-react'
import { useState } from 'react'
import type { QualificationMaintenance } from '../../types'
import Modal from '../../components/ui/Modal'
import PageHeader from '../../components/ui/PageHeader'

const STATUS_LABELS: Record<string, string> = {
    PENDING: 'En attente',
    PASSED: 'Réussi ✓',
    FAILED: 'Échoué',
    WAIVED: 'Dispensé',
}
const STATUS_COLORS: Record<string, string> = {
    PENDING: 'bg-warning-100 text-warning-700 dark:bg-warning-500/20 dark:text-warning-400',
    PASSED: 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400',
    FAILED: 'bg-danger-100 text-danger-700 dark:bg-danger-500/20 dark:text-danger-400',
    WAIVED: 'bg-gray-100 text-gray-600 dark:bg-white/5',
}
const STATUS_ICONS: Record<string, React.ReactNode> = {
    PENDING: <Clock size={14} />,
    PASSED: <CheckCircle size={14} />,
    FAILED: <XCircle size={14} />,
    WAIVED: <MinusCircle size={14} />,
}

export default function QualificationMaintenancePage() {
    const qc = useQueryClient()
    const [finalizeId, setFinalizeId] = useState<number | null>(null)
    const [score, setScore] = useState('')
    const [notes, setNotes] = useState('')
    const [actionMsg, setActionMsg] = useState<string | null>(null)

    const { data: maintData, isLoading } = useQuery({
        queryKey: ['maintenances'],
        queryFn: () => trainingApi.maintenances().then(r => r.data),
    })

    const { data: overdueData } = useQuery({
        queryKey: ['maintenances-overdue'],
        queryFn: () => trainingApi.overdueMaintenances().then(r => r.data),
    })

    const maintenances = maintData?.results ?? []
    const overdue = overdueData?.results ?? []
    const pending = maintenances.filter((m: QualificationMaintenance) => m.maintenance_status === 'PENDING')
    const passed = maintenances.filter((m: QualificationMaintenance) => m.maintenance_status === 'PASSED')

    const finalizeMut = useMutation({
        mutationFn: ({ id, score, notes }: { id: number; score: number; notes: string }) =>
            trainingApi.finalizeMaintenace(id, { score, notes }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['maintenances'] })
            qc.invalidateQueries({ queryKey: ['maintenances-overdue'] })
            setFinalizeId(null)
            setScore('')
            setNotes('')
            setActionMsg('✅ Résultat enregistré')
            setTimeout(() => setActionMsg(null), 3000)
        },
        onError: () => setActionMsg('❌ Erreur lors de la saisie du score'),
    })

    const waiveMut = useMutation({
        mutationFn: (id: number) => trainingApi.waiveMaintenance(id, { notes: 'Dispensé par le chef d\'unité.' }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['maintenances'] })
            setActionMsg('ℹ️ Agent dispensé')
            setTimeout(() => setActionMsg(null), 3000)
        },
    })

    const today = new Date()
    const getDaysUntil = (dateStr: string) =>
        Math.ceil((new Date(dateStr).getTime() - today.getTime()) / 86400000)

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Maintien de qualification"
                icone={ShieldCheck}
                fil={[{ label: 'Formations', to: '/training' }, { label: 'Maintien QF' }]}
                sousTitre={<>Contrôle biennal — seuil minimum <strong>70/100</strong></>}
            />

            {actionMsg && (
                <div className="p-3 bg-info-50 border border-info-200 rounded-lg text-info-800 text-sm font-medium dark:bg-info-500/15 dark:text-info-400 dark:border-info-500/30">
                    {actionMsg}
                </div>
            )}

            {/* KPIs */}
            <div className="grid grid-cols-4 gap-4">
                {[
                    { label: 'Total', value: maintData?.count ?? 0, color: 'bg-gray-50 border-gray-200 text-gray-700 dark:text-gray-200 dark:bg-white/[0.03] dark:border-gray-800' },
                    { label: 'En attente', value: pending.length, color: 'bg-warning-50 border-warning-200 text-warning-700 dark:bg-warning-500/15 dark:text-warning-400 dark:border-warning-500/30' },
                    { label: 'Réussis', value: passed.length, color: 'bg-success-50 border-success-200 text-success-700 dark:bg-success-500/15 dark:text-success-400 dark:border-success-500/30' },
                    { label: 'En retard ⚠️', value: overdue.length, color: overdue.length > 0 ? 'bg-danger-50 border-danger-300 text-danger-700 dark:bg-danger-500/15 dark:text-danger-400' : 'bg-gray-50 border-gray-200 text-gray-500 dark:bg-white/[0.03] dark:border-gray-800' },
                ].map(({ label, value, color }) => (
                    <div key={label} className={`rounded-xl border p-5 ${color}`}>
                        <div className="text-2xl font-bold">{value}</div>
                        <div className="text-sm mt-1">{label}</div>
                    </div>
                ))}
            </div>

            {/* Alerte : contrôles en retard */}
            {overdue.length > 0 && (
                <div className="card border-l-4 border-danger-500">
                    <h2 className="card-title mb-3">
                        <AlertTriangle size={18} className="text-danger-600" />
                        Contrôles en retard ({overdue.length})
                    </h2>
                    <div className="space-y-2">
                        {overdue.map((m: QualificationMaintenance) => (
                            <div key={m.id} className="flex items-center justify-between p-3 rounded-lg bg-danger-50 border border-danger-100 dark:bg-danger-500/15">
                                <div>
                                    <div className="text-sm font-medium text-gray-900 dark:text-white">
                                        {m.agent_detail?.first_name} {m.agent_detail?.last_name}
                                        <span className="ml-2 text-xs text-gray-500">({m.agent_detail?.matricule})</span>
                                    </div>
                                    <div className="text-xs text-danger-600 mt-0.5">
                                        Échéance dépassée : {new Date(m.due_date).toLocaleDateString('fr-FR')}
                                        ({Math.abs(getDaysUntil(m.due_date))} jours de retard)
                                    </div>
                                </div>
                                <button
                                    onClick={() => { setFinalizeId(m.id); setScore(''); setNotes('') }}
                                    className="btn btn-danger btn-sm"
                                >
                                    Saisir le score
                                </button>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Modal finalisation */}
            {finalizeId !== null && (
                <Modal
                    titre="Saisir le résultat"
                    description="Score ≥ 70 → Réussi · Score < 70 → Échoué (agent suspendu)"
                    onClose={() => setFinalizeId(null)}
                >
                    <label className="form-label">Score (/100)</label>
                    <input
                        type="number" min="0" max="100"
                        className="form-control mb-3"
                        placeholder="Ex: 78"
                        value={score}
                        onChange={e => setScore(e.target.value)}
                    />
                    <label className="form-label">Notes (optionnel)</label>
                    <textarea
                        className="form-control min-h-[80px]"
                        placeholder="Observations..."
                        value={notes}
                        onChange={e => setNotes(e.target.value)}
                    />

                    {score && Number(score) < 70 && (
                        <div className="mt-2 p-2 bg-danger-50 border border-danger-200 rounded-lg text-danger-700 text-xs flex items-center gap-2 dark:bg-danger-500/15 dark:text-danger-400 dark:border-danger-500/30">
                            <AlertTriangle size={14} />
                            Score insuffisant — l'agent passera en statut SUSPENDU
                        </div>
                    )}
                    {score && Number(score) >= 70 && (
                        <div className="mt-2 p-2 bg-success-50 border border-success-200 rounded-lg text-success-700 text-xs flex items-center gap-2 dark:bg-success-500/15 dark:text-success-400 dark:border-success-500/30">
                            <CheckCircle size={14} />
                            Score suffisant — qualification maintenue
                        </div>
                    )}

                    <div className="flex gap-3 mt-4 justify-end">
                        <button
                            onClick={() => setFinalizeId(null)}
                            className="px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg dark:text-gray-200 dark:hover:bg-white/10"
                        >
                            Annuler
                        </button>
                        <button
                            onClick={() => finalizeId && finalizeMut.mutate({
                                id: finalizeId,
                                score: Number(score),
                                notes,
                            })}
                            disabled={!score || finalizeMut.isPending}
                            title={score
                                ? 'Enregistrer le résultat du contrôle'
                                : 'Saisir le score obtenu (0 à 100) avant d’enregistrer.'}
                            className="btn btn-success"
                        >
                            Enregistrer
                        </button>
                    </div>
                </Modal>
            )}

            {/* Tableau complet */}
            <div className="card p-0 overflow-hidden">
                <div className="px-5 py-4 border-b border-gray-100 dark:border-gray-800">
                    <h2 className="card-title">Tous les contrôles de qualification</h2>
                </div>
                {isLoading ? (
                    <div className="flex items-center justify-center h-40">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-success-600" />
                    </div>
                ) : maintenances.length === 0 ? (
                    <div className="text-center py-12 text-gray-400">
                        <ShieldCheck size={40} className="mx-auto mb-2 opacity-30" />
                        <p>Aucun contrôle de maintien planifié</p>
                    </div>
                ) : (
                    <table className="table-admin">
                        <thead>
                            <tr>
                                {['Agent', 'Échéance', 'Jours restants', 'Score', 'Statut', 'Actions'].map(h => (
                                    <th key={h}>{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {maintenances.map((m: QualificationMaintenance) => {
                                const daysLeft = getDaysUntil(m.due_date)
                                const st = m.maintenance_status as string
                                const isPending = st === 'PENDING'
                                return (
                                    <tr key={m.id}>
                                        <td>
                                            <div className="font-medium text-gray-900 dark:text-white">
                                                {m.agent_detail?.first_name} {m.agent_detail?.last_name}
                                            </div>
                                            <div className="text-xs text-gray-500">{m.agent_detail?.matricule}</div>
                                        </td>
                                        <td className="text-gray-600 dark:text-gray-300">
                                            {new Date(m.due_date).toLocaleDateString('fr-FR')}
                                        </td>
                                        <td>
                                            {isPending ? (
                                                <span className={`font-semibold ${daysLeft < 0 ? 'text-danger-600' : daysLeft < 30 ? 'text-warning-500' : 'text-gray-600'}`}>
                                                    {daysLeft < 0 ? `${Math.abs(daysLeft)}j retard` : `${daysLeft}j`}
                                                </span>
                                            ) : '—'}
                                        </td>
                                        <td>
                                            {m.score != null
                                                ? <span className={`font-bold ${Number(m.score) >= 70 ? 'text-success-600' : 'text-danger-600'}`}>{m.score}/100</span>
                                                : <span className="text-gray-300">—</span>
                                            }
                                        </td>
                                        <td>
                                            <span className={`badge flex items-center gap-1 w-fit ${STATUS_COLORS[st] ?? 'bg-gray-100 text-gray-600 dark:bg-white/5'}`}>
                                                {STATUS_ICONS[st]}
                                                {STATUS_LABELS[st] ?? st}
                                            </span>
                                        </td>
                                        <td>
                                            {isPending && (
                                                <div className="flex items-center gap-2">
                                                    <button
                                                        onClick={() => { setFinalizeId(m.id); setScore(''); setNotes('') }}
                                                        className="btn btn-soft-success btn-sm"
                                                    >
                                                        Saisir score
                                                    </button>
                                                    <button
                                                        onClick={() => waiveMut.mutate(m.id)}
                                                        disabled={waiveMut.isPending}
                                                        title={waiveMut.isPending
                                                            ? 'Dispense en cours…'
                                                            : 'Dispenser l’agent de ce contrôle'}
                                                        className="text-xs px-2 py-1 bg-gray-100 text-gray-600 hover:bg-gray-200 rounded-lg dark:text-gray-300 dark:bg-white/5 dark:hover:bg-white/15"
                                                    >
                                                        Dispenser
                                                    </button>
                                                </div>
                                            )}
                                        </td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    )
}
