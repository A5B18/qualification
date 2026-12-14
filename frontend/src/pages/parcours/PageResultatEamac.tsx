import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { formationsApi, messageErreurApi } from '../../api'
import type { Formation } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { BadgeCheck } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDate, formaterPeriode } from '../../utils/dates'

/**
 * UC11 — Enregistrer le résultat de qualification EAMAC (DS06).
 *
 * L'évaluateur saisit le résultat d'un stage qualifiant. Si l'agent est admis,
 * le serveur crée la Qualification et calcule l'échéance de maintien
 * (RG20 : obtention + 2 ans), puis l'écran l'affiche.
 */
export default function PageResultatEamac() {
    const [formations, setFormations] = useState<Formation[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            // L'écran scinde une seule requête en deux tableaux — en attente
            // de résultat, et déjà qualifiées. Paginé par vingt, il aurait
            // perdu les stages suivants **sans rien afficher** : la
            // troncature se serait vue à l'usage, des mois plus tard.
            const reponse = await formationsApi.lister({
                type: 'stageQualifiant', page_size: 200,
            })
            setFormations(reponse.data.results ?? [])
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [])

    useEffect(() => {
        void charger()
    }, [charger])

    const enAttente = formations.filter((f) => f.qualificationId === null)
    const qualifiees = formations.filter((f) => f.qualificationId !== null)

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Résultats de qualification EAMAC"
                icone={BadgeCheck}
                sousTitre="Si l'agent est admis, la qualification est créée et son échéance de maintien calculée"
                fil={[{ label: 'Parcours' }, { label: "Résultats de qualification EAMAC" }]}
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

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : (
                <>
                    <section className="space-y-4">
                        <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                            Stages qualifiants en attente de résultat
                        </h2>
                        {enAttente.length === 0 ? (
                            <EtatVide
                                titre="Aucun stage en attente"
                                message="Les stages qualifiants dont le résultat reste à saisir apparaîtront ici."
                                icone={BadgeCheck}
                                encadre
                            />
                        ) : (
                            enAttente.map((formation) => (
                                <FicheResultat
                                    key={formation.id}
                                    formation={formation}
                                    surSucces={(texte) => {
                                        setMessage(texte)
                                        setErreur(null)
                                        void charger()
                                    }}
                                    surErreur={(texte) => {
                                        setErreur(texte)
                                        setMessage(null)
                                    }}
                                />
                            ))
                        )}
                    </section>

                    {qualifiees.length > 0 && (
                        <section>
                            <h2 className="text-lg font-semibold text-[var(--text-strong)] mb-3">
                                Qualifications déjà enregistrées
                            </h2>
                            <div className="card card-flush overflow-x-auto">
                                <table className="table-admin">
                                    <caption className="sr-only">Qualifications enregistrées</caption>
                                    <thead>
                                        <tr>
                                            <th scope="col" className="font-medium">Agent</th>
                                            <th scope="col" className="font-medium">Intitulé</th>
                                            <th scope="col" className="font-medium">Période</th>
                                            <th scope="col" className="font-medium">Résultat</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-[var(--border)]">
                                        {qualifiees.map((formation) => (
                                            <tr key={formation.id} className="hover:bg-[var(--surface-muted)]">
                                                <td>
                                                    {formation.agentDetail?.nomComplet}
                                                </td>
                                                <td>{formation.intitule}</td>
                                                <td className="text-[var(--text-muted)]">
                                                    {formaterPeriode(formation.dateDebut, formation.dateFin)}
                                                </td>
                                                <td className="text-succes-700">Admis</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </section>
                    )}
                </>
            )}
        </div>
    )
}

function FicheResultat({
    formation,
    surSucces,
    surErreur,
}: {
    formation: Formation
    surSucces: (message: string) => void
    surErreur: (message: string) => void
}) {
    const confirmer = useConfirmation()
    const [enCours, setEnCours] = useState(false)

    async function enregistrer(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const donnees = new FormData(evenement.currentTarget)
        const admis = donnees.get('resultat') === 'admis'

        // UC11 — un résultat admis crée la qualification et son échéance de
        // maintien à deux ans (RG20) : c'est un droit qui s'ouvre.
        if (!(await confirmer({
            titre: admis ? 'Enregistrer une admission ?' : 'Enregistrer un échec ?',
            message: `${formation.agentDetail?.nomComplet ?? "L'agent"} — `
                + `${formation.intitule}.`,
            consequence: admis
                ? 'La qualification sera créée, avec une échéance de maintien à '
                  + 'deux ans.'
                : "Aucune qualification ne sera créée pour cette formation.",
            libelleAction: 'Enregistrer le résultat',
            gravite: admis ? 'normal' : 'avertissement',
        }))) return

        setEnCours(true)
        try {
            const reponse = await formationsApi.enregistrerResultat(formation.id, {
                resultat: admis,
                dateObtention: (donnees.get('dateObtention') as string) || undefined,
            })
            const qualification = reponse.data.qualification
            surSucces(
                qualification
                    ? `Agent admis. Qualification créée : maintien dû le ${formaterDate(qualification.dateEcheanceMaintien)}.`
                    : 'Résultat « non admis » enregistré.',
            )
        } catch (exception) {
            surErreur(messageErreurApi(exception))
        } finally {
            setEnCours(false)
        }
    }

    return (
        <article className="card">
            <header>
                <h3 className="font-semibold text-[var(--text-strong)]">
                    {formation.agentDetail?.nomComplet}
                </h3>
                <p className="text-sm text-[var(--text-muted)]">
                    {formation.intitule} · {formaterPeriode(formation.dateDebut, formation.dateFin)}
                </p>
            </header>

            <form onSubmit={enregistrer} className="mt-4 grid gap-3 sm:grid-cols-3 items-end">
                <fieldset>
                    <legend className="block text-sm font-medium text-[var(--text)] mb-1">
                        Résultat <span className="text-refus-600">*</span>
                    </legend>
                    <div className="flex gap-4 text-sm">
                        <label className="flex items-center gap-2">
                            <input type="radio" name="resultat" value="admis" required />
                            Admis
                        </label>
                        <label className="flex items-center gap-2">
                            <input type="radio" name="resultat" value="nonAdmis" />
                            Non admis
                        </label>
                    </div>
                </fieldset>
                <div>
                    <label
                        htmlFor={`dateObtention-${formation.id}`}
                        className="block text-sm font-medium text-[var(--text)] mb-1"
                    >
                        Date d'obtention
                    </label>
                    <input
                        id={`dateObtention-${formation.id}`} name="dateObtention" type="date"
                        defaultValue={formation.dateFin ?? ''}
                        className="w-full form-control"
                    />
                </div>
                <button
                    type="submit"
                    disabled={enCours}
                    className="btn btn-primary"
                >
                    {enCours ? 'Enregistrement…' : 'Enregistrer le résultat'}
                </button>
            </form>
        </article>
    )
}
