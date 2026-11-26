/**
 * Carnets ARCEP — la liste, et les gestes qui s'y font.
 *
 * Cet écran listait les carnets et les dépliait sur place : on n'y voyait
 * jamais le document, et il n'y avait rien à emporter. Un carnet ARCEP est
 * une pièce opposable — il a maintenant sa page (`/arcep/:id`), qui s'ouvre
 * d'un clic sur la ligne, s'imprime, s'enregistre en PDF et s'exporte en CSV.
 *
 * Restent ici les deux gestes de la liste : ajouter une entrée à son carnet,
 * et apposer le visa du chef d'unité.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { arcepApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import {
    BookMarked, Plus, PenLine, ChevronRight, CheckCircle, Hourglass,
    Briefcase, Building2,
} from 'lucide-react'
import { useState } from 'react'
import { apiErrorMessage } from '../../api/client'
import { QualificationAlertBadge } from '../../components/ARCEPBookSections'
import { useToast } from '../../components/ui/toastContext'
import type { User, ARCEPBook } from '../../types'
import { hasRole } from '../../utils/roles'
import Modal from '../../components/ui/Modal'

/** Seul le chef d'unité vise un carnet (backend : `IsUnitChief`). */
const canSign = (user: User | null) => hasRole(user, 'UNIT_CHIEF')
export default function ARCEPPage() {
    const { user } = useAuth()
    const qc = useQueryClient()
    const navigate = useNavigate()
    // Les messages passent par la pile partagée : la confirmation reste
    // visible même quand on agit depuis le bas d'une longue liste.
    const { notify, notifyError } = useToast()
    const [addEntryBookId, setAddEntryBookId] = useState<number | null>(null)
    const [signBookId, setSignBookId] = useState<number | null>(null)
    const [entryForm, setEntryForm] = useState({ activity: '', duration_hours: 1, notes: '' })
    const [signNotes, setSignNotes] = useState('')

    const { data: booksData, isLoading } = useQuery({
        queryKey: ['arcep-books'],
        queryFn: () => arcepApi.books().then(r => r.data),
    })
    const books = booksData?.results ?? []
    const totalHoursAll = books.reduce((s: number, b: ARCEPBook) => s + Number(b.total_hours ?? 0), 0)
    const pendingVisas = books.reduce(
        (s: number, b: ARCEPBook) => s + Number(b.pending_signature_count ?? 0), 0,
    )
    const overdueBooks = books.filter(
        (b: ARCEPBook) => (b.qualifications_summary?.expired ?? 0) > 0,
    ).length

    const createEntryMut = useMutation({
        mutationFn: (data: Record<string, unknown>) => arcepApi.createEntry(data),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['arcep-books'] })
            qc.invalidateQueries({ queryKey: ['arcep-entries'] })
            setAddEntryBookId(null)
            setEntryForm({ activity: '', duration_hours: 1, notes: '' })
            notify('Entrée ajoutée au carnet')
        },
        onError: (e: unknown) => notifyError(apiErrorMessage(e, "L'entrée n'a pas pu être ajoutée.")),
    })

    const signMut = useMutation({
        // `comment` est le champ du modèle ; la période est calculée par le
        // backend à partir des entrées encore non signées.
        mutationFn: (bookId: number) =>
            arcepApi.createSignature({ book: bookId, comment: signNotes }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['arcep-books'] })
            qc.invalidateQueries({ queryKey: ['arcep-signatures'] })
            setSignBookId(null)
            setSignNotes('')
            notify('Carnet visé')
        },
        onError: (e: unknown) => notifyError(apiErrorMessage(e, "Le visa n'a pas pu être apposé.")),
    })

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
                    <BookMarked size={24} className="text-success-600" /> Carnets ARCEP
                </h1>
                <p className="text-gray-400 text-sm mt-0.5">{booksData?.count ?? 0} carnets · {totalHoursAll}h cumulées</p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="card text-center py-4">
                    <div className="text-3xl font-bold text-success-600">
                        {books.filter((b: ARCEPBook) => b.is_active).length}
                    </div>
                    <div className="text-sm text-gray-500 mt-1">Carnets actifs</div>
                </div>
                <div className="card text-center py-4">
                    <div className="text-3xl font-bold text-info-600">{totalHoursAll}h</div>
                    <div className="text-sm text-gray-500 mt-1">Total heures</div>
                </div>
                {/* Les deux indicateurs qui decident d'une action : des visas en
                    retard, et des qualifications dont l'echeance est passee. */}
                <div className="card text-center py-4">
                    <div className="text-3xl font-bold text-accent-600">{pendingVisas}</div>
                    <div className="text-sm text-gray-500 mt-1">Entrées sans visa</div>
                </div>
                <div className="card text-center py-4">
                    <div className={`text-3xl font-bold ${overdueBooks > 0 ? 'text-danger-600' : 'text-gray-400'}`}>
                        {overdueBooks}
                    </div>
                    <div className="text-sm text-gray-500 mt-1">Carnets en alerte d'échéance</div>
                </div>
            </div>

            {isLoading ? (
                <div className="flex items-center justify-center h-40">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-success-600" />
                </div>
            ) : books.length === 0 ? (
                <div className="card text-center py-16 text-gray-400">
                    <BookMarked size={48} className="mx-auto mb-3 opacity-30" />
                    <p className="font-medium">Aucun carnet ARCEP</p>
                    <p className="text-sm mt-1">Les carnets sont créés automatiquement à l'arrivée d'un agent</p>
                </div>
            ) : (
                <div className="space-y-3">
                    {books.map((book: ARCEPBook) => (
                        <ARCEPBookRow
                            key={book.id}
                            book={book}
                            onOpen={() => navigate(`/arcep/${book.id}`)}
                            onAddEntry={() => { setAddEntryBookId(book.id); setEntryForm({ activity: '', duration_hours: 1, notes: '' }) }}
                            onSign={() => { setSignBookId(book.id); setSignNotes('') }}
                            canSign={canSign(user)}
                            isOwnBook={book.agent === user?.id}
                        />
                    ))}
                </div>
            )}

            {/* Modal : Ajouter une entrée */}
            {addEntryBookId !== null && (
                <Modal
                    titre="Ajouter une entrée"
                    onClose={() => setAddEntryBookId(null)}
                >
                    <form onSubmit={e => {
                        e.preventDefault()
                        createEntryMut.mutate({ ...entryForm, book: addEntryBookId, entry_date: new Date().toISOString().split('T')[0] })
                    }} className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Activité *</label>
                            <input required type="text" value={entryForm.activity}
                                onChange={e => setEntryForm(f => ({ ...f, activity: e.target.value }))}
                                placeholder="Ex: Maintenance système CNS, Test radar..."
                                className="w-full border border-gray-200 rounded-xl p-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-success-500" />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Durée (heures) *</label>
                            <input required type="number" min="0.5" max="24" step="0.5"
                                value={entryForm.duration_hours}
                                onChange={e => setEntryForm(f => ({ ...f, duration_hours: Number(e.target.value) }))}
                                className="w-full border border-gray-200 rounded-xl p-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-success-500" />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
                            <textarea value={entryForm.notes}
                                onChange={e => setEntryForm(f => ({ ...f, notes: e.target.value }))}
                                rows={3} placeholder="Observations, remarques..."
                                className="w-full border border-gray-200 rounded-xl p-2.5 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-success-500" />
                        </div>
                        <div className="flex gap-3 justify-end pt-2">
                            <button type="button" onClick={() => setAddEntryBookId(null)} className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl">Annuler</button>
                            <button type="submit" disabled={createEntryMut.isPending}
                                className="px-4 py-2 text-sm font-medium text-white bg-success-600 hover:bg-success-700 rounded-xl disabled:opacity-50">
                                {createEntryMut.isPending ? 'Ajout...' : 'Ajouter'}
                            </button>
                        </div>
                    </form>
                </Modal>
            )}

            {/* Modal : Signer */}
            {signBookId !== null && (
                <Modal
                    titre="Signer le carnet ARCEP"
                    onClose={() => setSignBookId(null)}
                >
                    <p className="text-sm text-gray-500 mb-4">La signature couvre toutes les entrées non encore signées.</p>
                    <textarea value={signNotes} onChange={e => setSignNotes(e.target.value)}
                        rows={3} placeholder="Observations du chef d'unité (optionnel)..."
                        className="w-full border border-gray-200 rounded-xl p-3 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-info-500" />
                    <div className="flex gap-3 mt-4 justify-end">
                        <button onClick={() => setSignBookId(null)} className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl">Annuler</button>
                        <button disabled={signMut.isPending}
                            onClick={() => signMut.mutate(signBookId!)}
                            className="px-4 py-2 text-sm text-white bg-info-600 hover:bg-info-700 rounded-xl flex items-center gap-2 disabled:opacity-50">
                            <CheckCircle size={14} /> Signer
                        </button>
                    </div>
                </Modal>
            )}
        </div>
    )
}

function ARCEPBookRow({ book, onOpen, onAddEntry, onSign, canSign, isOwnBook }: {
    book: ARCEPBook
    onOpen: () => void
    onAddEntry: () => void
    onSign: () => void
    canSign: boolean
    isOwnBook: boolean
}) {
    const identity = book.agent_identity ?? null
    const summary = book.qualifications_summary
    const titulaire = identity?.full_name
        ?? (book.agent_detail
            ? `${book.agent_detail.first_name} ${book.agent_detail.last_name}`
            : `Agent #${book.agent}`)

    return (
        <div className="card p-0 overflow-hidden">
            {/*
              La ligne entière ouvre le carnet. C'est un `button` et non un
              `div` cliquable : le clavier l'atteint, l'entrée l'active, et un
              lecteur d'écran annonce une commande — ce que l'ancien accordéon
              en `div onClick` ne faisait pas.
            */}
            <button
                type="button"
                onClick={onOpen}
                aria-label={`Ouvrir le carnet ARCEP de ${titulaire}`}
                className="w-full text-left flex items-center justify-between p-4 hover:bg-gray-50 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-asecna-500"
            >
                <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-success-100 flex items-center justify-center shrink-0">
                        <BookMarked size={18} className="text-success-700" aria-hidden="true" />
                    </div>
                    <div>
                        <div className="font-semibold text-gray-900">{titulaire}</div>
                        <div className="flex items-center gap-2 mt-0.5 flex-wrap">
                            <span className="text-xs text-gray-400 font-mono">
                                {identity?.matricule ?? book.agent_detail?.matricule}
                            </span>
                            {identity?.profession && (
                                <span className="text-xs text-gray-500 flex items-center gap-1">
                                    <Briefcase size={10} aria-hidden="true" /> {identity.profession}
                                </span>
                            )}
                            {identity?.unit && (
                                <span className="text-xs text-gray-500 flex items-center gap-1">
                                    <Building2 size={10} aria-hidden="true" /> {identity.unit.code}
                                </span>
                            )}
                        </div>
                    </div>
                </div>

                <div className="flex items-center gap-4">
                    <div className="text-right hidden sm:block">
                        <div className="text-sm font-semibold text-gray-700">
                            {book.total_hours ?? 0}h
                        </div>
                        <div className="text-xs text-gray-400">
                            {book.entries_count ?? 0} entrée(s)
                        </div>
                    </div>
                    <div className="flex items-center gap-2 flex-wrap justify-end">
                        {/* Ce qui doit sauter aux yeux sans ouvrir le carnet :
                            l'état des échéances et les entrées sans visa. */}
                        <QualificationAlertBadge summary={summary} />
                        {(book.pending_signature_count ?? 0) > 0 && (
                            <span className="badge text-xs bg-accent-100 text-accent-700 flex items-center gap-1"
                                title="Entrées non couvertes par un visa du chef d'unité">
                                <Hourglass size={10} aria-hidden="true" /> {book.pending_signature_count} sans visa
                            </span>
                        )}
                        {(book.signatures_count ?? 0) > 0 && (
                            <span className="badge text-xs bg-success-100 text-success-700 flex items-center gap-1"
                                title="Visas apposés par le chef d'unité">
                                <CheckCircle size={10} aria-hidden="true" /> {book.signatures_count} visa(s)
                            </span>
                        )}
                        <span className={`badge text-xs ${book.is_active ? 'bg-success-100 text-success-700' : 'bg-gray-100 text-gray-500'}`}>
                            {book.is_active ? 'Actif' : 'Clôturé'}
                        </span>
                    </div>
                    <ChevronRight size={16} className="text-gray-400 shrink-0" aria-hidden="true" />
                </div>
            </button>

            {/*
              Les deux gestes de la liste, hors du bouton d'ouverture : un
              bouton dans un bouton est invalide en HTML, et le navigateur
              décide alors seul de ce qu'un clic déclenche.
            */}
            {(isOwnBook || canSign) && (
                <div className="flex items-center gap-2 px-4 py-2 border-t border-gray-100 bg-gray-50/60">
                    {(isOwnBook || canSign) && (
                        <button
                            onClick={onAddEntry}
                            className="text-xs flex items-center gap-1 px-2.5 py-1.5 bg-success-100 text-success-700 hover:bg-success-200 rounded-lg"
                        >
                            <Plus size={12} aria-hidden="true" /> Ajouter une entrée
                        </button>
                    )}
                    {canSign && (
                        <button
                            onClick={onSign}
                            className="text-xs flex items-center gap-1 px-2.5 py-1.5 bg-info-100 text-info-700 hover:bg-info-200 rounded-lg"
                            title="Viser toutes les entrées encore non couvertes"
                        >
                            <PenLine size={12} aria-hidden="true" /> Viser le carnet
                        </button>
                    )}
                    <button
                        onClick={onOpen}
                        className="text-xs ml-auto text-asecna-700 hover:underline"
                    >
                        Ouvrir le carnet
                    </button>
                </div>
            )}
        </div>
    )
}
