import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { messageErreurApi, questionsApi } from '../../api'
import type {
    EnumerationsEvaluations,
    PropositionSaisie,
    Question,
    StatistiquesBanque,
    TypeQuestion,
} from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import Jauge, { type TonJauge } from '../../components/ui/Jauge'
import Accordeon from '../../components/ui/Accordeon'
import { Library } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { LIGNES_PAR_PAGE } from '../../components/ui/Pagination'

const PROPOSITIONS_VIDES: PropositionSaisie[] = [
    { texte: '', estCorrecte: true },
    { texte: '', estCorrecte: false },
]

/**
 * UC13 — Gérer la banque de questions (DS07).
 *
 * RG11 — la difficulté va de 1 à 5, et **modifier une question déjà utilisée
 * ne l'écrase pas** : le serveur crée une nouvelle version et désactive
 * l'ancienne, pour que les copies déjà composées restent inchangées. L'écran
 * prévient l'évaluateur avant l'enregistrement, puis annonce la version créée.
 *
 * UC13 — une question comporte au moins deux propositions, dont au moins une
 * correcte.
 */
/**
 * Cible indicative par partie, pour la jauge.
 *
 * Ce n'est pas une règle du dossier : RG4 impose les trois parties, RG21
 * refuse un tirage trop grand, mais aucun minimum n'est fixé. Dix questions
 * par partie permettent de tirer une évaluation de trente sans répétition —
 * c'est le repère retenu pour la jauge, et rien d'autre ne s'y adosse.
 */
const CIBLE_PAR_PARTIE = 10

export default function PageBanqueQuestions() {
    const confirmer = useConfirmation()
    const [questions, setQuestions] = useState<Question[]>([])
    const [statistiques, setStatistiques] = useState<StatistiquesBanque | null>(null)
    const [enumerations, setEnumerations] = useState<EnumerationsEvaluations | null>(null)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [enEdition, setEnEdition] = useState<Question | null>(null)
    const [formulaireOuvert, setFormulaireOuvert] = useState(false)

    // La banque dépasse le millier de questions : l'API les sert par pages de
    // vingt, et l'écran doit donner le moyen d'aller au-delà de la première.
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)

    /**
     * Changer un filtre ramène à la première page : rester à la page 40 après
     * avoir filtré sur trois résultats afficherait une liste vide.
     */
    function filtrer<T>(poser: (valeur: T) => void) {
        return (valeur: T) => {
            poser(valeur)
            setPage(1)
        }
    }

    const [recherche, setRecherche] = useState('')
    const [filtreType, setFiltreType] = useState('')
    const [filtreDifficulte, setFiltreDifficulte] = useState('')
    const [filtreActive, setFiltreActive] = useState<'true' | 'false' | 'toutes'>('true')

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await questionsApi.lister({
                recherche: recherche || undefined,
                type: (filtreType || undefined) as TypeQuestion | undefined,
                difficulte: filtreDifficulte ? Number(filtreDifficulte) : undefined,
                active: filtreActive,
                page_size: LIGNES_PAR_PAGE,
                page,
            })
            setQuestions(reponse.data.results ?? [])
            setTotal(reponse.data.count ?? 0)
            const stats = await questionsApi.statistiques()
            setStatistiques(stats.data)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [recherche, filtreType, filtreDifficulte, filtreActive, page])

    useEffect(() => {
        void charger()
    }, [charger])

    useEffect(() => {
        questionsApi
            .enumerations()
            .then((r) => setEnumerations(r.data))
            .catch(() => undefined)
    }, [])

    async function basculerActivation(question: Question) {
        // RG11 — une question retirée n'est jamais supprimée : elle sort du
        // tirage mais reste attachée aux copies déjà composées.
        if (!(await confirmer({
            titre: question.active
                ? 'Retirer cette question de la banque ?'
                : 'Remettre cette question dans la banque ?',
            message: question.enonce.length > 120
                ? question.enonce.slice(0, 120) + '…'
                : question.enonce,
            consequence: question.active
                ? 'Elle ne sera plus tirée dans les nouvelles évaluations, mais '
                  + 'reste attachée aux copies déjà composées.'
                : 'Elle redeviendra tirable dans les nouvelles évaluations.',
            libelleAction: question.active ? 'Retirer' : 'Remettre',
            gravite: question.active ? 'avertissement' : 'normal',
        }))) return

        setErreur(null)
        setMessage(null)
        try {
            if (question.active) {
                await questionsApi.desactiver(question.id)
                setMessage('Question retirée de la banque active.')
            } else {
                await questionsApi.reactiver(question.id)
                setMessage('Question remise dans la banque active.')
            }
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Banque de questions"
                icone={Library}
                sousTitre="Trois parties, difficulté de 1 à 5, versions"
                fil={[{ label: 'Évaluations' }, { label: 'Banque de questions' }]}
                actions={
                    <button
                        type="button"
                        onClick={() => {
                            setEnEdition(null)
                            setFormulaireOuvert((ouvert) => !ouvert)
                        }}
                        className="btn btn-primary"
                    >
                        {formulaireOuvert && !enEdition ? 'Fermer le formulaire' : 'Nouvelle question'}
                    </button>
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

            {statistiques && (
                <section className="card" aria-labelledby="titre-banque">
                    <div className="flex flex-wrap items-baseline justify-between gap-2 mb-4">
                        <h2 id="titre-banque" className="card-title">État de la banque</h2>
                        <p className="text-sm text-[var(--admin-muted)]">
                            <strong className="text-[var(--admin-text)]">
                                {statistiques.totalActives}
                            </strong>{' '}
                            question{statistiques.totalActives > 1 ? 's' : ''} active
                            {statistiques.totalActives > 1 ? 's' : ''}
                            {statistiques.totalInactives > 0
                                && ` · ${statistiques.totalInactives} retirée`
                                   + `${statistiques.totalInactives > 1 ? 's' : ''}`}
                        </p>
                    </div>

                    {/* RG4 — une évaluation d'essai tire en parts égales sur les
                        trois parties : c'est la partie la plus pauvre qui borne
                        le tirage, pas le total. */}
                    <div className="grid gap-4 sm:grid-cols-3">
                        {Object.entries(statistiques.parType).map(([cle, valeur], index) => {
                            const tons: TonJauge[] = ['marque', 'info', 'kaki']
                            return (
                                <Jauge
                                    key={cle}
                                    libelle={valeur.libelle}
                                    valeur={valeur.total}
                                    total={CIBLE_PAR_PARTIE}
                                    ton={tons[index % tons.length]}
                                    annotation={`${valeur.total} question${valeur.total > 1 ? 's' : ''}`}
                                    manque={
                                        `Il en manque ${CIBLE_PAR_PARTIE - valeur.total} `
                                        + `pour tirer ${CIBLE_PAR_PARTIE * 3} questions `
                                        + `sur les trois parties.`
                                    }
                                />
                            )
                        })}
                    </div>

                    <p className="text-xs text-[var(--admin-muted)] mt-4">
                        Le tirage se répartit en parts égales sur les trois parties :
                        c'est la partie la moins fournie qui limite la taille des
                        évaluations d'essai.
                    </p>
                </section>
            )}

            {(formulaireOuvert || enEdition) && enumerations && (
                <FormulaireQuestion
                    question={enEdition}
                    enumerations={enumerations}
                    surAnnuler={() => {
                        setEnEdition(null)
                        setFormulaireOuvert(false)
                    }}
                    surSucces={(texte) => {
                        setMessage(texte)
                        setErreur(null)
                        setEnEdition(null)
                        setFormulaireOuvert(false)
                        void charger()
                    }}
                    surErreur={(texte) => {
                        setErreur(texte)
                        setMessage(null)
                    }}
                />
            )}

            {/* ── Filtres ──────────────────────────────────────────────── */}
            <section className="card grid gap-3 sm:grid-cols-4">
                <input
                    type="search" placeholder="Rechercher dans les énoncés…"
                    aria-label="Rechercher une question"
                    value={recherche} onChange={(e) => filtrer(setRecherche)(e.target.value)}
                    className="form-control"
                />
                <select
                    aria-label="Filtrer par partie" value={filtreType}
                    onChange={(e) => filtrer(setFiltreType)(e.target.value)}
                    className="form-control"
                >
                    <option value="">Toutes les parties</option>
                    {enumerations?.typesQuestion.map((type) => (
                        <option key={type.valeur} value={type.valeur}>{type.libelle}</option>
                    ))}
                </select>
                <select
                    aria-label="Filtrer par difficulté" value={filtreDifficulte}
                    onChange={(e) => filtrer(setFiltreDifficulte)(e.target.value)}
                    className="form-control"
                >
                    <option value="">Toutes les difficultés</option>
                    {[1, 2, 3, 4, 5].map((niveau) => (
                        <option key={niveau} value={niveau}>Difficulté {niveau}</option>
                    ))}
                </select>
                <select
                    aria-label="Filtrer par état" value={filtreActive}
                    onChange={(e) => filtrer(setFiltreActive)(e.target.value as 'true' | 'false' | 'toutes')}
                    className="form-control"
                >
                    <option value="true">Questions actives</option>
                    <option value="false">Versions remplacées</option>
                    <option value="toutes">Toutes</option>
                </select>
            </section>

            {/* ── Liste ────────────────────────────────────────────────── */}
            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : questions.length === 0 ? (
                <EtatVide
                    titre="Aucune question trouvée"
                    message="Retirez un filtre, ou saisissez une nouvelle question : le tirage ne puise que dans les questions actives."
                    icone={Library}
                encadre
                />
            ) : (
                <section className="space-y-3">
                    {questions.map((question) => (
                        <FicheQuestion
                            key={question.id}
                            question={question}
                            surModifier={() => {
                                setEnEdition(question)
                                setFormulaireOuvert(false)
                            }}
                            surBasculer={() => basculerActivation(question)}
                        />
                    ))}
                    <Pagination
                        total={total} page={page} parPage={LIGNES_PAR_PAGE}
                        onChange={setPage} libelle="question"
                    />
                </section>
            )}
        </div>
    )
}

// =============================================================================
// Fiche d'une question
// =============================================================================

function FicheQuestion({
    question,
    surModifier,
    surBasculer,
}: {
    question: Question
    surModifier: () => void
    surBasculer: () => void
}) {
    return (
        <article
            className={`card card-flush ${
                question.active ? '' : 'opacity-70 border-l-4 border-[var(--admin-border)]'
            }`}
        >
            <Accordeon
                entete={
                    <>
                        <span className="block font-semibold text-[var(--admin-text)]">
                            {question.enonce}
                        </span>
                        <span className="block text-xs text-[var(--admin-muted)] mt-1">
                            {question.libelleType} · difficulté {question.difficulte} ·
                            version {question.version}
                            {question.estUtilisee
                                && ` · utilisée dans ${question.nombreEvaluations} évaluation(s)`}
                        </span>
                    </>
                }
                actions={
                    <div className="flex items-center gap-2">
                        {!question.active && (
                            <span className="badge badge-gray">Version remplacée</span>
                        )}
                        {!question.estCorrigeable && (
                            <span className="badge badge-warning">Non corrigeable</span>
                        )}
                    </div>
                }
            >
                {/* RG9 — la proposition correcte est celle sur laquelle la
                    correction automatique s'appuie : elle doit se repérer
                    sans ambiguïté. */}
                <ul className="pt-3 space-y-1.5 text-sm">
                    {question.propositions.map((proposition) => (
                        <li key={proposition.id} className="flex items-start gap-2">
                            <span
                                aria-hidden="true"
                                className={
                                    proposition.estCorrecte
                                        ? 'text-succes-600'
                                        : 'text-[var(--admin-muted)]'
                                }
                            >
                                {proposition.estCorrecte ? '●' : '○'}
                            </span>
                            <span className={proposition.estCorrecte ? 'font-semibold' : ''}>
                                {proposition.texte}
                            </span>
                            {proposition.estCorrecte && (
                                <span className="sr-only">(proposition correcte)</span>
                            )}
                        </li>
                    ))}
                    {question.propositions.length === 0 && (
                        <li className="text-attente-700">
                            Aucune proposition : question à reprendre à la main.
                        </li>
                    )}
                </ul>

                <div className="mt-4 flex flex-wrap gap-2">
                    <button
                        type="button"
                        onClick={surModifier}
                        className="btn btn-secondary btn-sm"
                    >
                        Modifier
                    </button>
                    <button
                        type="button"
                        onClick={surBasculer}
                        className={`btn btn-sm ${
                            question.active ? 'btn-soft-warning' : 'btn-soft-success'
                        }`}
                    >
                        {question.active ? 'Retirer de la banque' : 'Remettre dans la banque'}
                    </button>
                </div>
            </Accordeon>
        </article>
    )
}

// =============================================================================
// Formulaire de question (DS07)
// =============================================================================

function FormulaireQuestion({
    question,
    enumerations,
    surAnnuler,
    surSucces,
    surErreur,
}: {
    question: Question | null
    enumerations: EnumerationsEvaluations
    surAnnuler: () => void
    surSucces: (message: string) => void
    surErreur: (message: string) => void
}) {
    const confirmer = useConfirmation()
    const [propositions, setPropositions] = useState<PropositionSaisie[]>(
        question
            ? question.propositions.map((p) => ({ texte: p.texte, estCorrecte: p.estCorrecte }))
            : PROPOSITIONS_VIDES,
    )
    const [enCours, setEnCours] = useState(false)

    function modifierProposition(indice: number, champs: Partial<PropositionSaisie>) {
        setPropositions((actuelles) =>
            actuelles.map((proposition, i) =>
                i === indice ? { ...proposition, ...champs } : proposition,
            ),
        )
    }

    async function soumettre(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const donnees = new FormData(evenement.currentTarget)

        const propositionsRemplies = propositions.filter((p) => p.texte.trim() !== '')
        if (propositionsRemplies.length < 2) {
            surErreur('Une question doit comporter au moins deux propositions.')
            return
        }
        if (!propositionsRemplies.some((p) => p.estCorrecte)) {
            surErreur('Une question doit comporter au moins une proposition correcte.')
            return
        }

        // RG11 — prévenir avant de créer une nouvelle version.
        if (question?.estUtilisee) {
            const accepte = await confirmer({
                titre: 'Créer une nouvelle version de cette question ?',
                message: 'Cette question a déjà servi dans une évaluation.',
                consequence: "L'ancienne version sera désactivée mais conservée, "
                    + 'et les copies déjà composées ne changeront pas : une note '
                    + 'ancienne reste explicable.',
                libelleAction: 'Créer une nouvelle version',
                gravite: 'avertissement',
            })
            if (!accepte) return
        }

        const corps = {
            enonce: String(donnees.get('enonce')),
            type: donnees.get('type') as TypeQuestion,
            difficulte: Number(donnees.get('difficulte')),
            points: Number(donnees.get('points') || 1),
            propositions: propositionsRemplies,
        }

        setEnCours(true)
        try {
            if (question) {
                const reponse = await questionsApi.modifier(question.id, corps)
                surSucces(
                    reponse.data.nouvelleVersionCreee
                        ? `Nouvelle version créée (v${reponse.data.version}) ; l'ancienne est désactivée.`
                        : 'Question modifiée.',
                )
            } else {
                await questionsApi.creer(corps)
                surSucces('Question ajoutée à la banque.')
            }
        } catch (exception) {
            surErreur(messageErreurApi(exception))
        } finally {
            setEnCours(false)
        }
    }

    return (
        <form onSubmit={soumettre} className="card space-y-4">
            <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                {question ? `Modifier la question (version ${question.version})` : 'Nouvelle question'}
            </h2>

            {question?.estUtilisee && (
                <p className="alerte alerte-alerte">
                    Cette question a déjà servi : l'enregistrement créera une
                    version {question.version + 1} et désactivera l'actuelle.
                </p>
            )}

            <div>
                <label htmlFor="enonce" className="block text-sm font-medium text-[var(--text)] mb-1">
                    Énoncé <span className="text-refus-600">*</span>
                </label>
                <textarea
                    id="enonce" name="enonce" rows={2} required
                    defaultValue={question?.enonce ?? ''}
                    className="w-full form-control"
                />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
                <div>
                    <label htmlFor="type" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Partie <span className="text-refus-600">*</span>
                    </label>
                    <select
                        id="type" name="type" required defaultValue={question?.type ?? ''}
                        className="w-full form-control"
                    >
                        <option value="">Choisir…</option>
                        {enumerations.typesQuestion.map((type) => (
                            <option key={type.valeur} value={type.valeur}>{type.libelle}</option>
                        ))}
                    </select>
                    <p className="text-xs text-[var(--text-muted)] mt-1">
                        Les trois parties de l'évaluation d'essai.
                    </p>
                </div>
                <div>
                    <label htmlFor="difficulte" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Difficulté <span className="text-refus-600">*</span>
                    </label>
                    <select
                        id="difficulte" name="difficulte" required
                        defaultValue={question?.difficulte ?? 1}
                        className="w-full form-control"
                    >
                        {[1, 2, 3, 4, 5].map((niveau) => (
                            <option key={niveau} value={niveau}>{niveau}</option>
                        ))}
                    </select>
                    <p className="text-xs text-[var(--text-muted)] mt-1">de 1 à 5.</p>
                </div>
                <div>
                    <label htmlFor="points" className="block text-sm font-medium text-[var(--text)] mb-1">
                        Points
                    </label>
                    <input
                        id="points" name="points" type="number" min="1"
                        defaultValue={question?.points ?? 1}
                        className="w-full form-control"
                    />
                </div>
            </div>

            <fieldset className="space-y-2">
                <legend className="text-sm font-medium text-[var(--text)]">
                    Propositions <span className="text-refus-600">*</span>
                </legend>
                <p className="text-xs text-[var(--text-muted)]">
                    Au moins deux propositions, dont au moins une correcte.
                </p>
                {propositions.map((proposition, indice) => (
                    <div key={indice} className="flex items-center gap-3">
                        <input
                            type="checkbox"
                            checked={proposition.estCorrecte}
                            onChange={(e) =>
                                modifierProposition(indice, { estCorrecte: e.target.checked })
                            }
                            aria-label={`Proposition ${indice + 1} correcte`}
                        />
                        <input
                            type="text"
                            value={proposition.texte}
                            onChange={(e) => modifierProposition(indice, { texte: e.target.value })}
                            placeholder={`Proposition ${indice + 1}`}
                            aria-label={`Texte de la proposition ${indice + 1}`}
                            className="flex-1 form-control"
                        />
                        {propositions.length > 2 && (
                            <button
                                type="button"
                                onClick={() =>
                                    setPropositions((a) => a.filter((_, i) => i !== indice))
                                }
                                className="text-refus-700 text-sm hover:underline"
                            >
                                Retirer
                            </button>
                        )}
                    </div>
                ))}
                <button
                    type="button"
                    onClick={() =>
                        setPropositions((a) => [...a, { texte: '', estCorrecte: false }])
                    }
                    className="text-sm text-asecna-700 hover:underline"
                >
                    + Ajouter une proposition
                </button>
            </fieldset>

            <div className="flex gap-3">
                <button
                    type="submit"
                    disabled={enCours}
                    className="btn btn-primary"
                >
                    {enCours ? 'Enregistrement…' : 'Enregistrer'}
                </button>
                <button
                    type="button"
                    onClick={surAnnuler}
                    className="rounded border border-[var(--border-strong)] px-4 py-2 text-sm text-[var(--text)]"
                >
                    Annuler
                </button>
            </div>
        </form>
    )
}

