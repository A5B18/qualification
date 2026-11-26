/**
 * Registre d'approbation — tout ce qui attend une décision, au même endroit.
 *
 * Le module `workflows` existait côté serveur sans jamais être alimenté ni
 * affiché : le tableau de bord de l'approbateur annonçait « N workflows en
 * attente » sans pouvoir en nommer un seul, et les trois modules décisionnaires
 * (rapports, mentorats, corrections d'examen) vivaient chacun dans leur écran.
 *
 * Cette page lit le registre désormais alimenté par
 * `apps.workflows.services` : un rapport, une fiche de mentorat et une
 * correction d'examen y apparaissent dans la même liste, chacun avec l'agent
 * concerné et un lien vers son écran d'origine.
 *
 * La décision est prise dans le module d'origine, pas ici : c'est lui qui porte
 * la règle métier (un rapport approuvé enregistre un avis, une correction
 * approuvée rend le score officiel). Le registre sert à voir et à retracer.
 */

import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
    GitPullRequestArrow, FileText, BookOpen, Award, Lock,
    ChevronRight, Clock, CheckCircle2, XCircle, AlertTriangle,
} from 'lucide-react'

import { workflowsApi } from '../../api'
import { apiErrorMessage } from '../../api/client'
import Modal, { ModalActions } from '../../components/ui/Modal'
import { useToast } from '../../components/ui/toastContext'
import { useAuth } from '../../store/authContextValue'
import {
    WorkflowStatusLabels, WorkflowStatusColors,
    type ApprovalWorkflow, type WorkflowStatus, type User,
} from '../../types'
import { formatDate } from '../../utils/dates'
import { hasAnyRole } from '../../utils/roles'

/** Seuls les décideurs consultent l'ensemble du registre. */
const canDecide = (user: User | null) => hasAnyRole(user, 'APPROVER', 'UNIT_CHIEF')

const MODULE_ICONS: Record<string, typeof FileText> = {
    report: FileText,
    mentoringrecord: BookOpen,
    examsession: Award,
}

const FILTERS: { key: string; label: string }[] = [
    { key: 'SUBMITTED', label: 'En attente' },
    { key: 'APPROVED', label: 'Approuvés' },
    { key: 'REJECTED', label: 'Rejetés' },
    { key: '', label: 'Tout' },
]

const MODULES: { key: string; label: string }[] = [
    { key: '', label: 'Tous les modules' },
    { key: 'report', label: 'Rapports' },
    { key: 'mentoringrecord', label: 'Fiches de mentorat' },
    { key: 'examsession', label: "Corrections d'examen" },
]

function WorkflowRow({ entry, decider, onApprove, onReject, enCours }: {
    entry: ApprovalWorkflow
    decider: boolean
    onApprove: (entry: ApprovalWorkflow) => void
    onReject: (entry: ApprovalWorkflow) => void
    enCours: boolean
}) {
    const Icon = MODULE_ICONS[entry.module ?? ''] ?? GitPullRequestArrow
    const status = entry.workflow_status as WorkflowStatus
    const target = entry.target

    // L'objet d'origine a pu être supprimé : la trace, elle, subsiste.
    const navigable = target && !target.deleted && target.route

    const decidedBy = entry.approver_name ?? entry.unit_chief_name
    const comment = entry.approver_comment || entry.unit_chief_comment

    const body = (
        <div className="flex items-start justify-between gap-4">
            <div className="flex items-start gap-3 min-w-0">
                <span className="mt-0.5 p-2 rounded-lg bg-gray-50 text-gray-500 shrink-0">
                    <Icon size={16} />
                </span>
                <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-sm font-medium text-gray-900">
                            {target?.label ?? `Objet #${entry.object_id}`}
                        </span>
                        <span className="badge bg-gray-100 text-gray-600 text-xs">
                            {entry.module_label ?? '—'}
                        </span>
                        {target?.deleted && (
                            <span className="badge bg-danger-50 text-danger-600 text-xs flex items-center gap-1">
                                <AlertTriangle size={10} /> objet supprimé
                            </span>
                        )}
                    </div>

                    <p className="text-xs text-gray-500 mt-1">
                        {target?.agent
                            ? <>Agent : {target.agent.full_name} ({target.agent.matricule})</>
                            : <>Aucun agent rattaché</>}
                    </p>

                    <p className="text-xs text-gray-400 mt-1 flex items-center gap-3 flex-wrap">
                        {entry.submitted_by_name && (
                            <span className="flex items-center gap-1">
                                <Clock size={11} />
                                Soumis par {entry.submitted_by_name}
                                {entry.submitted_at && ` le ${formatDate(entry.submitted_at)}`}
                            </span>
                        )}
                        {status === 'APPROVED' && decidedBy && (
                            <span className="flex items-center gap-1 text-success-600">
                                <CheckCircle2 size={11} />
                                Approuvé par {decidedBy}
                                {entry.approved_at && ` le ${formatDate(entry.approved_at)}`}
                            </span>
                        )}
                        {status === 'REJECTED' && decidedBy && (
                            <span className="flex items-center gap-1 text-danger-600">
                                <XCircle size={11} />
                                Rejeté par {decidedBy}
                                {entry.rejected_at && ` le ${formatDate(entry.rejected_at)}`}
                            </span>
                        )}
                    </p>

                    {comment && (
                        <p className="text-xs text-gray-600 mt-1.5 italic">« {comment} »</p>
                    )}
                </div>
            </div>

            <div className="flex items-center gap-2 shrink-0">
                <span className={`badge text-xs ${WorkflowStatusColors[status]}`}>
                    {WorkflowStatusLabels[status]}
                </span>
                {navigable && <ChevronRight size={15} className="text-gray-300" />}
            </div>
        </div>
    )

    // La décision se prend ici, sur la ligne : le registre rassemble ce qui
    // attend un arbitrage, et renvoyer l'approbateur vers chaque module pour
    // cliquer lui faisait perdre cette vue d'ensemble. Les deux boutons de
    // l'API (`/workflows/{id}/approve|reject`) existaient déjà côté serveur et
    // n'étaient appelés par aucun écran.
    const decidable = decider && status === 'SUBMITTED'

    const actions = decidable && (
        <div className="flex items-center gap-2 px-4 py-2 border-t border-gray-100 bg-gray-50/60">
            <button
                onClick={() => onApprove(entry)}
                disabled={enCours}
                title={enCours ? 'Décision en cours…' : 'Approuver cette soumission'}
                className="text-xs flex items-center gap-1 px-2.5 py-1.5 bg-success-100 text-success-700 hover:bg-success-200 rounded-lg disabled:opacity-40"
            >
                <CheckCircle2 size={12} aria-hidden="true" /> Approuver
            </button>
            <button
                onClick={() => onReject(entry)}
                disabled={enCours}
                title={enCours ? 'Décision en cours…' : 'Rejeter avec un motif'}
                className="text-xs flex items-center gap-1 px-2.5 py-1.5 bg-danger-100 text-danger-700 hover:bg-danger-200 rounded-lg disabled:opacity-40"
            >
                <XCircle size={12} aria-hidden="true" /> Rejeter
            </button>
            {navigable && (
                <Link
                    to={target.route as string}
                    className="text-xs ml-auto text-asecna-700 hover:underline"
                >
                    Ouvrir la pièce
                </Link>
            )}
        </div>
    )

    return (
        <div className="card p-0 overflow-hidden">
            {navigable ? (
                <Link
                    to={target.route as string}
                    className="block py-4 px-4 hover:bg-gray-50 transition-colors"
                    title="Ouvrir la pièce soumise"
                >
                    {body}
                </Link>
            ) : (
                <div className="py-4 px-4">{body}</div>
            )}
            {actions}
        </div>
    )
}

export default function WorkflowsPage() {
    const { user } = useAuth()
    const qc = useQueryClient()
    const { notify, notifyError } = useToast()
    const [statusFilter, setStatusFilter] = useState('SUBMITTED')
    const [moduleFilter, setModuleFilter] = useState('')
    const [rejet, setRejet] = useState<ApprovalWorkflow | null>(null)
    const [motif, setMotif] = useState('')

    const decider = canDecide(user)

    const { data, isLoading } = useQuery<{ count: number; results: ApprovalWorkflow[] }>({
        queryKey: ['workflows', statusFilter, moduleFilter],
        queryFn: () => workflowsApi.list({
            ...(statusFilter ? { workflow_status: statusFilter } : {}),
            ...(moduleFilter ? { module: moduleFilter } : {}),
        }).then(r => r.data),
        placeholderData: (previous) => previous,
    })

    /** Le registre et la cloche de l'en-tête lisent la même source. */
    const rafraichir = () => {
        qc.invalidateQueries({ queryKey: ['workflows'] })
        qc.invalidateQueries({ queryKey: ['workflows-pending-count'] })
    }

    const approuverMut = useMutation({
        mutationFn: (entry: ApprovalWorkflow) => workflowsApi.approve(entry.id),
        onSuccess: (_res, entry) => {
            rafraichir()
            notify(`${entry.module_label ?? 'Soumission'} approuvée`)
        },
        onError: (err) => notifyError(apiErrorMessage(err, "L'approbation a échoué.")),
    })

    const rejeterMut = useMutation({
        // Le motif est obligatoire côté serveur : il part dans
        // `approver_comment`, et c'est lui que l'auteur lira.
        mutationFn: ({ entry, raison }: { entry: ApprovalWorkflow; raison: string }) =>
            workflowsApi.reject(entry.id, { approver_comment: raison }),
        onSuccess: (_res, { entry }) => {
            rafraichir()
            setRejet(null)
            setMotif('')
            notify(`${entry.module_label ?? 'Soumission'} rejetée`, 'info')
        },
        onError: (err) => notifyError(apiErrorMessage(err, 'Le rejet a échoué.')),
    })

    const entries = data?.results ?? []

    const counts = useMemo(() => ({
        total: data?.count ?? 0,
    }), [data])

    return (
        <div className="space-y-5">
            <div>
                <h1 className="content-title">
                    <GitPullRequestArrow size={22} className="text-asecna-600" />
                    Registre d'approbation
                </h1>
                <p className="content-subtitle">
                    {decider
                        ? "Rapports, fiches de mentorat et corrections d'examen soumis à décision."
                        : 'Vos soumissions et leur suite.'}
                </p>
            </div>

            {!decider && (
                <div className="card flex items-start gap-2 text-sm text-gray-500">
                    <Lock size={15} className="mt-0.5 shrink-0 text-gray-400" />
                    <span>
                        Vous ne voyez ici que ce que vous avez soumis. La vue complète est
                        réservée aux chefs d'unité, approbateurs et administrateurs.
                    </span>
                </div>
            )}

            <div className="card p-4 space-y-3">
                <div className="flex gap-1 bg-gray-100 p-1 rounded-xl w-fit">
                    {FILTERS.map(({ key, label }) => (
                        <button
                            key={key || 'all'}
                            onClick={() => setStatusFilter(key)}
                            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${statusFilter === key ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}
                        >
                            {label}
                        </button>
                    ))}
                </div>
                <select
                    value={moduleFilter}
                    onChange={(e) => setModuleFilter(e.target.value)}
                    className="px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-asecna-500"
                >
                    {MODULES.map(({ key, label }) => (
                        <option key={key || 'all'} value={key}>{label}</option>
                    ))}
                </select>
            </div>

            {isLoading ? (
                <div className="flex items-center justify-center h-40">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-asecna-600" />
                </div>
            ) : entries.length === 0 ? (
                <div className="card text-center py-12 text-gray-400">
                    <GitPullRequestArrow size={40} className="mx-auto mb-2 opacity-30" />
                    <p className="text-sm">
                        {statusFilter === 'SUBMITTED'
                            ? 'Rien n’attend de décision.'
                            : 'Aucune entrée pour ce filtre.'}
                    </p>
                </div>
            ) : (
                <>
                    <p className="text-sm text-gray-500">
                        {counts.total} entrée{counts.total > 1 ? 's' : ''}
                    </p>
                    <div className="space-y-2">
                        {entries.map(entry => (
                            <WorkflowRow
                                key={entry.id}
                                entry={entry}
                                decider={decider}
                                onApprove={approuverMut.mutate}
                                onReject={setRejet}
                                enCours={approuverMut.isPending || rejeterMut.isPending}
                            />
                        ))}
                    </div>
                </>
            )}

            {/* Rejeter demande un motif : c'est lui que lira l'auteur de la
                soumission, et le serveur le refuse vide. */}
            {rejet && (
                <Modal
                    titre={`Rejeter : ${rejet.target?.label ?? `objet #${rejet.object_id}`}`}
                    description={`${rejet.module_label ?? ''} · le motif est transmis à ${rejet.submitted_by_name ?? "l'auteur"}.`}
                    onClose={() => { setRejet(null); setMotif('') }}
                >
                    <textarea
                        value={motif}
                        onChange={(e) => setMotif(e.target.value)}
                        rows={3}
                        placeholder="Motif du rejet (obligatoire)…"
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm resize-none focus:outline-none focus:ring-2 focus:ring-danger-500"
                    />
                    <ModalActions>
                        <button
                            onClick={() => { setRejet(null); setMotif('') }}
                            className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl"
                        >
                            Annuler
                        </button>
                        <button
                            onClick={() => rejeterMut.mutate({ entry: rejet, raison: motif.trim() })}
                            disabled={motif.trim().length === 0 || rejeterMut.isPending}
                            title={motif.trim()
                                ? 'Confirmer le rejet'
                                : "Le motif est obligatoire : il est transmis à l'auteur."}
                            className="px-4 py-2 text-sm text-white bg-danger-600 hover:bg-danger-700 rounded-xl disabled:opacity-40"
                        >
                            Confirmer le rejet
                        </button>
                    </ModalActions>
                </Modal>
            )}
        </div>
    )
}
