import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { Dices } from 'lucide-react'

import { evaluationsApi, messageErreurApi, questionsApi } from '../../api'
import PageHeader from '../../components/ui/PageHeader'
import type {
    EnumerationsEvaluations,
    Evaluation,
    StatistiquesBanque,
    TypeEvaluation,
} from '../../types'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDateHeure } from '../../utils/dates'

/**
 * UC14 — Générer une évaluation (DS08).
 *
 * L'évaluateur paramètre le type, la difficulté, le nombre de questions et le
 * créneau ; le serveur tire au sort parmi les questions **actives** et crée
 * l'évaluation.
 *
 * RG21 — le tirage est sans remise **à l'intérieur d'une même évaluation** :
 * une question n'y figure pas deux fois. Elle reste dans la banque et peut
 * être retirée dans l'évaluation suivante. Rien, dans le tirage, ne désactive
 * une question : seules la retirent une désactivation explicite ou une
 * nouvelle version (RG11).
 *
 * RG4 — pour une évaluation d'essai, le tirage couvre les trois parties.
 * RG21 — une banque insuffisante donne une erreur explicite, et **aucune
 * évaluation n'est créée**.
 */
/**
 * Format retenu par l'unité : cent questions par évaluation.
 *
 * Le dossier ne fixe pas ce nombre — RG4 n'impose que la couverture des trois
 * parties, et RG21 que le tirage se fasse sans remise. C'est donc une valeur
 * par défaut, modifiable à chaque tirage, et non une règle de gestion. Le
 * semis de démonstration retient la même (`QUESTIONS_PAR_EVALUATION`).
 */
const QUESTIONS_PAR_EVALUATION = 100

export default function PageGenerationEvaluation() {
    const [evaluations, setEvaluations] = useState<Evaluation[]>([])
    const [statistiques, setStatistiques] = useState<StatistiquesBanque | null>(null)
    const [enumerations, setEnumerations] = useState<EnumerationsEvaluations | null>(null)
    const [apercu, setApercu] = useState<Evaluation | null>(null)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enCours, setEnCours] = useState(false)
    const [typeChoisi, setTypeChoisi] = useState<TypeEvaluation>('qualification')

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const [liste, stats] = await Promise.all([
                evaluationsApi.lister(),
                questionsApi.statistiques(),
            ])
            setEvaluations(liste.data.results ?? [])
            setStatistiques(stats.data)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [])

    useEffect(() => {
        void charger()
        questionsApi
            .enumerations()
            .then((r) => setEnumerations(r.data))
            .catch(() => undefined)
    }, [charger])

    async function generer(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const donnees = new FormData(evenement.currentTarget)
        const difficulte = donnees.get('difficulte')

        setErreur(null)
        setMessage(null)
        setApercu(null)
        setEnCours(true)
        try {
            const reponse = await evaluationsApi.generer({
                type: donnees.get('type') as TypeEvaluation,
                nombreQuestions: Number(donnees.get('nombreQuestions')),
                difficulte: difficulte ? Number(difficulte) : null,
                dateHeureDebut: new Date(String(donnees.get('dateHeureDebut'))).toISOString(),
                dateHeureFin: new Date(String(donnees.get('dateHeureFin'))).toISOString(),
                intitule: String(donnees.get('intitule') ?? ''),
                dureeMinutes: Number(donnees.get('dureeMinutes') || 60),
            })
            setApercu(reponse.data)
            setMessage(
                `Évaluation générée : ${reponse.data.nombreQuestions} questions tirées.`,
            )
            await charger()
        } catch (exception) {
            // RG21 — la banque est insuffisante : rien n'a été créé.
            setErreur(messageErreurApi(exception))
        } finally {
            setEnCours(false)
        }
    }

    const minimumEssai = typeChoisi === 'essai'

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Générer une évaluation"
                icone={Dices}
                sousTitre="Tirage aléatoire parmi les questions actives, qui restent dans la banque"
                fil={[{ label: 'Évaluations' }, { label: "Générer une évaluation" }]}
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

            {statistiques && (
                <section className="card">
                    <h2 className="text-sm font-medium text-[var(--text)] mb-2">
                        État de la banque
                    </h2>
                    <div className="flex flex-wrap gap-4 text-sm">
                        <span className="font-semibold text-[var(--text-strong)]">
                            {statistiques.totalActives} questions actives
                        </span>
                        {Object.entries(statistiques.parType).map(([cle, valeur]) => (
                            <span key={cle} className="text-[var(--text-muted)]">
                                {valeur.libelle} : <strong>{valeur.total}</strong>
                            </span>
                        ))}
                    </div>
                    {minimumEssai && (
                        <p className="text-xs text-[var(--text-muted)] mt-2">
                            Une évaluation d'essai puise dans les trois parties :
                            le tirage échoue si l'une d'elles est trop pauvre.
                        </p>
                    )}
                </section>
            )}

            <form onSubmit={generer} className="card space-y-4">
                <h2 className="text-lg font-semibold text-[var(--text-strong)]">Paramètres du tirage</h2>

                <div className="grid gap-4 sm:grid-cols-3">
                    <div>
                        <label htmlFor="type" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Type <span className="text-refus-600">*</span>
                        </label>
                        <select
                            id="type" name="type" required value={typeChoisi}
                            onChange={(e) => setTypeChoisi(e.target.value as TypeEvaluation)}
                            className="w-full form-control"
                        >
                            {enumerations?.typesEvaluation.map((type) => (
                                <option key={type.valeur} value={type.valeur}>{type.libelle}</option>
                            ))}
                        </select>
                    </div>
                    <div>
                        <label
                            htmlFor="nombreQuestions"
                            className="block text-sm font-medium text-[var(--text)] mb-1"
                        >
                            Nombre de questions <span className="text-refus-600">*</span>
                        </label>
                        <input
                            id="nombreQuestions" name="nombreQuestions" type="number"
                            min={minimumEssai ? 3 : 1} defaultValue={QUESTIONS_PAR_EVALUATION} required
                            className="w-full form-control"
                        />
                        <p className="text-xs text-[var(--text-muted)] mt-1">
                            {minimumEssai
                                ? `Format de l'unité : ${QUESTIONS_PAR_EVALUATION} questions. `
                                  + 'au moins 3, réparties sur les trois parties.'
                                : `Format de l'unité : ${QUESTIONS_PAR_EVALUATION} questions.`}
                        </p>
                    </div>
                    <div>
                        <label htmlFor="difficulte" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Difficulté
                        </label>
                        <select
                            id="difficulte" name="difficulte"
                            className="w-full form-control"
                        >
                            <option value="">Tous niveaux</option>
                            {[1, 2, 3, 4, 5].map((niveau) => (
                                <option key={niveau} value={niveau}>{niveau}</option>
                            ))}
                        </select>
                    </div>
                    <div>
                        <label
                            htmlFor="dateHeureDebut"
                            className="block text-sm font-medium text-[var(--text)] mb-1"
                        >
                            Ouverture <span className="text-refus-600">*</span>
                        </label>
                        <input
                            id="dateHeureDebut" name="dateHeureDebut"
                            type="datetime-local" required
                            className="w-full form-control"
                        />
                    </div>
                    <div>
                        <label
                            htmlFor="dateHeureFin"
                            className="block text-sm font-medium text-[var(--text)] mb-1"
                        >
                            Fermeture <span className="text-refus-600">*</span>
                        </label>
                        <input
                            id="dateHeureFin" name="dateHeureFin"
                            type="datetime-local" required
                            className="w-full form-control"
                        />
                        <p className="text-xs text-[var(--text-muted)] mt-1">
                            L'évaluation n'est accessible qu'entre ces deux heures.
                        </p>
                    </div>
                    <div>
                        <label htmlFor="intitule" className="block text-sm font-medium text-[var(--text)] mb-1">
                            Intitulé
                        </label>
                        <input
                            id="intitule" name="intitule" type="text"
                            className="w-full form-control"
                        />
                    </div>
                </div>

                <input type="hidden" name="dureeMinutes" value={60} />

                <button
                    type="submit"
                    disabled={enCours}
                    className="btn btn-primary"
                >
                    {enCours ? 'Tirage en cours…' :"Générer l'évaluation"}
                </button>
            </form>

            {/* ── Aperçu de l'évaluation générée (DS08) ────────────────── */}
            {apercu && (
                <section className="card">
                    <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                        Aperçu de l'évaluation générée
                    </h2>
                    <p className="text-sm text-[var(--text-muted)] mt-1">
                        {apercu.libelleType} · {apercu.nombreQuestions} questions ·
                        du {formaterDateHeure(apercu.dateHeureDebut)} au{' '}
                        {formaterDateHeure(apercu.dateHeureFin)}
                    </p>
                    <p className="text-sm text-[var(--text-muted)]">
                        Répartition :{' '}
                        {Object.entries(apercu.repartitionParType)
                            .map(([cle, nombre]) => `${cle} ${nombre}`)
                            .join(' · ')}
                    </p>
                    <ol className="mt-4 space-y-2 text-sm list-decimal list-inside">
                        {(apercu.questions ?? []).map((question) => (
                            <li key={question.id}>
                                {question.enonce}
                                <span className="text-[var(--text-muted)]">
                                    {' '}({question.libelleType}, difficulté {question.difficulte},
                                    v{question.version})
                                </span>
                            </li>
                        ))}
                    </ol>
                </section>
            )}

            {/* ── Évaluations existantes ───────────────────────────────── */}
            <section className="card card-flush overflow-x-auto">
                <h2 className="text-lg font-semibold text-[var(--text-strong)] px-4 pt-4">
                    Évaluations
                </h2>
                {chargement ? (
                    <p className="p-4 text-[var(--text-muted)]">Chargement…</p>
                ) : evaluations.length === 0 ? (
                    <EtatVide
                        titre="Aucune évaluation"
                        message="Réglez le type, le nombre de questions et le créneau ci-dessus. Le tirage échouera proprement si la banque est insuffisante."
                        icone={Dices}
                    />
                ) : (
                    <table className="table-admin mt-2">
                        <caption className="sr-only">Évaluations générées</caption>
                        <thead>
                            <tr>
                                <th scope="col" className="font-medium">Type</th>
                                <th scope="col" className="font-medium">Intitulé</th>
                                <th scope="col" className="font-medium">Créneau</th>
                                <th scope="col" className="font-medium">Questions</th>
                                <th scope="col" className="font-medium">Copies</th>
                                <th scope="col" className="font-medium">État</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--border)]">
                            {evaluations.map((evaluation) => (
                                <tr key={evaluation.id} className="hover:bg-[var(--surface-muted)]">
                                    <td>{evaluation.libelleType}</td>
                                    <td>{evaluation.intitule || '—'}</td>
                                    <td className="text-[var(--text-muted)]">
                                        {formaterDateHeure(evaluation.dateHeureDebut)}
                                        {' → '}
                                        {formaterDateHeure(evaluation.dateHeureFin)}
                                    </td>
                                    <td>{evaluation.nombreQuestions}</td>
                                    <td>{evaluation.nombreCopies}</td>
                                    <td>
                                        <span
                                            className={`badge ${
                                                evaluation.ouverte
                                                    ? 'badge-success'
                                                    : 'badge-gray'
                                            }`}
                                        >
                                            {evaluation.libelleEtat}
                                        </span>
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
