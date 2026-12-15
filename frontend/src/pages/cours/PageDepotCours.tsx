import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { coursApi, messageErreurApi } from '../../api'
import type { Cours } from '../../types'
import { TAILLE_MAX_FICHIER } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { CloudUpload } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
import { formaterDate } from '../../utils/dates'
import { formaterTaille } from '../../utils/fichiers'

/**
 * UC19 — Déposer un cours (DS18).
 *
 * RG24 — un fichier de plus de 5 Mo est refusé. Le contrôle est fait côté
 * serveur par le validateur du modèle ; il est doublé ici pour donner un
 * retour immédiat, sans jamais s'y substituer.
 */
export default function PageDepotCours() {
    const confirmer = useConfirmation()
    const [cours, setCours] = useState<Cours[]>([])
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [themes, setThemes] = useState<string[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [envoiEnCours, setEnvoiEnCours] = useState(false)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await coursApi.lister({
                page, page_size: LIGNES_PAR_PAGE,
            })
            setCours(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [page])

    useEffect(() => {
        void charger()
        coursApi
            .themes()
            .then((r) => setThemes(r.data))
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
            const reponse = await coursApi.deposer(donnees)
            setMessage(
                reponse.data.publie
                    ? `Cours « ${reponse.data.titre} » déposé et publié.`
                    : `Cours « ${reponse.data.titre} » déposé en brouillon : ` +
                      `il n'est pas encore visible par les agents.`,
            )
            formulaire.reset()
            await charger()
            coursApi.themes().then((r) => setThemes(r.data)).catch(() => undefined)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnvoiEnCours(false)
        }
    }

    async function basculerPublication(support: Cours) {
        setErreur(null)
        setMessage(null)
        try {
            await coursApi.modifier(support.id, { publie: !support.publie })
            setMessage(
                support.publie
                    ? `« ${support.titre} » est retiré de la consultation.`
                    : `« ${support.titre} » est publié.`,
            )
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    async function retirer(support: Cours) {
        if (!(await confirmer({
            titre: `Retirer le cours « ${support.titre} » ?`,
            consequence: 'Le support sera supprimé définitivement et ne sera plus '
                + 'accessible aux agents.',
            libelleAction: 'Retirer le cours',
            gravite: 'danger',
        }))) return
        setErreur(null)
        setMessage(null)
        try {
            await coursApi.retirer(support.id)
            setMessage('Cours retiré.')
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Dépôt des cours"
                icone={CloudUpload}
                sousTitre="Supports mis à disposition des agents, regroupés par thème"
                fil={[{ label: 'Suivi' }, { label: "Dépôt des cours" }]}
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
                <h2 className="text-lg font-semibold text-[var(--text-strong)]">Déposer un support</h2>

                <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                        <label htmlFor="titre" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Titre <span className="text-refus-600">*</span>
                        </label>
                        <input
                            id="titre" name="titre" type="text" required maxLength={200}
                            className="w-full form-control"
                        />
                    </div>
                    <div>
                        <label htmlFor="theme" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Thème <span className="text-refus-600">*</span>
                        </label>
                        <input
                            id="theme" name="theme" type="text" required list="themes-existants"
                            className="w-full form-control"
                            placeholder="Ex. Navigation aérienne"
                        />
                        <datalist id="themes-existants">
                            {themes.map((theme) => (
                                <option key={theme} value={theme} />
                            ))}
                        </datalist>
                        <p className="text-xs text-[var(--text-muted)] mt-1">
                            Le thème regroupe les cours dans l'écran de consultation.
                        </p>
                    </div>
                </div>

                <div>
                    <label htmlFor="contenu" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Présentation
                    </label>
                    <textarea
                        id="contenu" name="contenu" rows={3}
                        className="w-full form-control"
                        placeholder="Quelques lignes sur le contenu du support (facultatif)."
                    />
                </div>

                <div className="grid gap-4 sm:grid-cols-3 items-end">
                    <div>
                        <label htmlFor="fichier" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Fichier <span className="text-refus-600">*</span>
                        </label>
                        <input id="fichier" name="fichier" type="file" required className="w-full form-control" />
                    </div>
                    <div className="flex items-center gap-2 pb-2.5">
                        <input
                            id="publie" name="publie" type="checkbox" value="true" defaultChecked
                            className="h-4 w-4 rounded border-[var(--border-strong)]"
                        />
                        <label htmlFor="publie" className="text-sm text-[var(--text)]">
                            Publier immédiatement
                        </label>
                    </div>
                    <button
                        type="submit"
                        disabled={envoiEnCours}
                        className="btn btn-primary"
                    >
                        {envoiEnCours ? 'Dépôt…' : 'Déposer'}
                    </button>
                </div>
                {/* Sortie de la grille : dans une colonne, la mention décalait
                    le champ fichier par rapport aux deux autres, alignés sur
                    leur bas par `items-end`. */}
                <p className="form-hint">5 Mo au maximum par fichier.</p>
            </form>

            <section className="card card-flush overflow-x-auto">
                <h2 className="text-lg font-semibold text-[var(--text-strong)] px-5 pt-5">
                    Supports déposés
                </h2>
                {chargement ? (
                    <p className="p-5 text-[var(--text-muted)]">Chargement…</p>
                ) : cours.length === 0 ? (
                    <EtatVide
                        titre="Aucun support déposé"
                        message="Déposez un premier support avec le formulaire ci-dessus : il sera visible par tous les agents une fois publié."
                        icone={CloudUpload}
                    />
                ) : (
                    <table className="table-admin mt-3">
                        <caption className="sr-only">Cours déposés</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Thème</th>
                                <th scope="col" className="font-medium">Titre</th>
                                <th scope="col" className="font-medium">Fichier</th>
                                <th scope="col" className="font-medium">Déposé le</th>
                                <th scope="col" className="font-medium">État</th>
                                <th scope="col" className="font-medium">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {cours.map((support) => (
                                <tr key={support.id} className="hover:bg-[var(--surface-muted)]">
                                    <td className="text-[var(--text-muted)]">{support.theme}</td>
                                    <td className="font-medium text-[var(--text-strong)]">
                                        {support.titre}
                                    </td>
                                    <td>
                                        {support.urlTelechargement ? (
                                            <a
                                                href={support.urlTelechargement}
                                                target="_blank"
                                                rel="noreferrer"
                                                className="text-asecna-700 hover:underline"
                                            >
                                                {support.nomFichier}
                                            </a>
                                        ) : (
                                            '—'
                                        )}
                                        {support.tailleFichier ? (
                                            <span className="text-xs text-[var(--text-muted)] ml-2">
                                                {formaterTaille(support.tailleFichier)}
                                            </span>
                                        ) : null}
                                    </td>
                                    <td className="text-[var(--text-muted)]">
                                        {formaterDate(support.datePublication)}
                                    </td>
                                    <td>
                                        <span
                                            className={`badge ${
                                                support.publie
                                                    ? 'badge-success'
                                                    : 'badge-gray'
                                            }`}
                                        >
                                            {support.publie ? 'Publié' : 'Brouillon'}
                                        </span>
                                    </td>
                                    <td className="space-x-3 whitespace-nowrap">
                                        <button
                                            type="button"
                                            onClick={() => basculerPublication(support)}
                                            className="text-asecna-700 hover:underline"
                                        >
                                            {support.publie ? 'Retirer de la liste' : 'Publier'}
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => retirer(support)}
                                            className="text-refus-700 hover:underline"
                                        >
                                            Supprimer
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}

                <Pagination
                    total={total} page={page} parPage={LIGNES_PAR_PAGE}
                    onChange={setPage} libelle="support"
                />
            </section>
        </div>
    )
}
