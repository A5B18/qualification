/**
 * Carnet ARCEP d'un agent — la pièce elle-même.
 *
 * L'écran « Carnets ARCEP » dépliait le carnet dans la liste : on ne voyait
 * jamais le document, seulement un accordéon, et il n'y avait rien à emporter.
 * Un carnet ARCEP est pourtant une pièce opposable, qui se lit d'un bloc,
 * s'imprime et s'archive.
 *
 * Cette page est donc le carnet : on y arrive en cliquant sur une ligne de la
 * liste, elle s'imprime (ou s'enregistre en PDF) telle qu'elle s'affiche, et
 * son relevé s'exporte en CSV pour un contrôle en tableur.
 *
 * L'ossature vient de `DocumentOfficiel` ; cette page ne décrit que le
 * contenu propre au carnet : qualifications, échéances, relevé, visas.
 */

import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
    ArrowLeft, BookMarked, CheckCircle, Clock, FileSpreadsheet,
    Hourglass, PenLine,
} from 'lucide-react'

import { arcepApi } from '../../api'
import DocumentOfficiel from '../../components/ui/DocumentOfficiel'
import {
    QualificationsPanel, SectionTitle,
} from '../../components/ARCEPBookSections'
import { useToast } from '../../components/ui/toastContext'
import { useAuth } from '../../store/authContextValue'
import type { ARCEPBook, ARCEPEntry, ARCEPSignature } from '../../types'
import { formatDate } from '../../utils/dates'
import { telechargerFichier } from '../../utils/download'
import { hasRole } from '../../utils/roles'

export default function ARCEPBookPage() {
    const { id } = useParams<{ id: string }>()
    const bookId = Number(id)
    const navigate = useNavigate()
    const { user } = useAuth()
    const { notify, notifyError } = useToast()
    const [exportEnCours, setExportEnCours] = useState(false)

    const { data: book, isLoading, isError } = useQuery<ARCEPBook>({
        queryKey: ['arcep-book', bookId],
        queryFn: () => arcepApi.book(bookId).then(r => r.data),
        enabled: Number.isFinite(bookId),
    })

    const { data: entriesData } = useQuery({
        queryKey: ['arcep-entries', bookId],
        queryFn: () => arcepApi.entries(bookId).then(r => r.data),
        enabled: Number.isFinite(bookId),
    })

    // Les visas : un carnet sans ses signatures ne prouve rien.
    const { data: signaturesData } = useQuery({
        queryKey: ['arcep-signatures', bookId],
        queryFn: () => arcepApi.signatures(bookId).then(r => r.data),
        enabled: Number.isFinite(bookId),
    })

    const entries: ARCEPEntry[] = entriesData?.results ?? []
    const signatures: ARCEPSignature[] = signaturesData?.results ?? []
    const identity = book?.agent_identity ?? null

    const exporter = async () => {
        setExportEnCours(true)
        const erreur = await telechargerFichier(
            () => arcepApi.exportCsv(bookId),
            `carnet-arcep-${identity?.matricule ?? bookId}.csv`,
        )
        setExportEnCours(false)
        if (erreur) notifyError(erreur)
        else notify('Relevé exporté au format CSV')
    }

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-success-600" />
            </div>
        )
    }

    if (isError || !book) {
        return (
            <div className="card text-center py-12 text-gray-500">
                Carnet introuvable, ou hors de votre périmètre de consultation.
                <Link to="/arcep" className="block text-asecna-600 text-sm mt-3">
                    Retour aux carnets
                </Link>
            </div>
        )
    }

    const dernierVisa = signatures[0] ?? null
    const totalHeures = book.total_hours ?? entries.reduce(
        (somme, entree) => somme + Number(entree.duration_hours), 0,
    )

    return (
        <div className="space-y-4">
            <button
                onClick={() => navigate('/arcep')}
                className="text-sm text-gray-500 hover:text-gray-800 flex items-center gap-1 print:hidden"
            >
                <ArrowLeft size={15} aria-hidden="true" /> Carnets ARCEP
            </button>

            <DocumentOfficiel
                titre="Carnet ARCEP"
                sousTitre="Relevé d'activités visé par le chef d'unité"
                reference={`ARCEP/${String(book.id).padStart(4, '0')}`}
                editeLe={formatDate(new Date().toISOString())}
                entete={[
                    { label: 'Nom et prénom', valeur: identity ? `${identity.last_name.toUpperCase()} ${identity.first_name}` : '—' },
                    { label: 'Matricule', valeur: <span className="font-mono">{identity?.matricule ?? '—'}</span> },
                    { label: 'Profession', valeur: identity?.profession ?? '—' },
                    { label: "Unité d'affectation", valeur: identity?.unit ? `${identity.unit.code} — ${identity.unit.name}` : '—' },
                    { label: 'Statut de parcours', valeur: identity?.career_status_label ?? '—' },
                    { label: 'Recrutement', valeur: formatDate(identity?.hire_date) },
                    { label: 'Qualification', valeur: formatDate(identity?.qualification_date) },
                    { label: 'Carnet ouvert le', valeur: formatDate(book.opened_at) },
                ]}
                actions={
                    <button
                        onClick={exporter}
                        disabled={exportEnCours}
                        className="flex items-center gap-2 px-4 py-2 border border-gray-200 text-gray-700 hover:bg-gray-50 rounded-xl text-sm font-medium disabled:opacity-40"
                        title={exportEnCours
                            ? 'Export en cours…'
                            : "Relevé d'activités au format tableur"}
                    >
                        <FileSpreadsheet size={15} aria-hidden="true" />
                        {exportEnCours ? 'Export…' : 'Export CSV'}
                    </button>
                }
                signatures={[
                    {
                        role: 'Le titulaire',
                        nom: identity?.full_name,
                        date: null,
                    },
                    {
                        role: "Le chef d'unité",
                        nom: dernierVisa?.unit_chief_detail
                            ? `${dernierVisa.unit_chief_detail.first_name ?? ''} ${dernierVisa.unit_chief_detail.last_name ?? ''}`.trim()
                            : null,
                        date: dernierVisa ? formatDate(dernierVisa.signed_at) : null,
                    },
                ]}
            >
                {/* Qualifications et échéances — même tableau que la liste. */}
                <QualificationsPanel
                    items={book.qualifications ?? []}
                    summary={book.qualifications_summary}
                />

                {/* Relevé d'activités */}
                <div>
                    <SectionTitle icon={<Clock size={12} />} label="Relevé d'activités" />
                    <p className="text-xs text-gray-500 mb-3">
                        {entries.length} entrée(s) · {totalHeures}h cumulées ·{' '}
                        {book.pending_signature_count ?? 0} en attente de visa
                    </p>

                    {entries.length === 0 ? (
                        <p className="text-sm text-gray-400 py-3">
                            Aucune activité enregistrée dans ce carnet.
                        </p>
                    ) : (
                        <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                                <thead>
                                    <tr className="text-xs text-gray-400 uppercase tracking-wide text-left">
                                        <th className="py-2 pr-3 font-medium">Date</th>
                                        <th className="py-2 pr-3 font-medium">Activité réalisée</th>
                                        <th className="py-2 pr-3 font-medium text-right">Durée</th>
                                        <th className="py-2 pr-3 font-medium">Visa</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {entries.map(entree => (
                                        <tr key={entree.id} className="border-t border-gray-100 align-top">
                                            <td className="py-2 pr-3 whitespace-nowrap text-gray-600">
                                                {formatDate(entree.entry_date)}
                                            </td>
                                            <td className="py-2 pr-3">
                                                <div className="text-gray-900">{entree.activity}</div>
                                                {entree.notes && (
                                                    <div className="text-xs text-gray-500">{entree.notes}</div>
                                                )}
                                            </td>
                                            <td className="py-2 pr-3 text-right whitespace-nowrap text-gray-700">
                                                {entree.duration_hours} h
                                            </td>
                                            <td className="py-2 pr-3 whitespace-nowrap">
                                                {entree.is_validated ? (
                                                    <span className="text-xs text-success-700 flex items-center gap-1">
                                                        <CheckCircle size={12} aria-hidden="true" /> Visée
                                                    </span>
                                                ) : (
                                                    <span className="text-xs text-gray-400 flex items-center gap-1">
                                                        <Hourglass size={12} aria-hidden="true" /> En attente
                                                    </span>
                                                )}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                {/* Visas du chef d'unité */}
                <div>
                    <SectionTitle icon={<PenLine size={12} />} label="Visas du chef d'unité" />
                    {signatures.length === 0 ? (
                        <p className="text-sm text-gray-400 py-3">
                            Ce carnet n'a encore reçu aucun visa.
                            {hasRole(user, 'UNIT_CHIEF') && ' Il se signe depuis la liste des carnets.'}
                        </p>
                    ) : (
                        <ul className="space-y-2">
                            {signatures.map(visa => (
                                <li key={visa.id} className="text-sm border-l-2 border-success-300 pl-3">
                                    <span className="text-gray-900">
                                        Période du {formatDate(visa.period_start)} au {formatDate(visa.period_end)}
                                    </span>
                                    <span className="text-xs text-gray-500 block">
                                        {visa.covered_entries_count ?? 0} entrée(s) couverte(s) · visé le{' '}
                                        {formatDate(visa.signed_at)}
                                        {visa.unit_chief_detail && ` par ${visa.unit_chief_detail.first_name ?? ''} ${visa.unit_chief_detail.last_name ?? ''}`}
                                    </span>
                                    {visa.comment && (
                                        <span className="text-xs text-gray-600 italic block mt-0.5">
                                            « {visa.comment} »
                                        </span>
                                    )}
                                </li>
                            ))}
                        </ul>
                    )}
                </div>

                {book.is_active === false && (
                    <p className="text-sm text-warning-700 flex items-center gap-1.5">
                        <BookMarked size={14} aria-hidden="true" />
                        Ce carnet est clôturé : il ne reçoit plus d'entrée.
                    </p>
                )}
            </DocumentOfficiel>
        </div>
    )
}
