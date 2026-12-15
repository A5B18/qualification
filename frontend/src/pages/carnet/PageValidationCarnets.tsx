import { useCallback, useEffect, useState } from 'react'

import { carnetApi, messageErreurApi } from '../../api'
import type { CarnetARCEP, ElementCarnet } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { formaterHeures } from '../../utils/nombres'
import { BookCheck, Download } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterDate, formaterDateHeure } from '../../utils/dates'

/**
 * UC24 — Valider le carnet ARCEP d'un agent (DS16).
 *
 * RG10 — la validation est réservée au chef d'unité, pour les agents de son
 * unité (le serveur restreint la liste et refuse les autres). Le carnet
 * validé devient téléchargeable, pour impression et signature manuscrite.
 */
export default function PageValidationCarnets() {
    const confirmer = useConfirmation()
    const [carnets, setCarnets] = useState<CarnetARCEP[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [selection, setSelection] = useState<CarnetARCEP | null>(null)
    const [elements, setElements] = useState<ElementCarnet[]>([])
    const [chargement, setChargement] = useState(true)
    const [chargementElements, setChargementElements] = useState(false)
    const [validationEnCours, setValidationEnCours] = useState(false)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await carnetApi.lister({
                page, page_size: LIGNES_PAR_PAGE,
            })
            setCarnets(reponse.data.results ?? [])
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

    async function ouvrir(carnet: CarnetARCEP) {
        setSelection(carnet)
        setElements([])
        setErreur(null)
        setMessage(null)
        setChargementElements(true)
        try {
            const reponse = await carnetApi.elements(carnet.id)
            setElements(reponse.data.results)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargementElements(false)
        }
    }

    async function valider() {
        if (!selection) return

        // RG10 — le visa engage le chef d'unité : son nom et la date sont
        // conservés (ENF3), et le carnet devient téléchargeable.
        const accepte = await confirmer({
            titre: `Viser le carnet de ${selection.agentDetail?.nomComplet ?? "l'agent"} ?`,
            message: `${selection.nombreElements} activité`
                + `${selection.nombreElements > 1 ? 's' : ''} consignée`
                + `${selection.nombreElements > 1 ? 's' : ''}.`,
            consequence: 'Votre nom et la date du visa seront enregistrés, et le '
                + 'carnet deviendra téléchargeable pour signature.',
            libelleAction: 'Viser le carnet',
        })
        if (!accepte) return

        setErreur(null)
        setMessage(null)
        setValidationEnCours(true)
        try {
            const reponse = await carnetApi.valider(selection.id)
            setMessage(
                `Carnet de ${reponse.data.agentDetail?.nomComplet ??"l'agent"} validé : ` +
                `il est téléchargeable pour signature.`,
            )
            setSelection(reponse.data)
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setValidationEnCours(false)
        }
    }

    async function telecharger(carnet: CarnetARCEP) {
        setErreur(null)
        setMessage(null)
        try {
            const nom = await carnetApi.telecharger(carnet.id)
            setMessage(`« ${nom} » téléchargé.`)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    const aViser = carnets.filter((carnet) => !carnet.valide && carnet.nombreElements > 0)

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Carnets ARCEP de l'unité"
                icone={BookCheck}
                sousTitre="Visa du chef d'unité ; tout ajout postérieur relance la validation"
                fil={[{ label: 'Suivi' }, { label: "Carnets ARCEP de l'unité" }]}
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

            {!chargement && aViser.length > 0 && (
                <p className="alerte alerte-alerte">
                    {aViser.length} carnet{aViser.length > 1 ? 's' : ''} en attente de votre visa.
                </p>
            )}

            <div className="grid gap-6 lg:grid-cols-2">
                <section className="card card-flush">
                    <h2 className="text-lg font-semibold text-[var(--text-strong)] px-5 py-3 border-b border-[var(--border)]">
                        Agents de l'unité
                    </h2>
                    {chargement ? (
                        <p className="p-5 text-[var(--text-muted)]">Chargement…</p>
                    ) : carnets.length === 0 ? (
                        <EtatVide
                            titre="Aucun carnet dans votre unité"
                            message="Les carnets s'ouvrent au premier élément consigné par l'agent. Aucun des agents de votre unité n'a encore rien consigné."
                            icone={BookCheck}
                            compact
                        />
                    ) : (
                        <ul className="divide-y divide-[var(--border)]">
                            {carnets.map((carnet) => (
                                <li key={carnet.id}>
                                    <button
                                        type="button"
                                        onClick={() => ouvrir(carnet)}
                                        aria-current={selection?.id === carnet.id}
                                        className={`w-full text-left px-5 py-3 border-l-[3px]
                                                    hover:bg-[var(--surface-muted)] ${
                                            // `bg-asecna-50` restait clair en mode sombre, où le
                                            // texte passe en clair : la ligne choisie devenait
                                            // illisible. Même reprise qu'aux Réglages — la teinte
                                            // suit le thème, et un filet marque le choix.
                                            selection?.id === carnet.id
                                                ? 'bg-[var(--admin-sidebar-soft)] border-[var(--admin-primary)]'
                                                : 'border-transparent'
                                        }`}
                                    >
                                        <span className="flex items-center justify-between gap-3">
                                            <span className="min-w-0">
                                                <span className="block font-medium text-[var(--text-strong)]">
                                                    {carnet.agentDetail?.nomComplet ?? '—'}
                                                </span>
                                                <span className="block text-xs text-[var(--text-muted)]">
                                                    {carnet.nombreElements} activité
                                                    {carnet.nombreElements > 1 ? 's' : ''}
                                                </span>
                                            </span>
                                            <span
                                                className={`shrink-0 badge ${
                                                    carnet.valide
                                                        ? 'badge-success'
                                                        : 'badge-warning'
                                                }`}
                                            >
                                                {carnet.libelleEtat}
                                            </span>
                                        </span>
                                    </button>
                                </li>
                            ))}
                        </ul>
                    )}

                    <Pagination
                        total={total} page={page} parPage={LIGNES_PAR_PAGE}
                        onChange={setPage} libelle="carnet"
                    />
                </section>

                <section className="card card-flush">
                    <h2 className="card-head card-title">Contenu du carnet</h2>

                    {!selection ? (
                        <p className="p-5 text-[var(--text-muted)]">
                            Choisissez un agent pour consulter son carnet avant de le viser.
                        </p>
                    ) : (
                        <div className="p-5 space-y-4">
                            <dl className="grid gap-x-8 gap-y-2 sm:grid-cols-2 text-sm">
                                <div>
                                    <dt className="text-[var(--text-muted)]">Agent</dt>
                                    <dd className="font-medium text-[var(--text-strong)]">
                                        {selection.agentDetail?.nomComplet ?? '—'}
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-[var(--text-muted)]">Ouvert le</dt>
                                    <dd className="font-medium text-[var(--text-strong)]">
                                        {formaterDate(selection.dateOuverture)}
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-[var(--text-muted)]">État</dt>
                                    <dd>
                                        <span
                                            className={`badge ${
                                                selection.valide
                                                    ? 'badge-success'
                                                    : 'badge-warning'
                                            }`}
                                        >
                                            {selection.libelleEtat}
                                        </span>
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-[var(--text-muted)]">Dernier visa</dt>
                                    <dd className="font-medium text-[var(--text-strong)]">
                                        {selection.dateValidation
                                            ? formaterDateHeure(selection.dateValidation)
                                            : '—'}
                                    </dd>
                                </div>
                            </dl>

                            {selection.archiveSignatures && selection.archiveSignatures.length > 0 && (
                                <details className="text-sm">
                                    <summary className="cursor-pointer text-[var(--text)]">
                                        Visas périodiques antérieurs (
                                        {selection.archiveSignatures.length})
                                    </summary>
                                    <ul className="mt-2 space-y-1 text-xs text-[var(--text-muted)]">
                                        {selection.archiveSignatures.map((visa, index) => (
                                            <li key={`${visa.debutPeriode}-${index}`}>
                                                du{' '}
                                                {formaterDate(visa.debutPeriode)}{' '}
                                                au{' '}
                                                {formaterDate(visa.finPeriode)}
                                                {visa.commentaire ? ` — ${visa.commentaire}` : ''}
                                            </li>
                                        ))}
                                    </ul>
                                </details>
                            )}

                            {chargementElements ? (
                                <p className="text-[var(--text-muted)]">Chargement des activités…</p>
                            ) : elements.length === 0 ? (
                                <p className="text-[var(--text-muted)]">
                                    Ce carnet ne contient aucune activité : il ne peut pas être validé.
                                </p>
                            ) : (
                                <div className="overflow-x-auto border border-[var(--border)] rounded">
                                    <table className="table-admin">
                                        <caption className="sr-only">
                                            Activités consignées par l'agent
                                        </caption>
                                        <thead>
                                            <tr>
                                                <th scope="col" className="font-medium">Date</th>
                                                <th scope="col" className="font-medium">Nature</th>
                                                <th scope="col" className="font-medium">Description</th>
                                                <th scope="col" className="font-medium whitespace-nowrap">Durée</th>
                                            </tr>
                                        </thead>
                                        <tbody className="divide-y divide-[var(--border)]">
                                            {elements.map((element) => (
                                                <tr key={element.id}>
                                                    <td className="whitespace-nowrap text-[var(--text-muted)]">
                                                        {formaterDate(element.date)}
                                                    </td>
                                                    <td className="text-[var(--text-strong)]">
                                                        {element.nature}
                                                    </td>
                                                    <td className="text-[var(--text-muted)] whitespace-pre-line">
                                                        {element.description || '—'}
                                                    </td>
                                                    <td className="text-[var(--text-muted)] whitespace-nowrap">
                                                        {Number(element.dureeHeures) > 0
                                                            ? formaterHeures(element.dureeHeures)
                                                            : '—'}
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}

                            <div className="border-t border-[var(--border)] pt-4 flex flex-wrap gap-3">
                                {!selection.valide ? (
                                    <button
                                        type="button"
                                        onClick={valider}
                                        disabled={validationEnCours || elements.length === 0}
                                        className="btn btn-success"
                                    >
                                        {validationEnCours ? 'Validation…' : 'Viser le carnet'}
                                    </button>
                                ) : (
                                    <button
                                        type="button"
                                        onClick={() => telecharger(selection)}
                                        className="btn btn-accent"
                                    >
                                        <Download size={14} aria-hidden="true" />
                                        Télécharger pour signature
                                    </button>
                                )}
                            </div>

                            <p className="text-xs text-[var(--text-muted)]">
                                Si l'agent consigne une activité après votre visa, le carnet
                                repasse « non validé » et vous est présenté de nouveau.
                            </p>
                        </div>
                    )}
                </section>
            </div>
        </div>
    )
}
