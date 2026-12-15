import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { messageErreurApi, parcoursApi, piecesDossierApi } from '../../api'
import type { PieceDossier, ValeurEnumeration } from '../../types'
import { TAILLE_MAX_FICHIER } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Paperclip } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterDate } from '../../utils/dates'
import { formaterTaille } from '../../utils/fichiers'

/**
 * UC26 — Déposer les pièces du dossier (DS14).
 *
 * RG24 — un fichier de plus de 5 Mo est refusé. Le contrôle est fait côté
 * serveur par le validateur du modèle ; il est doublé ici pour donner un
 * retour immédiat, sans jamais s'y substituer.
 */
export default function PagePiecesDossier() {
    const confirmer = useConfirmation()
    const [pieces, setPieces] = useState<PieceDossier[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [typesPiece, setTypesPiece] = useState<ValeurEnumeration[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [envoiEnCours, setEnvoiEnCours] = useState(false)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await piecesDossierApi.lister({
                page, page_size: LIGNES_PAR_PAGE,
            })
            setPieces(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [page])

    useEffect(() => {
        void charger()
        parcoursApi
            .enumerations()
            .then((r) => setTypesPiece(r.data.typesPiece))
            .catch(() => undefined)
    }, [charger])

    async function deposer(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)
        const fichier = donnees.get('fichier') as File | null

        setErreur(null)
        setMessage(null)

        // RG24 — contrôle immédiat ; le serveur refait le même contrôle.
        if (fichier && fichier.size > TAILLE_MAX_FICHIER) {
            setErreur(
                `Le fichier fait ${(fichier.size / 1024 / 1024).toFixed(1)} Mo : ` +
                `la taille maximale autorisée est de 5 Mo.`,
            )
            return
        }

        setEnvoiEnCours(true)
        try {
            await piecesDossierApi.deposer(donnees)
            setMessage('Pièce déposée.')
            formulaire.reset()
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnvoiEnCours(false)
        }
    }

    async function retirer(piece: PieceDossier) {
        if (!(await confirmer({
            titre: `Retirer la pièce « ${piece.libelleType} » ?`,
            consequence: 'Le fichier sera supprimé de votre dossier : il faudra le '
                + 'téléverser de nouveau.',
            libelleAction: 'Retirer la pièce',
            gravite: 'danger',
        }))) return
        setErreur(null)
        setMessage(null)
        try {
            await piecesDossierApi.retirer(piece.id)
            setMessage('Pièce retirée.')
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Pièces de mon dossier"
                icone={Paperclip}
                sousTitre="Téléversement de 5 Mo au plus par fichier"
                fil={[{ label: 'Parcours' }, { label: "Pièces de mon dossier" }]}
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

            <form onSubmit={deposer} className="card space-y-4">
                <h2 className="text-lg font-semibold text-[var(--text-strong)]">Déposer une pièce</h2>
                <div className="grid gap-4 sm:grid-cols-3 items-end">
                    <div>
                        <label htmlFor="typePiece" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Type de pièce <span className="text-refus-600">*</span>
                        </label>
                        <select
                            id="typePiece" name="typePiece" required
                            className="w-full form-control"
                        >
                            <option value="">Choisir…</option>
                            {typesPiece.map((type) => (
                                <option key={type.valeur} value={type.valeur}>{type.libelle}</option>
                            ))}
                        </select>
                    </div>
                    <div>
                        <label htmlFor="fichier" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Fichier <span className="text-refus-600">*</span>
                        </label>
                        <input
                            id="fichier" name="fichier" type="file" required
                            className="w-full form-control"
                        />
                    </div>
                    <button
                        type="submit"
                        disabled={envoiEnCours}
                        className="btn btn-primary"
                    >
                        {envoiEnCours ? 'Dépôt…' : 'Déposer'}
                    </button>
                </div>
                {/* La mention est sortie de la grille : dans une colonne, elle
                    décalait le champ fichier d'une ligne par rapport aux deux
                    autres, que `items-end` alignait sur leur bas. */}
                <p className="form-hint">5 Mo au maximum par fichier.</p>
            </form>

            <section className="card card-flush overflow-x-auto">
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : pieces.length === 0 ? (
                    <EtatVide
                        titre="Aucune pièce"
                        message="Déposez vos pièces justificatives ci-dessus : 5 Mo au plus par fichier."
                        icone={Paperclip}
                    />
                ) : (
                    <table className="table-admin">
                        <caption className="sr-only">Pièces du dossier</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Type</th>
                                <th scope="col" className="font-medium">Fichier</th>
                                <th scope="col" className="font-medium">Taille</th>
                                <th scope="col" className="font-medium">Déposée le</th>
                                <th scope="col" className="font-medium">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {pieces.map((piece) => (
                                <tr key={piece.id} className="hover:bg-[var(--surface-muted)]">
                                    <td>{piece.libelleType}</td>
                                    <td>
                                        <a
                                            href={piece.urlTelechargement ?? undefined}
                                            target="_blank"
                                            rel="noreferrer"
                                            className="text-asecna-700 hover:underline"
                                        >
                                            {piece.nomFichier}
                                        </a>
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {piece.tailleFichier
                                            ? formaterTaille(piece.tailleFichier)
                                            : '—'}
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {formaterDate(piece.dateDepot)}
                                    </td>
                                    <td>
                                        <button
                                            type="button"
                                            onClick={() => retirer(piece)}
                                            className="text-refus-700 hover:underline"
                                        >
                                            Retirer
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}

                <Pagination
                    total={total} page={page} parPage={LIGNES_PAR_PAGE}
                    onChange={setPage} libelle="pièce"
                />
            </section>
        </div>
    )
}
