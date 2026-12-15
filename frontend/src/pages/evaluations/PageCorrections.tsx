import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { copiesApi, messageErreurApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import type { AvisCorrection, CopieCorrection, DetailCopie } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { formaterNote } from '../../utils/nombres'
import { CheckCheck, Download, MessageSquare } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import CelluleAgent from '../../components/ui/CelluleAgent'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterDate } from '../../utils/dates'
import type { StatutCopie } from '../../types'

/**
 * Ton du badge selon l'avancement de la copie : gris tant qu'elle attend,
 * marine pendant la correction, vert une fois la note validée (RG16).
 */
const TONS_STATUT: Record<StatutCopie, string> = {
    enCours: 'badge-gray',
    soumise: 'badge-gray',
    corrigee: 'badge-info',
    validee: 'badge-success',
}

/**
 * UC16 — Valider la correction (DS10), et UC17 — Donner un avis (DS11).
 *
 * L'évaluateur ouvre une copie, voit les réponses et la **note provisoire**
 * produite par la correction automatique, l'ajuste s'il le faut, puis valide :
 * la note devient définitive et le résultat est calculé (RG5, RG16).
 *
 * ENF4 — une copie validée n'est plus modifiable ; l'écran n'en propose plus
 * la validation, mais la copie corrigée devient téléchargeable : le PDF est
 * édité à la demande, pour impression et signature (EF27).
 */
export default function PageCorrections() {
    const confirmer = useConfirmation()
    const { aRole, estApprobateur, estAdministrateur } = useAuth()
    const peutValider = estAdministrateur || aRole('evaluateur')

    const [copies, setCopies] = useState<CopieCorrection[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [ouverte, setOuverte] = useState<DetailCopie | null>(null)
    const [avis, setAvis] = useState<AvisCorrection[]>([])
    const [filtreStatut, setFiltreStatut] = useState('')
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [telechargement, setTelechargement] = useState(false)

    /** UC18 — édition de la copie corrigée ; refusée avant validation (RG16). */
    async function telecharger(idCopie: number) {
        setTelechargement(true)
        setErreur(null)
        try {
            const nom = await copiesApi.telecharger(idCopie)
            setMessage(`« ${nom} » téléchargé.`)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setTelechargement(false)
        }
    }

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await copiesApi.lister({
                ...(filtreStatut ? { statut: filtreStatut } : {}),
                page, page_size: LIGNES_PAR_PAGE,
            })
            setCopies((reponse.data.results ?? []) as CopieCorrection[])
            setTotal(reponse.data.count ?? 0)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [filtreStatut, page])

    useEffect(() => {
        void charger()
    }, [charger])

    async function ouvrir(copie: CopieCorrection) {
        setErreur(null)
        setMessage(null)
        try {
            const [detail, listeAvis] = await Promise.all([
                copiesApi.details(copie.id),
                copiesApi.lireAvis(copie.id),
            ])
            setOuverte(detail.data)
            setAvis(listeAvis.data)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    async function valider(copieId: number, note: string | null) {
        // RG16 — la validation rend la note visible par l'agent : elle ne se
        // reprend pas.
        const accepte = await confirmer({
            titre: 'Valider cette correction ?',
            message: note
                ? `La note retenue sera ${note}/100.`
                : 'La note provisoire calculée automatiquement sera retenue.',
            consequence: "La note deviendra visible par l'agent, et la copie ne "
                + 'sera plus modifiable.',
            libelleAction: 'Valider la correction',
        })
        if (!accepte) return

        setErreur(null)
        setMessage(null)
        try {
            const reponse = await copiesApi.valider(copieId, note)
            setMessage(
                `Correction validée : ${formaterNote(reponse.data.noteFinale)}/100 — `
                + `${reponse.data.reussi ? 'réussi' : 'non réussi'}.`,
            )
            setOuverte(null)
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    async function corriger(copieId: number) {
        setErreur(null)
        setMessage(null)
        try {
            const reponse = await copiesApi.corriger(copieId)
            setMessage(
                `Correction automatique relancée : `
                + `${formaterNote(reponse.data.noteProvisoire)}/100.`,
            )
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    async function donnerAvis(copieId: number, commentaire: string) {
        // UC17 — l'avis est horodaté et attribué : il reste au dossier.
        const accepte = await confirmer({
            titre: 'Déposer cet avis ?',
            message: 'Votre nom et la date seront joints à cet avis, qui restera '
                + 'attaché à la copie.',
            libelleAction: "Déposer l'avis",
        })
        if (!accepte) return

        setErreur(null)
        setMessage(null)
        try {
            await copiesApi.donnerAvis(copieId, commentaire)
            setMessage('Avis enregistré.')
            setAvis((await copiesApi.lireAvis(copieId)).data)
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Corrections"
                icone={CheckCheck}
                sousTitre="Vérifier la note provisoire, ajuster, valider"
                fil={[{ label: 'Évaluations' }, { label: "Corrections" }]}
            />

            {message && (
                <p className="alerte alerte-succes">
                    {message}
                </p>
            )}
            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            {/* ── Filtre ───────────────────────────────────────────────────
                 Même barre que les autres écrans de liste (comptes, journal,
                 banque de questions) : une carte en grille de quatre colonnes.
                 Posé seul dans un `<div>`, le menu prenait toute la largeur de
                 la page — `.form-control` est en `width: 100%`. */}
            <section className="card grid gap-3 sm:grid-cols-4">
                <div>
                    <label
                        htmlFor="filtreStatut"
                        className="block text-xs text-[var(--text-muted)] mb-1"
                    >
                        Statut
                    </label>
                    <select
                        id="filtreStatut" value={filtreStatut}
                        onChange={(e) => setFiltreStatut(e.target.value)}
                        className="form-control"
                    >
                        <option value="">Toutes les copies</option>
                        <option value="soumise">Soumises</option>
                        <option value="corrigee">Corrigées, à valider</option>
                        <option value="validee">Validées</option>
                    </select>
                </div>
            </section>

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : copies.length === 0 ? (
                <EtatVide
                    titre="Aucune copie"
                    message="Les copies apparaissent ici dès que les agents les soumettent. Changez de filtre pour voir les copies déjà validées."
                    icone={CheckCheck}
                encadre
                />
            ) : (
                <section className="card card-flush overflow-x-auto">
                    <table className="table-admin">
                        <caption className="sr-only">Copies à corriger</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Agent</th>
                                <th scope="col" className="font-medium">Évaluation</th>
                                <th scope="col" className="font-medium">Statut</th>
                                <th scope="col" className="font-medium">Provisoire</th>
                                <th scope="col" className="font-medium">Finale</th>
                                <th scope="col" className="font-medium">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {copies.map((copie) => (
                                <tr key={copie.id} className="hover:bg-[var(--surface-muted)]">
                                    <td>
                                        <CelluleAgent agent={copie.agentDetail} />
                                    </td>
                                    <td>
                                        {copie.evaluationDetail.intitule
                                            || copie.evaluationDetail.libelleType}
                                    </td>
                                    <td>
                                        <span className={`badge ${TONS_STATUT[copie.statut]}`}>
                                            {copie.libelleStatut}
                                        </span>
                                    </td>
                                    <td>{formaterNote(copie.noteProvisoire)}</td>
                                    <td className="font-medium">
                                        {formaterNote(copie.noteFinale)}
                                        {copie.reussi !== null && (
                                            <span
                                                className={
                                                    copie.reussi ? ' text-succes-700' : ' text-attente-700'
                                                }
                                            >
                                                {' '}({copie.reussi ? 'réussi' : 'non réussi'})
                                            </span>
                                        )}
                                    </td>
                                    <td>
                                        <div className="flex flex-wrap gap-3">
                                            <button
                                                type="button"
                                                onClick={() => ouvrir(copie)}
                                                className="text-asecna-700 hover:underline"
                                            >
                                                Ouvrir
                                            </button>
                                            {peutValider && copie.statut === 'soumise' && (
                                                <button
                                                    type="button"
                                                    onClick={() => corriger(copie.id)}
                                                    className="text-[var(--text)] hover:underline"
                                                >
                                                    Corriger
                                                </button>
                                            )}
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>

                    <Pagination
                        total={total} page={page} parPage={LIGNES_PAR_PAGE}
                        onChange={setPage} libelle="copie"
                    />
                </section>
            )}

            {/* ── Détail de la copie ouverte (DS10) ─────────────────────── */}
            {ouverte && (
                <section className="card space-y-4">
                    <header className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                            <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                                Copie de {String(ouverte.agent.nomComplet ?? '')}
                            </h2>
                            <p className="text-sm text-[var(--text-muted)]">
                                {ouverte.evaluation.intitule} · {ouverte.statut}
                                {' · note provisoire '}
                                <strong>{formaterNote(ouverte.noteProvisoire)}/100</strong>
                            </p>
                        </div>
                        <button
                            type="button"
                            onClick={() => setOuverte(null)}
                            className="text-sm text-[var(--text-muted)] hover:underline"
                        >
                            Fermer
                        </button>
                    </header>

                    <ol className="space-y-3 text-sm list-decimal list-inside">
                        {ouverte.reponses.map((reponse, indice) => (
                            <li
                                key={indice}
                                className={`rounded p-3 ${
                                    reponse.correcte ? 'bg-succes-50' : 'bg-attente-50'
                                }`}
                            >
                                <p className="font-medium">{reponse.question}</p>
                                <p className="text-[var(--text)]">
                                    Réponse : {reponse.propositionsChoisies.join(', ') || '—'}
                                </p>
                                {!reponse.correcte && (
                                    <p className="text-[var(--text-muted)]">
                                        Attendu : {reponse.propositionsAttendues.join(', ')}
                                    </p>
                                )}
                            </li>
                        ))}
                    </ol>

                    {/* UC16 — validation */}
                    {peutValider && ouverte.statut === 'corrigee' && (
                        <FormulaireValidation
                            noteProvisoire={ouverte.noteProvisoire}
                            surValider={(note) => valider(ouverte.id, note)}
                        />
                    )}
                    {ouverte.statut === 'validee' && (
                        <div className="border-t border-[var(--border)] pt-3 flex flex-wrap
 items-center justify-between gap-3">
                            <p className="text-sm text-[var(--text-muted)]">
                                Copie validée : elle n'est plus modifiable.
                            </p>
                            <button
                                type="button"
                                onClick={() => telecharger(ouverte.id)}
                                disabled={telechargement}
                                className="btn btn-accent btn-sm"
                            >
                                <Download size={16} aria-hidden="true" />
                                {telechargement ? 'Édition…' : 'Télécharger la copie corrigée'}
                            </button>
                        </div>
                    )}

                    {/* UC17 — avis de l'approbateur */}
                    <div className="border-t border-[var(--border)] pt-4 space-y-3">
                        <h3 className="font-medium text-[var(--text-strong)]">Avis sur la correction</h3>
                        {avis.length === 0 ? (
                            <EtatVide
                                titre="Aucun avis déposé"
                                message="Un approbateur peut joindre son avis à cette correction."
                                icone={MessageSquare}
                                compact
                            />
                        ) : (
                            avis.map((unAvis) => (
                                <p key={unAvis.id} className="text-sm text-[var(--text)]">
                                    « {unAvis.commentaire} » — {unAvis.approbateurDetail?.nomComplet},{' '}
                                    {formaterDate(unAvis.date)}
                                </p>
                            ))
                        )}
                        {estApprobateur && (
                            <FormulaireAvis
                                surEnvoyer={(commentaire) => donnerAvis(ouverte.id, commentaire)}
                            />
                        )}
                    </div>
                </section>
            )}
        </div>
    )
}

function FormulaireValidation({
    noteProvisoire,
    surValider,
}: {
    noteProvisoire: string | null
    surValider: (note: string | null) => void
}) {
    const [ajuster, setAjuster] = useState(false)

    function soumettre(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const donnees = new FormData(evenement.currentTarget)
        const note = ajuster ? String(donnees.get('note')) : null
        surValider(note)
    }

    return (
        <form onSubmit={soumettre} className="border-t border-[var(--border)] pt-4 space-y-3">
            <h3 className="font-medium text-[var(--text-strong)]">Valider la correction</h3>
            <label className="flex items-center gap-2 text-sm">
                <input
                    type="checkbox" checked={ajuster}
                    onChange={(e) => setAjuster(e.target.checked)}
                />
                Ajuster la note (sinon la note provisoire de {formaterNote(noteProvisoire)}/100 est confirmée)
            </label>
            {ajuster && (
                <input
                    name="note" type="number" min="0" max="100" step="0.01" required
                    defaultValue={noteProvisoire ?? ''}
                    aria-label="Note ajustée"
                    className="form-control w-32"
                />
            )}
            <div>
                <button
                    type="submit"
                    className="btn btn-primary"
                >
                    Valider définitivement
                </button>
                <p className="text-xs text-[var(--text-muted)] mt-1">
                    L'agent ne verra sa note qu'après cette validation.
                </p>
            </div>
        </form>
    )
}

function FormulaireAvis({ surEnvoyer }: { surEnvoyer: (commentaire: string) => void }) {
    function soumettre(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)
        const commentaire = String(donnees.get('commentaire') ?? '').trim()
        if (commentaire) {
            surEnvoyer(commentaire)
            formulaire.reset()
        }
    }

    return (
        <form onSubmit={soumettre} className="space-y-2">
            <label htmlFor="commentaire" className="block text-sm font-medium text-[var(--text)]">
                Donner un avis
            </label>
            <textarea
                id="commentaire" name="commentaire" rows={2} required
                className="w-full form-control"
            />
            <button
                type="submit"
                className="rounded border border-[var(--border-strong)] px-4 py-2 text-sm text-[var(--text)] hover:bg-[var(--surface-muted)]"
            >
                Enregistrer l'avis
            </button>
            <p className="text-xs text-[var(--text-muted)]">
                L'avis est consultatif : il ne change ni la note ni le statut.
            </p>
        </form>
    )
}
