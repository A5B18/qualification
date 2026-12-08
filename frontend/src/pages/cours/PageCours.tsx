import { useEffect, useMemo, useState } from 'react'

import { coursApi, messageErreurApi } from '../../api'
import type { GroupeCours } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { BookOpen, Download } from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDate } from '../../utils/dates'
import { formaterTaille } from '../../utils/fichiers'
import type { Cours } from '../../types'

/**
 * UC20 — Consulter les cours : « liste par thème et téléchargement ».
 *
 * Les supports sont regroupés par thème, comme le prévoit la conception ; un
 * agent ne voit que les cours publiés (le filtrage est fait côté serveur).
 *
 * Le fichier n'est pas ouvert depuis MEDIA_URL : ce chemin n'est pas exposé
 * en exploitation. Le téléchargement passe par l'API, qui contrôle d'abord le
 * droit d'accès — un brouillon n'est atteignable que par son instructeur.
 */
export default function PageCours() {
    const [groupes, setGroupes] = useState<GroupeCours[]>([])
    const [themeChoisi, setThemeChoisi] = useState('')
    const [recherche, setRecherche] = useState('')
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enCours, setEnCours] = useState<number | null>(null)

    async function telecharger(support: Cours) {
        setEnCours(support.id)
        setErreur(null)
        setMessage(null)
        try {
            const nom = await coursApi.telecharger(
                support.id, support.nomFichier ?? undefined,
            )
            setMessage(`« ${nom} » téléchargé.`)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnCours(null)
        }
    }

    useEffect(() => {
        coursApi
            .parTheme()
            .then((reponse) => setGroupes(reponse.data))
            .catch((exception) => setErreur(messageErreurApi(exception)))
            .finally(() => setChargement(false))
    }, [])

    const groupesAffiches = useMemo(() => {
        const terme = recherche.trim().toLowerCase()
        return groupes
            .filter((groupe) => !themeChoisi || groupe.theme === themeChoisi)
            .map((groupe) => ({
                ...groupe,
                cours: groupe.cours.filter(
                    (support) =>
                        !terme ||
                        support.titre.toLowerCase().includes(terme) ||
                        support.contenu.toLowerCase().includes(terme),
                ),
            }))
            .filter((groupe) => groupe.cours.length > 0)
    }, [groupes, themeChoisi, recherche])

    const total = groupesAffiches.reduce((somme, groupe) => somme + groupe.cours.length, 0)

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Cours et supports"
                icone={BookOpen}
                sousTitre="UC20 — supports déposés par les instructeurs, regroupés par thème"
                fil={[{ label: 'Suivi' }, { label: "Cours et supports" }]}
            />

            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            {message && (
                <p role="status" className="alerte alerte-succes">
                    {message}
                </p>
            )}

            <div className="card grid gap-4 sm:grid-cols-3 items-end">
                <div>
                    <label htmlFor="theme" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Thème
                    </label>
                    <select
                        id="theme"
                        value={themeChoisi}
                        onChange={(evenement) => setThemeChoisi(evenement.target.value)}
                        className="w-full form-control"
                    >
                        <option value="">Tous les thèmes</option>
                        {groupes.map((groupe) => (
                            <option key={groupe.theme} value={groupe.theme}>
                                {groupe.theme} ({groupe.cours.length})
                            </option>
                        ))}
                    </select>
                </div>
                <div className="sm:col-span-2">
                    <label htmlFor="recherche" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Rechercher
                    </label>
                    <input
                        id="recherche"
                        type="search"
                        value={recherche}
                        onChange={(evenement) => setRecherche(evenement.target.value)}
                        placeholder="Titre ou présentation du support"
                        className="w-full form-control"
                    />
                </div>
            </div>

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : groupesAffiches.length === 0 ? (
                <EtatVide
                    titre="Aucun cours trouvé"
                    message="Essayez un autre terme, ou choisissez « Tous les thèmes »."
                    icone={BookOpen}
                encadre
                />
            ) : (
                <>
                    <p className="text-sm text-[var(--text-muted)]">
                        {total} support{total > 1 ? 's' : ''} dans{' '}
                        {groupesAffiches.length} thème{groupesAffiches.length > 1 ? 's' : ''}.
                    </p>
                    <div className="space-y-6">
                        {groupesAffiches.map((groupe) => (
                            <section key={groupe.theme} className="card card-flush">
                                <h2 className="card-head card-title">{groupe.theme}</h2>
                                <ul className="divide-y divide-[var(--border)]">
                                    {groupe.cours.map((support) => (
                                        <li key={support.id} className="px-5 py-4">
                                            <div className="flex flex-wrap items-start justify-between gap-3">
                                                <div className="min-w-0">
                                                    <h3 className="font-medium text-[var(--text-strong)]">
                                                        {support.titre}
                                                    </h3>
                                                    {support.contenu && (
                                                        <p className="text-sm text-[var(--text-muted)] mt-1 whitespace-pre-line">
                                                            {support.contenu}
                                                        </p>
                                                    )}
                                                    <p className="text-xs text-[var(--text-muted)] mt-1">
                                                        Déposé le{' '}
                                                        {formaterDate(support.datePublication)}
                                                        {support.instructeurDetail
                                                            ? ` par ${support.instructeurDetail.nomComplet}`
                                                            : ''}
                                                        {support.tailleFichier
                                                            ? ` · ${formaterTaille(support.tailleFichier)}`
                                                            : ''}
                                                        {!support.publie ? ' · brouillon' : ''}
                                                    </p>
                                                </div>
                                                {support.telechargeable ? (
                                                    <button
                                                        type="button"
                                                        onClick={() => telecharger(support)}
                                                        disabled={enCours === support.id}
                                                        className="shrink-0 btn btn-accent btn-sm"
                                                    >
                                                        <Download size={16} aria-hidden="true" />
                                                        {enCours === support.id
                                                            ? 'Téléchargement…'
                                                            : 'Télécharger'}
                                                    </button>
                                                ) : (
                                                    <span className="shrink-0 badge badge-gray">
                                                        Aucun fichier joint
                                                    </span>
                                                )}
                                            </div>
                                        </li>
                                    ))}
                                </ul>
                            </section>
                        ))}
                    </div>
                </>
            )}
        </div>
    )
}
