import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'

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
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'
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
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [statistiques, setStatistiques] = useState<StatistiquesBanque | null>(null)
    const [enumerations, setEnumerations] = useState<EnumerationsEvaluations | null>(null)
    const [apercu, setApercu] = useState<Evaluation | null>(null)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enCours, setEnCours] = useState(false)
    const [typeChoisi, setTypeChoisi] = useState<TypeEvaluation>('qualification')
    // RG23 — le créneau *est* la durée de l'épreuve : l'écran de composition
    // décompte jusqu'à l'heure de fermeture, et le serveur soumet d'office les
    // copies qui la dépassent. L'évaluateur règle donc ici le temps dont
    // disposeront les agents, et il doit le voir pendant qu'il le règle.
    const [debut, setDebut] = useState('')
    const [fin, setFin] = useState('')

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const [liste, stats] = await Promise.all([
                evaluationsApi.lister({ page, page_size: LIGNES_PAR_PAGE }),
                questionsApi.statistiques(),
            ])
            setEvaluations(liste.data.results ?? [])
            setTotal(liste.data.count ?? 0)
            setStatistiques(stats.data)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [page])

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

    const dureeCreneau = useMemo(() => {
        if (!debut || !fin) return null
        const minutes = Math.round(
            (new Date(fin).getTime() - new Date(debut).getTime()) / 60_000,
        )
        return Number.isFinite(minutes) ? minutes : null
    }, [debut, fin])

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
                            value={debut}
                            onChange={(evenement) => setDebut(evenement.target.value)}
                            className="w-full form-control"
                        />
                        <p className="text-xs text-[var(--text-muted)] mt-1">
                            Avant cette heure, le sujet reste fermé.
                        </p>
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
                            min={debut || undefined}
                            value={fin}
                            onChange={(evenement) => setFin(evenement.target.value)}
                            className="w-full form-control"
                            aria-describedby="duree-creneau"
                        />
                        <p
                            id="duree-creneau"
                            className={`text-xs mt-1 ${
                                dureeCreneau !== null && dureeCreneau <= 0
                                    ? 'text-refus-700'
                                    : 'text-[var(--text-muted)]'
                            }`}
                        >
                            {dureeCreneau === null
                                ? "L'évaluation n'est accessible qu'entre ces deux heures."
                                : dureeCreneau <= 0
                                    ? 'La fermeture doit être postérieure à '
                                      + "l'ouverture."
                                    : `Les agents disposeront de ${formaterDureeCreneau(dureeCreneau)}.`}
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

                <Pagination
                    total={total} page={page} parPage={LIGNES_PAR_PAGE}
                    onChange={setPage} libelle="évaluation"
                />
            </section>
        </div>
    )
}

/**
 * Une durée de créneau, en clair.
 *
 * « 90 » ne dit rien à l'œil ; « 1 h 30 » se lit. Au-delà d'un jour, les
 * heures seules deviendraient illisibles — un créneau ouvert une semaine se
 * règle, et s'annonce, en jours.
 */
function formaterDureeCreneau(minutes: number): string {
    const jours = Math.floor(minutes / 1440)
    const heures = Math.floor((minutes % 1440) / 60)
    const reste = minutes % 60

    const morceaux: string[] = []
    if (jours) morceaux.push(`${jours}\u00a0j`)
    if (heures) morceaux.push(`${heures}\u00a0h`)
    // Après des heures, les minutes se lisent nues : l'usage écrit
    // « 2 h 30 », jamais « 2 h 30 min ». Seules, elles gardent leur unité.
    if (reste) morceaux.push(heures ? String(reste).padStart(2, '0') : `${reste}\u00a0min`)
    if (morceaux.length === 0) morceaux.push('0\u00a0min')
    return morceaux.join('\u00a0')
}
