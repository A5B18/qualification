import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { messageErreurApi, periodesEssaiApi, utilisateursApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import type { PeriodeEssai, Utilisateur } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { formaterNote } from '../../utils/nombres'
import { Hourglass } from 'lucide-react'
import { useConfirmation } from '../../components/ui/confirmationContext'
import EtatVide from '../../components/ui/EtatVide'
import Pagination, { FICHES_PAR_PAGE } from '../../components/ui/Pagination'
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
    // Douze périodes donnaient une page de 3 253 px, soit trois écrans et
    // demi : on ne revoyait plus le formulaire de création sans remonter.
    const [page, setPage] = useState(1)
    const [total, setTotal] = useState(0)
    const [agents, setAgents] = useState<Utilisateur[]>([])
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await periodesEssaiApi.lister({
                page, page_size: FICHES_PAR_PAGE,
            })
            setPeriodes(reponse.data.results ?? [])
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

    useEffect(() => {
        if (!peutGerer) return
        utilisateursApi
            // Menu déroulant : il doit porter **tous** les agents actifs.
            // Paginé par vingt, il en cachait sans rien signaler — un agent
            // absent de la liste est une période d'essai qu'on ne peut pas
            // ouvrir.
            .lister({ actif: 'true', page_size: 200 })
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
            "Période d'essai enregistrée. La date de fin a été calculée.",
        )
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Périodes d'essai"
                icone={Hourglass}
                sousTitre="Durée de 3 mois, renouvelable une seule fois"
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
                                Agent <span className="text-refus-600">*</span>
                            </label>
                            <select
                                id="agent" name="agent" required
                                className="w-full form-control"
                            >
                                <option value="">Choisir un agent…</option>
                                {agents.map((agent) => (
                                    <option key={agent.id} value={agent.id}>
                                        {agent.nomComplet}
                                    </option>
                                ))}
                            </select>
                        </div>
                        <div>
                            <label htmlFor="dateDebut" className="block text-sm font-medium text-[var(--text)] mb-1">
                                Date de début <span className="text-refus-600">*</span>
                            </label>
                            <input
                                id="dateDebut" name="dateDebut" type="date" required
                                className="w-full form-control"
                            />
                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                La fin est calculée : début + 3 mois.
                            </p>
                        </div>
                        <button
                            type="submit"
                            className="btn btn-primary"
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
                    message="Ouvrez-en une avec le formulaire ci-dessus : la date de fin est calculée à trois mois, jamais saisie."
                    icone={Hourglass}
                encadre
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

                    <Pagination
                        total={total}
                        page={page}
                        parPage={FICHES_PAR_PAGE}
                        onChange={setPage}
                        libelle="période d'essai"
                        pluriel="périodes d'essai"
                    />
                </section>
            )}
        </div>
    )
}

// =============================================================================
// Fiche d'une période (DS02)
// =============================================================================

/**
 * Les états passent par les pastilles de la charte plutôt que par les teintes
 * brutes de Tailwind : celles-ci restaient en texte foncé sur fond très clair,
 * illisible en mode sombre, alors que `.badge-*` y change de nuance.
 */
const COULEURS_ETAT: Record<string, string> = {
    enCours: 'badge-asecna',
    concluante: 'badge-success',
    nonConcluante: 'badge-warning',
    contratRompu: 'badge-danger',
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
                + `${Number(note) >= 70 ? 'concluante' : 'non concluante'}.`,
            consequence: Number(note) >= 70
                ? "L'Agent pourra se voir affecter un mentor."
                : 'La période devra être renouvelée, une seule fois, ou le '
                  + 'contrat rompu.',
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
                </div>
                <span className={`badge ${COULEURS_ETAT[periode.etat] ?? 'badge-gray'}`}>
                    {periode.libelleEtat}
                </span>
            </header>

            {/* RG3 — alerte à J-14 */}
            {periode.evaluationAFaire && (
                <p className="alerte alerte-alerte mt-3">
                    L'évaluation de fin de période est à lancer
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
                <Ligne libelle="Note" valeur={formaterNote(periode.note)} />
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
                                        + "qu'une seule fois : en cas de nouvel échec, "
                                        + 'il ne restera que la rupture de contrat.',
                                    libelleAction: 'Renouveler (+3 mois)',
                                    gravite: 'avertissement',
                                }))) return
                                await surAction(
                                    () => periodesEssaiApi.renouveler(periode.id),
                                    'Période renouvelée : fin repoussée de 3 mois.',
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
                                        message: `${periode.agentDetail?.nomComplet ?? "L'agent"}.`,
                                        consequence: 'La rupture est définitive. La période '
                                            + 'ne sera plus renouvelable et le parcours de '
                                            + "l'agent s'arrête ici.",
                                        libelleAction: 'Rompre le contrat',
                                        gravite: 'danger',
                                        saisieAttendue: 'ROMPRE',
                                    }))) return
                                    await surAction(
                                        () => periodesEssaiApi.rompre(periode.id),
                                        'Rupture de contrat enregistrée.',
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
                                Note /100 <span className="text-refus-600">*</span>
                            </label>
                            <input
                                id={`note-${periode.id}`} name="note" type="number"
                                min="0" max="100" step="0.01" required
                                className="w-full form-control"
                            />
                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                Concluante à partir de 70/100.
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
                        className="btn btn-primary"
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
