import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { messageErreurApi, periodesEssaiApi, utilisateursApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import type { PeriodeEssai, Utilisateur } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { Hourglass } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDate } from '../../utils/dates'

/**
 * UC6 — Gérer la période d'essai, et UC7 — la renouveler (DS02).
 *
 * RG1 : la date de fin est calculée par le serveur (début + 3 mois) ; elle
 * n'est jamais saisie, le formulaire ne demande que la date de début.
 * RG2 : le bouton « Renouveler » n'apparaît que si `renouvelable` est vrai.
 * RG3 : une alerte s'affiche à partir de J-14 avant la fin.
 * RG7 : le bouton « Rupture de contrat » clôt la période.
 */
export default function PagePeriodeEssai() {
    const { aUnDesRoles, estAdministrateur } = useAuth()
    const peutGerer = estAdministrateur || aUnDesRoles('chefUnite')

    const [periodes, setPeriodes] = useState<PeriodeEssai[]>([])
    const [agents, setAgents] = useState<Utilisateur[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await periodesEssaiApi.lister()
            setPeriodes(reponse.data.results ?? [])
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [])

    useEffect(() => {
        void charger()
    }, [charger])

    useEffect(() => {
        if (!peutGerer) return
        utilisateursApi
            .lister({ actif: 'true' })
            .then((r) => setAgents(r.data.results ?? []))
            .catch(() => undefined)
    }, [peutGerer])

    async function agir(
        action: () => Promise<unknown>,
        succes: string,
    ) {
        setErreur(null)
        setMessage(null)
        try {
            await action()
            setMessage(succes)
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    async function creer(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const donnees = new FormData(evenement.currentTarget)
        await agir(
            () => periodesEssaiApi.creer(
                Number(donnees.get('agent')), String(donnees.get('dateDebut')),
            ),
            "Période d'essai enregistrée. La date de fin a été calculée (RG1).",
        )
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Périodes d'essai"
                icone={Hourglass}
                sousTitre="UC6 · UC7 — durée de 3 mois, renouvelable une seule fois"
                fil={[{ label: 'Parcours' }, { label: "Périodes d'essai" }]}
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

            {peutGerer && (
                <form onSubmit={creer} className="card space-y-4">
                    <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                        Enregistrer une période d'essai
                    </h2>
                    <div className="grid gap-4 sm:grid-cols-3 items-end">
                        <div>
                            <label htmlFor="agent" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Agent <span className="text-red-600">*</span>
                            </label>
                            <select
                                id="agent" name="agent" required
                                className="w-full form-control"
                            >
                                <option value="">Choisir un agent…</option>
                                {agents.map((agent) => (
                                    <option key={agent.id} value={agent.id}>
                                        {agent.matricule} — {agent.nomComplet}
                                    </option>
                                ))}
                            </select>
                        </div>
                        <div>
                            <label htmlFor="dateDebut" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Date de début <span className="text-red-600">*</span>
                            </label>
                            <input
                                id="dateDebut" name="dateDebut" type="date" required
                                className="w-full form-control"
                            />
                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                RG1 — la fin est calculée : début + 3 mois.
                            </p>
                        </div>
                        <button
                            type="submit"
                            className="btn btn-primary text-white px-4 py-2 text-sm font-medium"
                        >
                            Enregistrer
                        </button>
                    </div>
                </form>
            )}

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : periodes.length === 0 ? (
                <EtatVide
                    titre="Aucune période d'essai"
                    message="Ouvrez-en une avec le formulaire ci-dessus : la date de fin est calculée à trois mois, jamais saisie (RG1)."
                    icone={Hourglass}
                />
            ) : (
                <section className="space-y-4">
                    {periodes.map((periode) => (
                        <FichePeriode
                            key={periode.id}
                            periode={periode}
                            peutGerer={peutGerer}
                            surAction={agir}
                        />
                    ))}
                </section>
            )}
        </div>
    )
}

// =============================================================================
// Fiche d'une période (DS02)
// =============================================================================

const COULEURS_ETAT: Record<string, string> = {
    enCours: 'bg-asecna-50 text-asecna-800',
    concluante: 'bg-green-50 text-green-800',
    nonConcluante: 'bg-orange-50 text-orange-800',
    contratRompu: 'bg-red-50 text-red-800',
}

function FichePeriode({
    periode,
    peutGerer,
    surAction,
}: {
    periode: PeriodeEssai
    peutGerer: boolean
    surAction: (action: () => Promise<unknown>, succes: string) => Promise<void>
}) {
    const confirmer = useConfirmation()
    const [formulaireOuvert, setFormulaireOuvert] = useState(false)

    async function cloturer(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const donnees = new FormData(evenement.currentTarget)
        const note = String(donnees.get('note'))

        // RG5 — la note décide du sort de la période d'essai : au-dessous de
        // 70/100 elle n'est pas concluante, et le renouvellement devient la
        // seule issue (RG2).
        const accepte = await confirmer({
            titre: "Enregistrer le résultat de la période d'essai ?",
            message: `Note retenue : ${note}/100 — la période sera `
                + `${Number(note) >= 70 ? 'concluante' : 'non concluante'} (RG5).`,
            consequence: Number(note) >= 70
                ? "L'agent pourra se voir affecter un mentor (RG8)."
                : 'La période devra être renouvelée, une seule fois (RG2), ou le '
                  + 'contrat rompu (RG7).',
            libelleAction: 'Enregistrer le résultat',
            gravite: Number(note) >= 70 ? 'normal' : 'avertissement',
        })
        if (!accepte) return

        await surAction(
            () => periodesEssaiApi.enregistrerResultat(periode.id, {
                note: String(donnees.get('note')),
                avisChefUnite: String(donnees.get('avisChefUnite') ?? ''),
                avisMentor: String(donnees.get('avisMentor') ?? ''),
            }),
            'Résultat enregistré.',
        )
        setFormulaireOuvert(false)
    }

    return (
        <article className="card">
            <header className="flex flex-wrap items-start justify-between gap-3">
                <div>
                    <h3 className="font-semibold text-[var(--text-strong)]">
                        {periode.agentDetail?.nomComplet}
                    </h3>
                    <p className="text-xs font-mono text-[var(--text-muted)]">
                        {periode.agentDetail?.matricule}
                    </p>
                </div>
                <span
                    className={`rounded px-2 py-1 text-xs font-medium ${
                        COULEURS_ETAT[periode.etat] ?? 'bg-[var(--surface-sunken)] text-[var(--text)]'
                    }`}
                >
                    {periode.libelleEtat}
                </span>
            </header>

            {/* RG3 — alerte à J-14 */}
            {periode.evaluationAFaire && (
                <p className="mt-3 text-sm text-orange-800 bg-orange-50 border border-orange-200 rounded px-3 py-2">
                    RG3 — l'évaluation de fin de période est à lancer
                    {periode.joursAvantEvaluation >= 0
                        ? ` (dans ${periode.joursAvantEvaluation} jour${periode.joursAvantEvaluation > 1 ? 's' : ''})`
                        : ` (en retard de ${-periode.joursAvantEvaluation} jour${-periode.joursAvantEvaluation > 1 ? 's' : ''})`}.
                </p>
            )}

            <dl className="mt-4 grid gap-x-6 gap-y-2 sm:grid-cols-3 text-sm">
                <Ligne libelle="Début" valeur={formaterDate(periode.dateDebut)} />
                <Ligne libelle="Fin (calculée)" valeur={formaterDate(periode.dateFin)} />
                <Ligne
                    libelle="Évaluation prévue"
                    valeur={formaterDate(periode.dateEvaluationPrevue)}
                />
                <Ligne
                    libelle="Renouvellements"
                    valeur={`${periode.nombreRenouvellements} / 1`}
                />
                <Ligne libelle="Note" valeur={periode.note ?? '—'} />
                <Ligne
                    libelle="Évaluée par"
                    valeur={periode.evaluateurDetail?.nomComplet ?? '—'}
                />
            </dl>

            {(periode.avisChefUnite || periode.avisMentor) && (
                <div className="mt-4 space-y-2 text-sm">
                    {periode.avisChefUnite && (
                        <p><span className="text-[var(--text-muted)]">Avis du chef d'unité :</span> {periode.avisChefUnite}</p>
                    )}
                    {periode.avisMentor && (
                        <p><span className="text-[var(--text-muted)]">Avis du mentor :</span> {periode.avisMentor}</p>
                    )}
                </div>
            )}

            {peutGerer && (
                <div className="mt-5 flex flex-wrap gap-3">
                    {/* UC7 — RG2 : visible seulement si la règle le permet */}
                    {periode.renouvelable && (
                        <button
                            type="button"
                            onClick={async () => {
                                // RG2 — le renouvellement n'est possible qu'une
                                // seule fois : après, il ne reste que la rupture.
                                if (!(await confirmer({
                                    titre: "Renouveler la période d'essai ?",
                                    message: `La date de fin sera repoussée de trois mois `
                                        + `pour ${periode.agentDetail?.nomComplet ?? "l'agent"}.`,
                                    consequence: "Une période d'essai ne se renouvelle "
                                        + "qu'une seule fois (RG2) : en cas de nouvel échec, "
                                        + 'il ne restera que la rupture de contrat.',
                                    libelleAction: 'Renouveler (+3 mois)',
                                    gravite: 'avertissement',
                                }))) return
                                await surAction(
                                    () => periodesEssaiApi.renouveler(periode.id),
                                    'Période renouvelée : fin repoussée de 3 mois (RG2).',
                                )
                            }}
                            className="btn btn-primary"
                        >
                            Renouveler (+3 mois)
                        </button>
                    )}

                    {periode.etat === 'enCours' && (
                        <>
                            <button
                                type="button"
                                onClick={() => setFormulaireOuvert((o) => !o)}
                                className="rounded border border-[var(--border-strong)] px-4 py-2 text-sm text-[var(--text)] hover:bg-[var(--surface-muted)]"
                            >
                                {formulaireOuvert ? 'Annuler' : 'Enregistrer le résultat'}
                            </button>
                            <button
                                type="button"
                                onClick={async () => {
                                    // RG7 — la rupture est définitive : c'est la
                                    // décision la plus lourde de l'application.
                                    if (!(await confirmer({
                                        titre: 'Rompre le contrat ?',
                                        message: `${periode.agentDetail?.nomComplet ?? "L'agent"} `
                                            + `— matricule ${periode.agentDetail?.matricule ?? ''}.`,
                                        consequence: 'La rupture est définitive. La période '
                                            + 'ne sera plus renouvelable et le parcours de '
                                            + "l'agent s'arrête ici (RG7).",
                                        libelleAction: 'Rompre le contrat',
                                        gravite: 'danger',
                                        saisieAttendue: 'ROMPRE',
                                    }))) return
                                    await surAction(
                                        () => periodesEssaiApi.rompre(periode.id),
                                        'Rupture de contrat enregistrée (RG7).',
                                    )
                                }}
                                className="btn btn-danger"
                            >
                                Rupture de contrat
                            </button>
                        </>
                    )}
                </div>
            )}

            {formulaireOuvert && (
                <form onSubmit={cloturer} className="mt-4 border-t border-[var(--border)] pt-4 space-y-3">
                    <div className="grid gap-3 sm:grid-cols-3">
                        <div>
                            <label htmlFor={`note-${periode.id}`} className="block text-sm font-medium text-[var(--text)] mb-1">
                                Note /100 <span className="text-red-600">*</span>
                            </label>
                            <input
                                id={`note-${periode.id}`} name="note" type="number"
                                min="0" max="100" step="0.01" required
                                className="w-full form-control"
                            />
                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                RG5 — concluante à partir de 70/100.
                            </p>
                        </div>
                        <div className="sm:col-span-2 grid gap-3">
                            <textarea
                                name="avisChefUnite" rows={2} placeholder="Avis du chef d'unité"
                                aria-label="Avis du chef d'unité"
                                className="w-full form-control"
                            />
                            <textarea
                                name="avisMentor" rows={2} placeholder="Avis du mentor"
                                aria-label="Avis du mentor"
                                className="w-full form-control"
                            />
                        </div>
                    </div>
                    <button
                        type="submit"
                        className="btn btn-primary text-white px-4 py-2 text-sm font-medium"
                    >
                        Enregistrer le résultat
                    </button>
                </form>
            )}
        </article>
    )
}

function Ligne({ libelle, valeur }: { libelle: string; valeur: string | number }) {
    return (
        <div>
            <dt className="text-[var(--text-muted)] text-xs">{libelle}</dt>
            <dd className="font-medium text-[var(--text-strong)]">{valeur}</dd>
        </div>
    )
}
