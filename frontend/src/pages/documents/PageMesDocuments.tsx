import { useEffect, useState } from 'react'

import { documentsApi, messageErreurApi } from '../../api'
import type { Document, StatutDocument } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Files } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'

/**
 * UC25 — Télécharger un document validé.
 *
 * RG17 — seul un document **validé** est téléchargeable. Le fichier n'est
 * jamais servi par l'URL des médias : il transite par une vue qui contrôle
 * d'abord le statut et le rôle. Un document non validé n'offre donc pas de
 * bouton de téléchargement, et le serveur le refuserait de toute façon.
 */
const STYLES_STATUT: Record<StatutDocument, string> = {
    enAttente: 'bg-amber-100 text-amber-800',
    valide: 'bg-green-100 text-green-800',
    rejete: 'bg-red-100 text-red-800',
}

export default function PageMesDocuments() {
    const [documents, setDocuments] = useState<Document[]>([])
    const [filtre, setFiltre] = useState<StatutDocument | ''>('')
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    useEffect(() => {
        setChargement(true)
        documentsApi
            .lister(filtre ? { statut: filtre } : {})
            .then((reponse) => setDocuments(reponse.data.results ?? []))
            .catch((exception) => setErreur(messageErreurApi(exception)))
            .finally(() => setChargement(false))
    }, [filtre])

    async function telecharger(document: Document) {
        setErreur(null)
        setMessage(null)
        try {
            const nom = await documentsApi.telecharger(document.id)
            setMessage(`« ${nom} » téléchargé : il reste à l'imprimer et à le signer.`)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Mes documents"
                icone={Files}
                sousTitre="UC25 — RG17 : seul un document validé peut être téléchargé pour signature"
                fil={[{ label: 'Suivi' }, { label: "Mes documents" }]}
                actions={
                    <>
                        <label htmlFor="statut" className="text-sm text-[var(--text-muted)]">
                            Statut
                        </label>
                        <select
                            id="statut"
                            value={filtre}
                            onChange={(evenement) =>
                                setFiltre(evenement.target.value as StatutDocument | '')}
                            className="form-control w-auto"
                        >
                            <option value="">Tous</option>
                            <option value="enAttente">En attente</option>
                            <option value="valide">Validés</option>
                            <option value="rejete">Rejetés</option>
                        </select>
                    </>
                }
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

            <section className="card card-flush overflow-x-auto">
                {chargement ? (
                    <p className="p-5 text-[var(--text-muted)]">Chargement…</p>
                ) : documents.length === 0 ? (
                    <EtatVide
                        titre="Aucun document"
                        message="Les rapports et bordereaux vous concernant apparaîtront ici une fois produits par un mentor, un évaluateur ou un instructeur."
                        icone={Files}
                    />
                ) : (
                    <table className="table-admin">
                        <caption className="sr-only">Documents me concernant</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Type</th>
                                <th scope="col" className="font-medium">Objet</th>
                                <th scope="col" className="font-medium">Produit le</th>
                                <th scope="col" className="font-medium">Statut</th>
                                <th scope="col" className="font-medium">Décision</th>
                                <th scope="col" className="font-medium">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {documents.map((document) => (
                                <tr key={document.id} className="hover:bg-[var(--surface-muted)]">
                                    <td className="font-medium text-[var(--text-strong)]">
                                        {document.libelleType}
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {document.sourceLibelle}
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {new Date(document.dateGeneration).toLocaleDateString('fr-FR')}
                                    </td>
                                    <td>
                                        <span
                                            className={`badge ${
                                                STYLES_STATUT[document.statut]
                                            }`}
                                        >
                                            {document.libelleStatut}
                                        </span>
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {document.dateDecision ? (
                                            <>
                                                {new Date(document.dateDecision).toLocaleDateString('fr-FR')}
                                                <span className="block text-xs text-[var(--text-muted)]">
                                                    {document.approbateurDetail?.nomComplet ?? ''}
                                                </span>
                                            </>
                                        ) : (
                                            '—'
                                        )}
                                        {document.statut === 'rejete' && document.motifRejet && (
                                            <span className="block text-xs text-red-700 mt-1">
                                                Motif : {document.motifRejet}
                                            </span>
                                        )}
                                    </td>
                                    <td>
                                        {document.televersable ? (
                                            <button
                                                type="button"
                                                onClick={() => telecharger(document)}
                                                className="btn btn-primary text-white px-3 py-1.5
 text-xs font-medium"
                                            >
                                                Télécharger
                                            </button>
                                        ) : (
                                            <span className="text-xs text-[var(--text-muted)]">
                                                {document.statut === 'enAttente'
                                                    ? 'En attente de validation'
                                                    : 'Non téléchargeable'}
                                            </span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </section>

            <p className="text-xs text-[var(--text-muted)]">
                Le document téléchargé comporte un espace de signature : il est imprimé,
                signé à la main, puis joint au dossier de l'agent.
            </p>
        </div>
    )
}
