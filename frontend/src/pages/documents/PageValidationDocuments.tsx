import { useCallback, useEffect, useState } from 'react'

import { documentsApi, messageErreurApi } from '../../api'
import type { ContenuDocument, Document } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Stamp } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterDate, formaterDateHeure } from '../../utils/dates'

/**
 * UC22 — Valider un document (DS13).
 *
 * Figure D7 — l'approbateur consulte le contenu (getContenu), puis valide ou
 * rejette. **Un rejet exige un motif** : le serveur refuse un rejet sans
 * motif, et le document rejeté n'est pas corrigé — on en produit un nouveau.
 * RG17 — un document validé devient téléchargeable pour signature.
 */
export default function PageValidationDocuments() {
    const confirmer = useConfirmation()
    const [documents, setDocuments] = useState<Document[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [selection, setSelection] = useState<Document | null>(null)
    const [contenu, setContenu] = useState<ContenuDocument | null>(null)
    const [motif, setMotif] = useState('')
    const [chargement, setChargement] = useState(true)
    const [chargementContenu, setChargementContenu] = useState(false)
    const [decisionEnCours, setDecisionEnCours] = useState(false)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await documentsApi.lister({
                statut: 'enAttente', page, page_size: LIGNES_PAR_PAGE,
            })
            setDocuments(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [page])

    useEffect(() => {
        void charger()
    }, [charger])

    async function ouvrir(document: Document) {
        setSelection(document)
        setContenu(null)
        setMotif('')
        setErreur(null)
        setMessage(null)
        setChargementContenu(true)
        try {
            const reponse = await documentsApi.contenu(document.id)
            setContenu(reponse.data)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargementContenu(false)
        }
    }

    async function decider(decision: 'valider' | 'rejeter') {
        if (!selection) return

        // Figure D7 — rejeter(motif) [motif renseigné]. Le serveur refait le
        // contrôle ; on l'annonce ici pour éviter un aller-retour inutile.
        if (decision === 'rejeter' && !motif.trim()) {
            setErreur('Le motif est obligatoire pour rejeter un document.')
            return
        }

        // Figure D7 — la décision est définitive : un document rejeté ne se
        // corrige pas, et un document validé ne se régénère plus.
        const accepte = await confirmer({
            titre: decision === 'valider'
                ? `Valider ce ${selection.libelleType.toLowerCase()} ?`
                : `Rejeter ce ${selection.libelleType.toLowerCase()} ?`,
            message: `${selection.agentDetail?.nomComplet ?? ''} — `
                + `${selection.sourceLibelle}`,
            consequence: decision === 'valider'
                ? 'Le document deviendra téléchargeable pour signature, et ne '
                  + 'pourra plus être régénéré.'
                : 'Un document rejeté ne se corrige pas : il faudra corriger les '
                  + 'données source puis en produire un nouveau.',
            libelleAction: decision === 'valider' ? 'Valider' : 'Rejeter',
            gravite: decision === 'valider' ? 'normal' : 'danger',
        })
        if (!accepte) return

        setErreur(null)
        setMessage(null)
        setDecisionEnCours(true)
        try {
            const reponse = await documentsApi.decider(selection.id, decision, motif)
            setMessage(
                decision === 'valider'
                    ? `${reponse.data.libelleType} validé : il est téléchargeable pour signature.`
                    : `${reponse.data.libelleType} rejeté. Corrigez les données source puis produisez un nouveau document.`,
            )
            setSelection(null)
            setContenu(null)
            setMotif('')
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setDecisionEnCours(false)
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Documents à valider"
                icone={Stamp}
                sousTitre="Un rejet exige un motif ; un document validé devient téléchargeable"
                fil={[{ label: 'Suivi' }, { label: "Documents à valider" }]}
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

            <div className="grid gap-6 lg:grid-cols-2">
                <section className="card card-flush">
                    <h2 className="text-lg font-semibold text-[var(--text-strong)] px-5 py-3 border-b border-[var(--border)]">
                        En attente de décision
                    </h2>
                    {chargement ? (
                        <p className="p-5 text-[var(--text-muted)]">Chargement…</p>
                    ) : documents.length === 0 ? (
                        <EtatVide
                            titre="Rien à valider"
                            message="Tous les documents produits ont été traités. Les nouveaux apparaîtront ici dès leur production."
                            icone={Stamp}
                            compact
                        />
                    ) : (
                        <ul className="divide-y divide-[var(--border)]">
                            {documents.map((document) => (
                                <li key={document.id}>
                                    <button
                                        type="button"
                                        onClick={() => ouvrir(document)}
                                        aria-current={selection?.id === document.id}
                                        className={`w-full text-left px-5 py-3 border-l-[3px]
                                                    hover:bg-[var(--surface-muted)] ${
                                            // `bg-asecna-50` restait clair en mode sombre, où le
                                            // texte passe en clair : la ligne choisie devenait
                                            // illisible. Même reprise qu'aux Réglages — la teinte
                                            // suit le thème, et un filet marque le choix.
                                            selection?.id === document.id
                                                ? 'bg-[var(--admin-sidebar-soft)] border-[var(--admin-primary)]'
                                                : 'border-transparent'
                                        }`}
                                    >
                                        <span className="block font-medium text-[var(--text-strong)]">
                                            {document.libelleType}
                                        </span>
                                        <span className="block text-sm text-[var(--text-muted)]">
                                            {document.agentDetail?.nomComplet ?? '—'}
                                        </span>
                                        <span className="block text-xs text-[var(--text-muted)]">
                                            Produit le{' '}
                                            {formaterDateHeure(document.dateGeneration)}
                                            {document.producteurDetail
                                                ? ` par ${document.producteurDetail.nomComplet}`
                                                : ''}
                                        </span>
                                    </button>
                                </li>
                            ))}
                        </ul>
                    )}

                    <Pagination
                        total={total} page={page} parPage={LIGNES_PAR_PAGE}
                        onChange={setPage} libelle="document"
                    />
                </section>

                <section className="card card-flush">
                    <h2 className="card-head card-title">Contenu du document</h2>

                    {!selection ? (
                        <p className="p-5 text-[var(--text-muted)]">
                            Choisissez un document pour en consulter le contenu avant de décider.
                        </p>
                    ) : chargementContenu ? (
                        <p className="p-5 text-[var(--text-muted)]">Chargement du contenu…</p>
                    ) : !contenu ? (
                        <p className="p-5 text-[var(--text-muted)]">Contenu indisponible.</p>
                    ) : (
                        <div className="p-5 space-y-5">
                            <div className="text-xs text-[var(--text-muted)]">
                                {contenu.organisme} · {contenu.service}
                            </div>
                            <h3 className="text-base font-semibold text-[var(--text-strong)]">
                                {contenu.libelleType}
                            </h3>

            {/* Les quatre lignes du bloc « Agent concerné » du PDF
                (`canevas.py`), et elles seules. L'aperçu parcourait jusqu'ici
                tout `getInformations()` : il affichait les noms techniques des
                champs (`nomComplet`, `dateRecrutement`) et des données qui
                n'ont rien à faire sur un document officiel — l'identifiant
                interne, l'état du compte, la liste des rôles. L'écran et le
                PDF doivent montrer la même chose. */}
                            {contenu.agent && (
                                <div>
                                    <h4 className="text-sm font-semibold text-[var(--text-strong)] mb-2">
                                        Agent concerné
                                    </h4>
                                    <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                                        {([
                                            ['Matricule', contenu.agent.matricule],
                                            ['Nom et prénom', contenu.agent.nomComplet],
                                            ['Unité', contenu.agent.unite],
                                            ['Date de recrutement',
                                             formaterDate(String(contenu.agent.dateRecrutement ?? ''))],
                                        ] as [string, unknown][]).map(([libelle, valeur]) => (
                                            <div key={libelle} className="contents">
                                                <dt className="text-[var(--text-muted)]">{libelle}</dt>
                                                <dd className="text-[var(--text-strong)]">
                                                    {valeur === null || valeur === undefined || valeur === ''
                                                        ? '—'
                                                        : String(valeur)}
                                                </dd>
                                            </div>
                                        ))}
                                    </dl>
                                </div>
                            )}

                            {contenu.sections.map((section) => (
                                <div key={section.titre}>
                                    {/* Le marine le plus sombre disparaîtrait sur le
                                        fond sombre : on suit la couleur de texte
                                        forte du thème. */}
                                    <h4 className="text-sm font-semibold text-[var(--text-strong)] mb-2">
                                        {section.titre}
                                    </h4>
                                    {section.lignes && (
                                        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                                            {section.lignes.map(([libelle, valeur], index) => (
                                                <div key={`${libelle}-${index}`} className="contents">
                                                    <dt className="text-[var(--text-muted)]">{libelle}</dt>
                                                    <dd className="text-[var(--text-strong)]">{valeur}</dd>
                                                </div>
                                            ))}
                                        </dl>
                                    )}
                                    {section.paragraphes?.map(([intitule, texte], rang) => (
                                        <div key={intitule || rang} className="mt-2 text-sm">
                                            {/* La synthèse n'a pas d'intitulé :
                                                le titre de section suffit, une
                                                ligne en gras vide ne dirait rien. */}
                                            {intitule && (
                                                <span className="font-medium text-[var(--text)]">
                                                    {intitule}
                                                </span>
                                            )}
                                            <p className="text-[var(--text)] whitespace-pre-line">
                                                {texte}
                                            </p>
                                        </div>
                                    ))}
                                </div>
                            ))}

                            <div className="border-t border-[var(--border)] pt-4 space-y-3">
                                <label htmlFor="motif" className="block text-sm font-medium text-[var(--text)]">
                                    Motif — obligatoire en cas de rejet
                                </label>
                                <textarea
                                    id="motif"
                                    rows={3}
                                    value={motif}
                                    onChange={(evenement) => setMotif(evenement.target.value)}
                                    placeholder="Ce qui doit être corrigé dans les données source."
                                    className="w-full form-control"
                                />
                                <div className="flex flex-wrap gap-3">
                                    <button
                                        type="button"
                                        onClick={() => decider('valider')}
                                        disabled={decisionEnCours}
                                        className="btn btn-success"
                                    >
                                        {decisionEnCours ? 'Enregistrement…' : 'Valider'}
                                    </button>
                                    <button
                                        type="button"
                                        onClick={() => decider('rejeter')}
                                        disabled={decisionEnCours}
                                        className="btn btn-danger"
                                    >
                                        Rejeter
                                    </button>
                                </div>
                                <p className="text-xs text-[var(--text-muted)]">
                                    Un document rejeté n'est pas corrigé : après correction des
                                    données source, le producteur en génère un nouveau.
                                </p>
                            </div>
                        </div>
                    )}
                </section>
            </div>
        </div>
    )
}
