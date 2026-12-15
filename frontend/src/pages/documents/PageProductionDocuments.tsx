import { useCallback, useEffect, useState, type FormEvent } from 'react'

import {
    documentsApi,
    formationsApi,
    mentoratsApi,
    messageErreurApi,
    periodesEssaiApi,
} from '../../api'
import type {
    Document,
    Formation,
    Mentorat,
    PeriodeEssai,
    TypeDocument,
} from '../../types'
import { SOURCE_PAR_TYPE_DOCUMENT } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Download, FilePlus2 } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import CelluleAgent from '../../components/ui/CelluleAgent'
import { formaterDate, formaterDateHeure } from '../../utils/dates'

/**
 * UC21 — Générer un document (DS12).
 *
 * RG6 — le document suit le canevas de l'unité QIP ; il est produit **à
 * partir de sa source** (période d'essai, mentorat ou formation), jamais
 * rédigé à la main. Il naît « en attente » de validation (figure D7).
 */
const LIBELLES_SOURCE: Record<TypeDocument, string> = {
    rapportPeriodeEssai:"Période d'essai",
    rapportMentorat: 'Mentorat',
    bordereauEnvoi: 'Formation',
}

export default function PageProductionDocuments() {
    const confirmer = useConfirmation()
    const [type, setType] = useState<TypeDocument>('rapportPeriodeEssai')
    const [source, setSource] = useState('')
    const [periodes, setPeriodes] = useState<PeriodeEssai[]>([])
    const [mentorats, setMentorats] = useState<Mentorat[]>([])
    const [formations, setFormations] = useState<Formation[]>([])
    const [documents, setDocuments] = useState<Document[]>([])
    const [chargement, setChargement] = useState(true)
    const [production, setProduction] = useState(false)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const [reponsePeriodes, reponseMentorats, reponseFormations, reponseDocuments] =
                await Promise.all([
                    // Les trois premières remplissent les menus déroulants du
                    // formulaire : paginées par vingt, elles auraient caché des
                    // dossiers sans que rien ne le signale à l'écran.
                    periodesEssaiApi.lister({ page_size: 200 }),
                    mentoratsApi.lister({ page_size: 200 }),
                    formationsApi.lister({ page_size: 200 }),
                    documentsApi.lister({ page_size: 200 }),
                ])
            setPeriodes(reponsePeriodes.data.results ?? [])
            setMentorats(reponseMentorats.data.results ?? [])
            setFormations(reponseFormations.data.results ?? [])
            setDocuments(reponseDocuments.data.results ?? [])
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [])

    useEffect(() => {
        void charger()
    }, [charger])

    // Changer de type change la nature de la source attendue.
    useEffect(() => {
        setSource('')
    }, [type])

    function optionsSource() {
        if (type === 'rapportPeriodeEssai') {
            return periodes.map((periode) => ({
                valeur: periode.id,
                libelle:
                    `${periode.agentDetail?.nomComplet ?? '—'} ` +
                    `(du ${formaterDate(periode.dateDebut)})`,
            }))
        }
        if (type === 'rapportMentorat') {
            return mentorats.map((mentorat) => ({
                valeur: mentorat.id,
                libelle:
                    `${mentorat.mentoreDetail?.nomComplet ?? '—'} ` +
                    `(mentor : ${mentorat.mentorDetail?.nomComplet ?? '—'})`,
            }))
        }
        return formations.map((formation) => ({
            valeur: formation.id,
            libelle:
                `${formation.agentDetail?.nomComplet ?? '—'} — ${formation.intitule} ` +
                `(${formation.libelleType})`,
        }))
    }

    async function produire(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        setErreur(null)
        setMessage(null)

        if (!source) {
            setErreur(`Choisissez la ${LIBELLES_SOURCE[type].toLowerCase()} concernée.`)
            return
        }

        setProduction(true)
        try {
            // Le serveur n'accepte qu'une source, celle qu'attend le type.
            const champ = SOURCE_PAR_TYPE_DOCUMENT[type]
            const reponse = await documentsApi.produire({
                type,
                [champ]: Number(source),
            } as Parameters<typeof documentsApi.produire>[0])
            setMessage(
                `${reponse.data.libelleType} produit : il est « ${reponse.data.libelleStatut.toLowerCase()} » ` +
                `de validation par un approbateur (figure D7).`,
            )
            setSource('')
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setProduction(false)
        }
    }

    async function regenerer(document: Document) {
        // Le PDF précédent est remplacé : si un approbateur l'avait déjà sous
        // les yeux, il ne regarde plus le même document.
        if (!(await confirmer({
            titre: 'Régénérer ce document ?',
            message: `${document.libelleType} — ${document.sourceLibelle}.`,
            consequence: 'Le PDF actuel sera remplacé par une version reprise des '
                + 'données source à jour.',
            libelleAction: 'Régénérer',
            gravite: 'avertissement',
        }))) return

        setErreur(null)
        setMessage(null)
        try {
            await documentsApi.regenerer(document.id)
            setMessage('PDF régénéré à partir des données source à jour.')
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    const options = optionsSource()

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Produire un document"
                icone={FilePlus2}
                sousTitre="Rapport de période d'essai, bordereau d'envoi, rapport de mentorat"
                fil={[{ label: 'Suivi' }, { label: "Produire un document" }]}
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

            <form onSubmit={produire} className="card space-y-4">
                <h2 className="text-lg font-semibold text-[var(--text-strong)]">Nouveau document</h2>
                <p className="text-sm text-[var(--text-muted)]">
                    Le contenu est repris de la source : il n'y a rien à rédiger. Le
                    document produit attend ensuite la validation d'un approbateur.
                </p>

                <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                        <label htmlFor="type" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Type de document <span className="text-refus-600">*</span>
                        </label>
                        <select
                            id="type"
                            value={type}
                            onChange={(evenement) => setType(evenement.target.value as TypeDocument)}
                            className="w-full form-control"
                        >
                            <option value="rapportPeriodeEssai">Rapport de période d'essai</option>
                            <option value="rapportMentorat">Rapport de mentorat</option>
                            <option value="bordereauEnvoi">Bordereau d'envoi</option>
                        </select>
                    </div>
                    <div>
                        <label htmlFor="source" className="block text-sm font-medium text-[var(--text)] mb-1">
                            {LIBELLES_SOURCE[type]} concernée <span className="text-refus-600">*</span>
                        </label>
                        <select
                            id="source"
                            value={source}
                            onChange={(evenement) => setSource(evenement.target.value)}
                            required
                            className="w-full form-control"
                        >
                            <option value="">Choisir…</option>
                            {options.map((option) => (
                                <option key={option.valeur} value={option.valeur}>
                                    {option.libelle}
                                </option>
                            ))}
                        </select>
                        {options.length === 0 && !chargement && (
                            <p className="text-xs text-amber-700 mt-1">
                                Aucune {LIBELLES_SOURCE[type].toLowerCase()} enregistrée :
                                le document ne peut pas être produit.
                            </p>
                        )}
                    </div>
                </div>

                <button
                    type="submit"
                    disabled={production || options.length === 0}
                    className="btn btn-primary"
                >
                    {production ? 'Production…' : 'Produire le document'}
                </button>
            </form>

            <section className="card card-flush overflow-x-auto">
                <h2 className="text-lg font-semibold text-[var(--text-strong)] px-5 pt-5">
                    Documents produits
                </h2>
                {chargement ? (
                    <p className="p-5 text-[var(--text-muted)]">Chargement…</p>
                ) : documents.length === 0 ? (
                    <EtatVide
                        titre="Aucun document produit"
                        message="Choisissez un type et sa source ci-dessus : le contenu est repris de la source, il n'y a rien à rédiger."
                        icone={FilePlus2}
                    />
                ) : (
                    <table className="table-admin mt-3">
                        <caption className="sr-only">Documents produits</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Type</th>
                                <th scope="col" className="font-medium">Agent</th>
                                <th scope="col" className="font-medium">Produit le</th>
                                <th scope="col" className="font-medium">Statut</th>
                                <th scope="col" className="font-medium">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {documents.map((document) => (
                                <tr key={document.id} className="hover:bg-[var(--surface-muted)]">
                                    <td>{document.libelleType}</td>
                                    <td className="text-[var(--text-muted)]">
                                        <CelluleAgent agent={document.agentDetail} />
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {formaterDateHeure(document.dateGeneration)}
                                    </td>
                                    <td>
                                        <EtiquetteStatut document={document} />
                                    </td>
                                    <td className="space-x-3 whitespace-nowrap">
                                        {document.statut === 'enAttente' && (
                                            <button
                                                type="button"
                                                onClick={() => regenerer(document)}
                                                className="text-asecna-700 hover:underline"
                                            >
                                                Régénérer
                                            </button>
                                        )}
                                        {document.televersable && (
                                            <button
                                                type="button"
                                                onClick={() => documentsApi.telecharger(document.id)}
                                                className="btn btn-accent btn-sm"
                                            >
                                                <Download size={14} aria-hidden="true" />
                                                Télécharger
                                            </button>
                                        )}
                                        {document.statut === 'rejete' && (
                                            <span className="text-xs text-[var(--text-muted)]">
                                                À reproduire après correction
                                            </span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </section>
        </div>
    )
}

export function EtiquetteStatut({ document }: { document: Document }) {
    const styles: Record<Document['statut'], string> = {
        enAttente: 'badge-warning',
        valide: 'badge-success',
        rejete: 'badge-danger',
    }
    return (
        <span
            className={`badge ${styles[document.statut]}`}
            title={document.statut === 'rejete' ? document.motifRejet : undefined}
        >
            {document.libelleStatut}
        </span>
    )
}
