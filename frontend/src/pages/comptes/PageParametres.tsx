import { useEffect, useState, type FormEvent } from 'react'
import { RotateCcw, SlidersHorizontal } from 'lucide-react'

import { messageErreurApi, parametresApi } from '../../api'
import type { Parametre } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import EtatVide from '../../components/ui/EtatVide'
import { useConfirmation } from '../../components/ui/confirmationContext'

/**
 * Paramétrage de l'application — réservé à l'administrateur.
 *
 * Les valeurs métier — seuil de réussite, durée de la période d'essai,
 * périodicité du maintien — étaient écrites dans le code : les réviser
 * demandait un redéploiement. Elles se règlent ici, et le serveur en contrôle
 * les bornes : un seuil de réussite à zéro viderait la règle de son sens.
 *
 * Tant qu'un paramètre n'a pas été réglé, il vaut la valeur par défaut du
 * projet ; « Rétablir » efface le réglage et l'y ramène.
 *
 * Le nombre de renouvellements de la période d'essai ne figure pas ici : il
 * est inscrit dans une contrainte de base de données, qu'un réglage ne
 * changerait pas. L'écran le dit, plutôt que de laisser chercher.
 */
export default function PageParametres() {
    const confirmer = useConfirmation()
    const [parametres, setParametres] = useState<Parametre[]>([])
    const [saisies, setSaisies] = useState<Record<string, string>>({})
    const [chargement, setChargement] = useState(true)
    const [enCours, setEnCours] = useState(false)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    function appliquer(resultats: Parametre[]) {
        setParametres(resultats)
        setSaisies(Object.fromEntries(resultats.map((p) => [p.cle, p.valeur])))
    }

    /**
     * Ramène les champs aux valeurs réellement enregistrées.
     *
     * Sans cela, refuser la confirmation laissait la valeur saisie à l'écran :
     * on tapait 75, on se ravisait, et le champ continuait d'afficher 75 alors
     * que le seuil en vigueur valait toujours 70. L'écran montrait une valeur
     * qui ne s'appliquait pas — et les corrections suivantes se faisaient sur
     * l'ancienne, sans que personne le sache.
     */
    function annulerLesSaisies() {
        setSaisies(Object.fromEntries(parametres.map((p) => [p.cle, p.valeur])))
    }

    async function charger() {
        setChargement(true)
        try {
            const reponse = await parametresApi.lister()
            appliquer(reponse.data.resultats ?? [])
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }

    useEffect(() => {
        void charger()
    }, [])

    /** Les seules clés réellement modifiées partent au serveur. */
    const modifies = parametres.filter((p) => (saisies[p.cle] ?? p.valeur) !== p.valeur)

    async function soumettre(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        if (modifies.length === 0) return

        if (!(await confirmer({
            titre: `Appliquer ${modifies.length} réglage${modifies.length > 1 ? 's' : ''} ?`,
            consequence: 'Ces valeurs s’appliquent immédiatement à tous les agents : '
                + 'échéances recalculées, seuil de réussite des prochaines corrections. '
                + 'Les résultats déjà prononcés ne sont pas revus.',
            libelleAction: 'Appliquer',
        }))) {
            annulerLesSaisies()
            setMessage(null)
            setErreur(null)
            return
        }

        setEnCours(true)
        setErreur(null)
        setMessage(null)
        try {
            const reponse = await parametresApi.regler(
                Object.fromEntries(modifies.map((p) => [p.cle, saisies[p.cle]])),
            )
            appliquer(reponse.data.resultats ?? [])
            setMessage(
                `${modifies.length} paramètre${modifies.length > 1 ? 's' : ''} `
                + `enregistré${modifies.length > 1 ? 's' : ''}.`,
            )
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnCours(false)
        }
    }

    async function retablir(parametre: Parametre) {
        if (!(await confirmer({
            titre: `Rétablir « ${parametre.libelle} » ?`,
            consequence: `Le paramètre reprend sa valeur par défaut : `
                + `${parametre.defaut} ${parametre.unite}`.trim() + '.',
            libelleAction: 'Rétablir',
        }))) return

        setErreur(null)
        setMessage(null)
        try {
            const reponse = await parametresApi.reinitialiser(parametre.cle)
            appliquer(reponse.data.resultats ?? [])
            setMessage(`« ${parametre.libelle} » est revenu à sa valeur par défaut.`)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Paramétrage"
                icone={SlidersHorizontal}
                sousTitre="Valeurs métier réglables sans redéploiement"
                fil={[{ label: 'Administration' }, { label: 'Paramétrage' }]}
            />

            {message && <p className="alerte alerte-succes">{message}</p>}
            {erreur && <p role="alert" className="alerte alerte-erreur">{erreur}</p>}

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : parametres.length === 0 ? (
                <EtatVide
                    icone={SlidersHorizontal}
                    titre="Aucun paramètre"
                    message="Le catalogue des paramètres réglables est vide."
                    encadre
                />
            ) : (
                <form onSubmit={soumettre} className="space-y-4">
                    <div className="card card-flush overflow-x-auto">
                        <table className="table-admin">
                            <caption className="sr-only">
                                Paramètres de l’application
                            </caption>
                            <thead>
                                <tr>
                                    <th scope="col" className="font-medium">Paramètre</th>
                                    <th scope="col" className="font-medium">Valeur</th>
                                    <th scope="col" className="font-medium">Par défaut</th>
                                    <th scope="col" className="font-medium">Dernier réglage</th>
                                    <th scope="col" className="font-medium">
                                        <span className="sr-only">Actions</span>
                                    </th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[var(--border)]">
                                {parametres.map((parametre) => (
                                    <tr key={parametre.cle}>
                                        <td className="align-top">
                                            <label
                                                htmlFor={`parametre-${parametre.cle}`}
                                                className="font-medium text-[var(--text-strong)]"
                                            >
                                                {parametre.libelle}
                                            </label>
                                            <p className="text-sm text-[var(--text-muted)] mt-0.5 max-w-prose">
                                                {parametre.aide}
                                            </p>
                                        </td>
                                        <td className="align-top whitespace-nowrap">
                                            <div className="flex items-center gap-2">
                                                <input
                                                    id={`parametre-${parametre.cle}`}
                                                    type="number"
                                                    inputMode="decimal"
                                                    step={parametre.decimal ? '0.01' : '1'}
                                                    min={parametre.minimum}
                                                    max={parametre.maximum}
                                                    value={saisies[parametre.cle] ?? parametre.valeur}
                                                    onChange={(evenement) => setSaisies({
                                                        ...saisies,
                                                        [parametre.cle]: evenement.target.value,
                                                    })}
                                                    className="form-control w-28"
                                                    aria-describedby={`bornes-${parametre.cle}`}
                                                />
                                                <span className="text-sm text-[var(--text-muted)]">
                                                    {parametre.unite}
                                                </span>
                                            </div>
                                            <p
                                                id={`bornes-${parametre.cle}`}
                                                className="form-hint mt-1"
                                            >
                                                De {parametre.minimum} à {parametre.maximum}
                                            </p>
                                        </td>
                                        <td className="align-top whitespace-nowrap text-[var(--text-muted)]">
                                            {parametre.defaut} {parametre.unite}
                                        </td>
                                        <td className="align-top text-sm text-[var(--text-muted)]">
                                            {parametre.personnalise ? (
                                                <>
                                                    {parametre.modifiePar ?? 'Auteur inconnu'}
                                                    {parametre.dateModification && (
                                                        <span className="block">
                                                            le {new Date(parametre.dateModification)
                                                                .toLocaleDateString('fr-FR')}
                                                        </span>
                                                    )}
                                                </>
                                            ) : (
                                                <span className="badge badge-gray">
                                                    Valeur par défaut
                                                </span>
                                            )}
                                        </td>
                                        <td className="align-top text-right">
                                            {parametre.personnalise && (
                                                <button
                                                    type="button"
                                                    onClick={() => void retablir(parametre)}
                                                    className="btn btn-ghost btn-sm"
                                                >
                                                    <RotateCcw size={16} aria-hidden="true" />
                                                    Rétablir
                                                </button>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    <div className="flex items-center justify-between gap-4 flex-wrap">
                        <p className="text-sm text-[var(--text-muted)] max-w-prose">
                            Le nombre de renouvellements de la période d’essai ne se règle
                            pas ici : il est inscrit dans une contrainte de la base de
                            données, qu’un réglage ne changerait pas. Sa révision demande
                            une migration.
                        </p>
                        <button
                            type="submit"
                            disabled={enCours || modifies.length === 0}
                            className="btn btn-primary shrink-0"
                        >
                            {enCours
                                ? 'Enregistrement…'
                                : modifies.length === 0
                                    ? 'Aucune modification'
                                    : `Appliquer ${modifies.length} réglage${modifies.length > 1 ? 's' : ''}`}
                        </button>
                    </div>
                </form>
            )}
        </div>
    )
}
