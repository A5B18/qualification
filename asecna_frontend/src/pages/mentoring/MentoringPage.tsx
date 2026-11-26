import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
    BookOpen, ExternalLink, CheckCircle, XCircle,
    Clock, ThumbsUp, ThumbsDown, Eye, AlertTriangle, Plus,
} from 'lucide-react'
import { agentsApi, mentoringApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import {
    MentoringStatusLabels, MentoringStatusColors,
    type MentoringStatus, type MentoringRecord, type User,
    type User as UserType,
} from '../../types'
import { apiErrorMessage } from '../../api/client'
import { hasAnyRole } from '../../utils/roles'
import { useToast } from '../../components/ui/toastContext'
import Modal, { ModalActions } from '../../components/ui/Modal'
import Button from '../../components/ui/Button'

/** Décision sur une fiche — backend : `IsApproverOrUnitChief`. */
const canApprove = (user: User | null) => hasAnyRole(user, 'UNIT_CHIEF', 'APPROVER')

/** Ouvrir une fiche — backend : `IsMentor` (l'admin passe toujours). */
const canCreate = (user: User | null) => hasAnyRole(user, 'MENTOR')

function fmt(d: string | null | undefined) {
    return d ? new Date(d).toLocaleDateString('fr-FR') : '—'
}

const STATUS_ICONS: Record<MentoringStatus, React.ReactNode> = {
    DRAFT:     <Clock size={12} />,
    SUBMITTED: <AlertTriangle size={12} />,
    APPROVED:  <CheckCircle size={12} />,
    REJECTED:  <XCircle size={12} />,
    COMPLETED: <CheckCircle size={12} />,
}

export default function MentoringPage() {
    const { user } = useAuth()
    const qc = useQueryClient()

    const [filterStatus, setFilterStatus] = useState('ALL')
    const [detailId, setDetailId]         = useState<number | null>(null)
    const [rejectId, setRejectId]         = useState<number | null>(null)
    const [rejectOpinion, setRejectOpinion] = useState('')
    const [showCreate, setShowCreate] = useState(false)
    const [createForm, setCreateForm] = useState({
        agent: '', start_date: '', end_date: '', objectives: '',
    })
    // Les messages passent par la pile partagée (components/ui/Toast) :
    // la confirmation reste visible même quand l'action part du bas de la
    // page, là où l'ancien bandeau en tête de contenu était hors écran.
    const { notify: pushToast } = useToast()
    const notify = (text: string, ok = true) =>
        pushToast(text, ok ? 'success' : 'error')

    // ── Queries ──────────────────────────────────────────────────────────────
    const { data, isLoading } = useQuery({
        queryKey: ['mentorings', filterStatus],
        queryFn: () => mentoringApi.list(
            filterStatus !== 'ALL' ? { mentoring_status: filterStatus } : {}
        ).then(r => r.data),
    })

    const records: MentoringRecord[] = data?.results ?? []

    // Annuaire des agents, chargé seulement quand la fenêtre est ouverte.
    const { data: agentsData } = useQuery({
        queryKey: ['agents-select'],
        queryFn: () => agentsApi.list().then(r => r.data),
        enabled: showCreate,
    })
    const agents: UserType[] = agentsData?.results ?? []

    // Compteurs par statut (sur la totalité, sans filtre)
    const { data: allData } = useQuery({
        queryKey: ['mentorings-counts'],
        queryFn: () => mentoringApi.list().then(r => r.data),
    })
    const all: MentoringRecord[] = allData?.results ?? []
    const counts = (['DRAFT','SUBMITTED','APPROVED','REJECTED','COMPLETED'] as MentoringStatus[])
        .reduce((acc, s) => ({ ...acc, [s]: all.filter(r => r.mentoring_status === s).length }), {} as Record<MentoringStatus, number>)

    const selectedRecord = detailId ? records.find(r => r.id === detailId) ?? all.find(r => r.id === detailId) : null

    // ── Mutations ─────────────────────────────────────────────────────────────
    const approveMut = useMutation({
        mutationFn: ({ id, opinion }: { id: number; opinion: string }) =>
            mentoringApi.approve(id, { unit_chief_opinion: opinion }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['mentorings'] })
            qc.invalidateQueries({ queryKey: ['mentorings-counts'] })
            setDetailId(null)
            notify('Fiche de mentorat approuvée')
        },
        onError: (e: unknown) => notify(apiErrorMessage(e, 'Erreur'), false),
    })

    const rejectMut = useMutation({
        mutationFn: ({ id, opinion }: { id: number; opinion: string }) =>
            mentoringApi.reject(id, { unit_chief_opinion: opinion }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['mentorings'] })
            qc.invalidateQueries({ queryKey: ['mentorings-counts'] })
            setRejectId(null)
            setRejectOpinion('')
            notify('Fiche rejetée — le mentor doit la corriger')
        },
        onError: (e: unknown) => notify(apiErrorMessage(e, 'Erreur'), false),
    })

    const submitMut = useMutation({
        mutationFn: ({ id, data }: { id: number; data: Record<string, unknown> }) =>
            mentoringApi.submit(id, data),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['mentorings'] })
            qc.invalidateQueries({ queryKey: ['mentorings-counts'] })
            setDetailId(null)
            notify('Fiche soumise au chef d\'unité')
        },
        onError: (e: unknown) => notify(apiErrorMessage(e, 'Erreur'), false),
    })

    const pending = all.filter(r => r.mentoring_status === 'SUBMITTED')

    const createMut = useMutation({
        mutationFn: () => mentoringApi.create({
            agent: Number(createForm.agent),
            start_date: createForm.start_date,
            // Une date de fin vide n'est pas une date : le serveur attend null.
            end_date: createForm.end_date || null,
            objectives: createForm.objectives.trim(),
            // `mentor` est imposé côté serveur (utilisateur connecté) et la
            // fiche naît en brouillon : elle ne part au chef d'unité qu'une
            // fois soumise.
        }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['mentorings'] })
            setShowCreate(false)
            setCreateForm({ agent: '', start_date: '', end_date: '', objectives: '' })
            notify('Fiche de mentorat ouverte — elle reste en brouillon.')
        },
        onError: (err) => notify(apiErrorMessage(err, "La fiche n'a pas pu être ouverte."), false),
    })

    return (
        <div className="space-y-6">
            {/* ── En-tête ── */}
            <div className="flex items-start justify-between gap-4 flex-wrap">
                <div>
                    <h1 className="content-title">
                        <BookOpen size={24} className="text-info-600" /> Fiches de Mentorat
                    </h1>
                    <p className="content-subtitle">
                        {allData?.count ?? 0} fiche{(allData?.count ?? 0) > 1 ? 's' : ''} enregistrée{(allData?.count ?? 0) > 1 ? 's' : ''}
                    </p>
                </div>
                {/* Ouvrir une fiche : le point d'entrée existait côté serveur
                    (`POST /mentoring/`, réservé aux mentors) mais aucun écran
                    ne l'appelait — un mentor ne pouvait pas commencer un
                    suivi depuis l'application. */}
                {canCreate(user) && (
                    <button
                        onClick={() => setShowCreate(true)}
                        className="flex items-center gap-2 px-4 py-2 bg-info-600 hover:bg-info-700 text-white rounded-xl text-sm font-medium shadow-sm"
                    >
                        <Plus size={16} aria-hidden="true" /> Ouvrir une fiche
                    </button>
                )}
            </div>

            {/* ── Alerte : fiches en attente d'approbation ── */}
            {canApprove(user) && pending.length > 0 && (
                <div className="card border-l-4 border-warning-400 bg-warning-50 py-3">
                    <p className="text-warning-800 text-sm font-medium flex items-center gap-2">
                        <AlertTriangle size={16} className="text-warning-500" />
                        {pending.length} fiche{pending.length > 1 ? 's' : ''} en attente de votre approbation
                    </p>
                </div>
            )}

            {/* ── KPIs cliquables ── */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {(['DRAFT','SUBMITTED','APPROVED','REJECTED','COMPLETED'] as MentoringStatus[]).map(s => (
                    <button
                        key={s}
                        onClick={() => setFilterStatus(filterStatus === s ? 'ALL' : s)}
                        className={`card text-center py-4 transition-all hover:shadow-md ${
                            filterStatus === s ? 'ring-2 ring-info-400 ring-offset-1' : ''
                        }`}
                    >
                        <div className="text-2xl font-bold text-gray-900">{counts[s] ?? 0}</div>
                        <span className={`badge mt-1.5 flex items-center justify-center gap-1 ${MentoringStatusColors[s]}`}>
                            {STATUS_ICONS[s]}{MentoringStatusLabels[s]}
                        </span>
                    </button>
                ))}
            </div>

            {/* ── Filtre actif ── */}
            {filterStatus !== 'ALL' && (
                <div className="flex items-center gap-2">
                    <span className="text-sm text-gray-500">Filtre :</span>
                    <span className={`badge flex items-center gap-1 ${MentoringStatusColors[filterStatus as MentoringStatus]}`}>
                        {MentoringStatusLabels[filterStatus as MentoringStatus]}
                    </span>
                    <button onClick={() => setFilterStatus('ALL')} className="text-xs text-gray-400 hover:text-gray-600 underline ml-1">
                        Effacer
                    </button>
                </div>
            )}

            {/* ── Tableau ── */}
            <div className="card p-0 overflow-hidden">
                {isLoading ? (
                    <div className="flex items-center justify-center h-40">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-info-600" />
                    </div>
                ) : records.length === 0 ? (
                    <div className="text-center py-14 text-gray-400">
                        <BookOpen size={40} className="mx-auto mb-2 opacity-25" />
                        <p className="text-sm">Aucune fiche de mentorat{filterStatus !== 'ALL' ? ' avec ce statut' : ''}</p>
                    </div>
                ) : (
                    <table className="w-full text-sm">
                        <thead className="bg-gray-50 border-b border-gray-100">
                            <tr>
                                {['Agent mentoré','Mentor','Début','Fin','Objectifs','Statut','Actions'].map(h => (
                                    <th key={h} className="text-left px-5 py-3 text-gray-500 font-medium text-xs uppercase tracking-wider">
                                        {h}
                                    </th>
                                ))}
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-50">
                            {records.map((r: MentoringRecord) => {
                                const st = r.mentoring_status as MentoringStatus
                                const isPending = st === 'SUBMITTED'
                                return (
                                    <tr key={r.id} className={`hover:bg-gray-50 transition-colors ${isPending && canApprove(user) ? 'bg-warning-50/30' : ''}`}>
                                        {/* Agent */}
                                        <td className="px-5 py-3.5">
                                            <Link to={`/agents/${r.agent}`} className="flex items-center gap-1 font-medium text-info-700 hover:underline">
                                                {r.agent_detail?.first_name} {r.agent_detail?.last_name}
                                                <ExternalLink size={11} />
                                            </Link>
                                            <div className="text-xs text-gray-400">{r.agent_detail?.matricule ?? `#${r.agent}`}</div>
                                        </td>

                                        {/* Mentor */}
                                        <td className="px-5 py-3.5 text-gray-600">
                                            {r.mentor_detail
                                                ? <Link to={`/agents/${r.mentor}`} className="hover:underline text-gray-700">
                                                    {r.mentor_detail.first_name} {r.mentor_detail.last_name}
                                                  </Link>
                                                : <span className="text-gray-300">—</span>}
                                        </td>

                                        {/* Dates */}
                                        <td className="px-5 py-3.5 text-gray-500">{fmt(r.start_date)}</td>
                                        <td className="px-5 py-3.5 text-gray-500">{fmt(r.end_date)}</td>

                                        {/* Objectifs */}
                                        <td className="px-5 py-3.5 text-gray-500 max-w-[200px]">
                                            <p className="truncate" title={r.objectives}>{r.objectives || '—'}</p>
                                        </td>

                                        {/* Statut */}
                                        <td className="px-5 py-3.5">
                                            <span className={`badge flex items-center gap-1 w-fit ${MentoringStatusColors[st]}`}>
                                                {STATUS_ICONS[st]}{MentoringStatusLabels[st]}
                                            </span>
                                        </td>

                                        {/* Actions */}
                                        <td className="px-5 py-3.5">
                                            <div className="flex items-center gap-2">
                                                <button
                                                    onClick={() => setDetailId(r.id)}
                                                    className="p-1.5 rounded-lg hover:bg-info-50 text-info-400 hover:text-info-600 transition-colors"
                                                    title="Voir détails"
                                                >
                                                    <Eye size={15} />
                                                </button>
                                                {isPending && canApprove(user) && (
                                                    <>
                                                        <button
                                                            onClick={() => approveMut.mutate({ id: r.id, opinion: '' })}
                                                            disabled={approveMut.isPending}
                                                            className="p-1.5 rounded-lg hover:bg-success-50 text-success-400 hover:text-success-600 transition-colors"
                                                            title={approveMut.isPending
                                                                ? 'Approbation en cours…'
                                                                : 'Approuver la fiche de mentorat'}
                                                        >
                                                            <ThumbsUp size={15} />
                                                        </button>
                                                        <button
                                                            onClick={() => { setRejectId(r.id); setRejectOpinion('') }}
                                                            className="p-1.5 rounded-lg hover:bg-danger-50 text-danger-400 hover:text-danger-500 transition-colors"
                                                            title="Rejeter"
                                                        >
                                                            <ThumbsDown size={15} />
                                                        </button>
                                                    </>
                                                )}
                                            </div>
                                        </td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                )}
            </div>

            {/* ── Fenêtre : ouvrir une fiche ── */}
            {showCreate && (
                <Modal
                    titre="Ouvrir une fiche de mentorat"
                    description="La fiche naît en brouillon ; elle part au chef d'unité une fois soumise."
                    onClose={() => setShowCreate(false)}
                >
                    <form
                        onSubmit={(e) => { e.preventDefault(); createMut.mutate() }}
                        className="space-y-4"
                    >
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">
                                Agent suivi *
                            </label>
                            <select
                                required
                                value={createForm.agent}
                                onChange={(e) => setCreateForm(f => ({ ...f, agent: e.target.value }))}
                                className="w-full border border-gray-200 rounded-xl p-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-info-500"
                            >
                                <option value="">— Choisir un agent —</option>
                                {agents.map((a) => (
                                    <option key={a.id} value={a.id}>
                                        {a.matricule} — {a.full_name}
                                    </option>
                                ))}
                            </select>
                        </div>
                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">Début *</label>
                                <input
                                    required type="date"
                                    value={createForm.start_date}
                                    onChange={(e) => setCreateForm(f => ({ ...f, start_date: e.target.value }))}
                                    className="w-full border border-gray-200 rounded-xl p-2.5 text-sm"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">
                                    Fin (facultatif)
                                </label>
                                <input
                                    type="date"
                                    value={createForm.end_date}
                                    onChange={(e) => setCreateForm(f => ({ ...f, end_date: e.target.value }))}
                                    className="w-full border border-gray-200 rounded-xl p-2.5 text-sm"
                                />
                            </div>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">
                                Objectifs du mentorat *
                            </label>
                            <textarea
                                required rows={3}
                                value={createForm.objectives}
                                onChange={(e) => setCreateForm(f => ({ ...f, objectives: e.target.value }))}
                                placeholder="Ce que l'agent doit maîtriser au terme du suivi…"
                                className="w-full border border-gray-200 rounded-xl p-2.5 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-info-500"
                            />
                        </div>
                        <ModalActions>
                            <button
                                type="button"
                                onClick={() => setShowCreate(false)}
                                className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl"
                            >
                                Annuler
                            </button>
                            <Button
                                type="submit"
                                variant="info"
                                loading={createMut.isPending}
                                loadingLabel="Ouverture…"
                                disabled={!createForm.agent || !createForm.start_date}
                                disabledReason="Choisir l'agent suivi et la date de début."
                            >
                                Ouvrir la fiche
                            </Button>
                        </ModalActions>
                    </form>
                </Modal>
            )}

            {/* ── Modal : Détail fiche ── */}
            {detailId !== null && selectedRecord && (
                <Modal
                    titre="Fiche de mentorat"
                    description={`${selectedRecord.agent_detail?.matricule ?? ''} — ${selectedRecord.agent_detail?.first_name ?? ''} ${selectedRecord.agent_detail?.last_name ?? ''}`}
                    onClose={() => setDetailId(null)}
                    taille="lg"
                >
                    {/* Statut */}
                                    <div className="mb-4">
                                        <span className={`badge ${MentoringStatusColors[selectedRecord.mentoring_status]}`}>
                                            {MentoringStatusLabels[selectedRecord.mentoring_status]}
                                        </span>
                                    </div>

                                    {/* Info grid */}
                                    <div className="grid grid-cols-2 gap-4 mb-5 text-sm">
                                        <div>
                                            <p className="text-gray-400 text-xs mb-0.5">Mentor</p>
                                            <p className="font-medium text-gray-900">
                                                {selectedRecord.mentor_detail?.first_name} {selectedRecord.mentor_detail?.last_name}
                                            </p>
                                        </div>
                                        <div>
                                            <p className="text-gray-400 text-xs mb-0.5">Chef d'unité</p>
                                            <p className="font-medium text-gray-900">
                                                {selectedRecord.unit_chief_detail?.full_name ?? '—'}
                                            </p>
                                        </div>
                                        <div>
                                            <p className="text-gray-400 text-xs mb-0.5">Début</p>
                                            <p className="font-medium text-gray-900">{fmt(selectedRecord.start_date)}</p>
                                        </div>
                                        <div>
                                            <p className="text-gray-400 text-xs mb-0.5">Fin</p>
                                            <p className="font-medium text-gray-900">{fmt(selectedRecord.end_date)}</p>
                                        </div>
                                    </div>

                                    {/* Sections texte */}
                                    {[
                                        { label: 'Objectifs', value: selectedRecord.objectives },
                                        { label: 'Observations du mentor', value: selectedRecord.mentor_observations },
                                        { label: 'Avis final du mentor', value: selectedRecord.mentor_opinion },
                                        { label: "Avis du chef d'unité", value: selectedRecord.unit_chief_opinion },
                                    ].map(({ label, value }) => value ? (
                                        <div key={label} className="mb-4">
                                            <p className="text-xs text-gray-400 font-medium mb-1">{label}</p>
                                            <div className="bg-gray-50 rounded-xl p-3 text-sm text-gray-700 whitespace-pre-wrap">{value}</div>
                                        </div>
                                    ) : null)}

                                    {/* Actions pour chef d'unité */}
                                    {selectedRecord.mentoring_status === 'SUBMITTED' && canApprove(user) && (
                                        <div className="flex gap-3 mt-5 pt-4 border-t border-gray-100">
                                            <button
                                                onClick={() => approveMut.mutate({ id: selectedRecord.id, opinion: '' })}
                                                disabled={approveMut.isPending}
                                                title={approveMut.isPending
                                                    ? 'Approbation en cours…'
                                                    : 'Approuver la fiche de mentorat'}
                                                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-success-600 hover:bg-success-700 rounded-xl transition-colors disabled:opacity-50"
                                            >
                                                <ThumbsUp size={15} /> Approuver
                                            </button>
                                            <button
                                                onClick={() => { setRejectId(selectedRecord.id); setDetailId(null); setRejectOpinion('') }}
                                                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-danger-500 hover:bg-danger-600 rounded-xl transition-colors"
                                            >
                                                <ThumbsDown size={15} /> Rejeter
                                            </button>
                                        </div>
                                    )}

                                    {/* Action soumettre (mentor / draft) */}
                                    {selectedRecord.mentoring_status === 'DRAFT' && (
                                        <div className="mt-5 pt-4 border-t border-gray-100">
                                            <button
                                                onClick={() => submitMut.mutate({ id: selectedRecord.id, data: {} })}
                                                disabled={submitMut.isPending}
                                                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-info-600 hover:bg-info-700 rounded-xl transition-colors disabled:opacity-50"
                                            >
                                                {submitMut.isPending ? 'Soumission…' : 'Soumettre au chef d\'unité'}
                                            </button>
                                        </div>
                                    )}
                </Modal>
            )}

            {/* ── Modal : Rejeter ── */}
            {rejectId !== null && (
                <Modal
                    titre="Motif de rejet"
                    onClose={() => setRejectId(null)}
                >
                    <textarea
                        className="w-full border border-gray-200 rounded-xl p-3 text-sm min-h-[100px] resize-none focus:outline-none focus:ring-2 focus:ring-danger-400"
                        placeholder="Expliquer pourquoi la fiche est rejetée (obligatoire)..."
                        value={rejectOpinion}
                        onChange={e => setRejectOpinion(e.target.value)}
                    />
                    <div className="flex gap-3 mt-4 justify-end">
                        <button onClick={() => setRejectId(null)} className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl">
                            Annuler
                        </button>
                        <button
                            onClick={() => rejectId && rejectMut.mutate({ id: rejectId, opinion: rejectOpinion })}
                            disabled={!rejectOpinion.trim() || rejectMut.isPending}
                            title={rejectOpinion.trim()
                                ? 'Confirmer le rejet'
                                : 'Le motif est obligatoire : il est transmis au mentor.'}
                            className="px-4 py-2 text-sm text-white bg-danger-600 hover:bg-danger-700 rounded-xl disabled:opacity-40 transition-colors"
                        >
                            {rejectMut.isPending ? 'Rejet…' : 'Confirmer le rejet'}
                        </button>
                    </div>
                </Modal>
            )}
        </div>
    )
}
