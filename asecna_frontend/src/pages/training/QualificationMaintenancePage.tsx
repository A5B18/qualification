import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { trainingApi } from '../../api'
import { ShieldCheck, AlertTriangle, Clock, CheckCircle, XCircle, MinusCircle } from 'lucide-react'
import { useState } from 'react'
import type { QualificationMaintenance } from '../../types'
import Modal from '../../components/ui/Modal'

const STATUS_LABELS: Record<string, string> = {
    PENDING: 'En attente',
    PASSED: 'Réussi ✓',
    FAILED: 'Échoué',
    WAIVED: 'Dispensé',
}
const STATUS_COLORS: Record<string, string> = {
    PENDING: 'bg-warning-100 text-warning-700',
    PASSED: 'bg-success-100 text-success-700',
    FAILED: 'bg-danger-100 text-danger-700',
    WAIVED: 'bg-gray-100 text-gray-600',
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
            <div>
                <h1 className="content-title">
                    <ShieldCheck size={24} className="text-success-600" /> Maintien de qualification
                </h1>
                <p className="text-gray-500 text-sm mt-1">
                    Contrôle biennal — seuil minimum <strong>70/100</strong>
                </p>
            </div>

            {actionMsg && (
                <div className="p-3 bg-info-50 border border-info-200 rounded-lg text-info-800 text-sm font-medium">
                    {actionMsg}
                </div>
            )}

            {/* KPIs */}
            <div className="grid grid-cols-4 gap-4">
                {[
                    { label: 'Total', value: maintData?.count ?? 0, color: 'bg-gray-50 border-gray-200 text-gray-700' },
                    { label: 'En attente', value: pending.length, color: 'bg-warning-50 border-warning-200 text-warning-700' },
                    { label: 'Réussis', value: passed.length, color: 'bg-success-50 border-success-200 text-success-700' },
                    { label: 'En retard ⚠️', value: overdue.length, color: overdue.length > 0 ? 'bg-danger-50 border-danger-300 text-danger-700' : 'bg-gray-50 border-gray-200 text-gray-500' },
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
                    <h2 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
                        <AlertTriangle size={18} className="text-danger-600" />
                        Contrôles en retard ({overdue.length})
                    </h2>
                    <div className="space-y-2">
                        {overdue.map((m: QualificationMaintenance) => (
                            <div key={m.id} className="flex items-center justify-between p-3 rounded-lg bg-danger-50 border border-danger-100">
                                <div>
                                    <div className="text-sm font-medium text-gray-900">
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
                                    className="text-xs px-3 py-1.5 bg-danger-600 text-white hover:bg-danger-700 rounded-lg"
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
                    <label className="block text-sm font-medium text-gray-700 mb-1">Score (/100)</label>
                    <input
                        type="number" min="0" max="100"
                        className="w-full border border-gray-200 rounded-lg p-2.5 text-sm mb-3 focus:outline-none focus:ring-2 focus:ring-success-500"
                        placeholder="Ex: 78"
                        value={score}
                        onChange={e => setScore(e.target.value)}
                    />
                    <label className="block text-sm font-medium text-gray-700 mb-1">Notes (optionnel)</label>
                    <textarea
                        className="w-full border border-gray-200 rounded-lg p-2.5 text-sm min-h-[80px] focus:outline-none focus:ring-2 focus:ring-success-500"
                        placeholder="Observations..."
                        value={notes}
                        onChange={e => setNotes(e.target.value)}
                    />

                    {score && Number(score) < 70 && (
                        <div className="mt-2 p-2 bg-danger-50 border border-danger-200 rounded-lg text-danger-700 text-xs flex items-center gap-2">
                            <AlertTriangle size={14} />
                            Score insuffisant — l'agent passera en statut SUSPENDU
                        </div>
                    )}
                    {score && Number(score) >= 70 && (
                        <div className="mt-2 p-2 bg-success-50 border border-success-200 rounded-lg text-success-700 text-xs flex items-center gap-2">
                            <CheckCircle size={14} />
                            Score suffisant — qualification maintenue
                        </div>
                    )}

                    <div className="flex gap-3 mt-4 justify-end">
                        <button
                            onClick={() => setFinalizeId(null)}
                            className="px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg"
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
                            className="px-4 py-2 text-sm text-white bg-success-600 hover:bg-success-700 rounded-lg disabled:opacity-40"
                        >
                            Enregistrer
                        </button>
                    </div>
                </Modal>
            )}

            {/* Tableau complet */}
            <div className="card p-0 overflow-hidden">
                <div className="px-5 py-4 border-b border-gray-100">
                    <h2 className="font-semibold text-gray-900">Tous les contrôles de qualification</h2>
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
                    <table className="w-full text-sm">
                        <thead className="bg-gray-50 border-b border-gray-100">
                            <tr>
                                {['Agent', 'Échéance', 'Jours restants', 'Score', 'Statut', 'Actions'].map(h => (
                                    <th key={h} className="text-left px-6 py-3 text-gray-500 font-medium">{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-50">
                            {maintenances.map((m: QualificationMaintenance) => {
                                const daysLeft = getDaysUntil(m.due_date)
                                const st = m.maintenance_status as string
                                const isPending = st === 'PENDING'
                                return (
                                    <tr key={m.id} className="hover:bg-gray-50 transition-colors">
                                        <td className="px-6 py-3.5">
                                            <div className="font-medium text-gray-900">
                                                {m.agent_detail?.first_name} {m.agent_detail?.last_name}
                                            </div>
                                            <div className="text-xs text-gray-500">{m.agent_detail?.matricule}</div>
                                        </td>
                                        <td className="px-6 py-3.5 text-gray-600">
                                            {new Date(m.due_date).toLocaleDateString('fr-FR')}
                                        </td>
                                        <td className="px-6 py-3.5">
                                            {isPending ? (
                                                <span className={`font-semibold ${daysLeft < 0 ? 'text-danger-600' : daysLeft < 30 ? 'text-warning-500' : 'text-gray-600'}`}>
                                                    {daysLeft < 0 ? `${Math.abs(daysLeft)}j retard` : `${daysLeft}j`}
                                                </span>
                                            ) : '—'}
                                        </td>
                                        <td className="px-6 py-3.5">
                                            {m.score != null
                                                ? <span className={`font-bold ${Number(m.score) >= 70 ? 'text-success-600' : 'text-danger-600'}`}>{m.score}/100</span>
                                                : <span className="text-gray-300">—</span>
                                            }
                                        </td>
                                        <td className="px-6 py-3.5">
                                            <span className={`badge flex items-center gap-1 w-fit ${STATUS_COLORS[st] ?? 'bg-gray-100 text-gray-600'}`}>
                                                {STATUS_ICONS[st]}
                                                {STATUS_LABELS[st] ?? st}
                                            </span>
                                        </td>
                                        <td className="px-6 py-3.5">
                                            {isPending && (
                                                <div className="flex items-center gap-2">
                                                    <button
                                                        onClick={() => { setFinalizeId(m.id); setScore(''); setNotes('') }}
                                                        className="text-xs px-2 py-1 bg-success-100 text-success-700 hover:bg-success-200 rounded-lg"
                                                    >
                                                        Saisir score
                                                    </button>
                                                    <button
                                                        onClick={() => waiveMut.mutate(m.id)}
                                                        disabled={waiveMut.isPending}
                                                        title={waiveMut.isPending
                                                            ? 'Dispense en cours…'
                                                            : 'Dispenser l’agent de ce contrôle'}
                                                        className="text-xs px-2 py-1 bg-gray-100 text-gray-600 hover:bg-gray-200 rounded-lg"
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
