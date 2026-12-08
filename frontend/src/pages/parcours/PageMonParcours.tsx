import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { messageErreurApi, parcoursApi } from '../../api'
import type { ResumeParcours } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { formaterNote } from '../../utils/nombres'
import Frise, { type EtapeFrise } from '../../components/ui/Frise'
import {
    Award,
    BadgeCheck,
    CalendarClock,
    HeartHandshake,
    Hourglass,
    Route,
    UserPlus,
} from 'lucide-react'
import EtatVide from '../../components/ui/EtatVide'
import { formaterDate } from '../../utils/dates'

/**
 * Les six jalons du parcours, dans l'ordre du diagramme d'activité AD0.
 *
 * Ce ne sont pas les huit valeurs de `EtapeParcours` : trois d'entre elles
 * (essai non concluant, contrat rompu, maintien échu) ne sont pas des jalons
 * de plus, mais des **accidents sur un jalon existant**. La frise les montre
 * en colorant le jalon concerné, pas en ajoutant une case.
 */
const JALONS = [
    { cle: 'recrute', libelle: 'Recrutement', icone: UserPlus },
    { cle: 'essai', libelle: "Période d'essai", icone: Hourglass },
    { cle: 'mentorat', libelle: 'Mentorat', icone: HeartHandshake },
    { cle: 'formation', libelle: 'Formation', icone: Award },
    { cle: 'qualifie', libelle: 'Qualification', icone: BadgeCheck },
    { cle: 'maintien', libelle: 'Maintien', icone: CalendarClock },
] as const

/** Rang du jalon où se trouve l'agent, selon l'étape déduite par le serveur. */
const RANG_ETAPE: Record<string, number> = {
    recrute: 0,
    essai: 1,
    essaiNonConcluant: 1,
    contratRompu: 1,
    mentorat: 2,
    formation: 3,
    qualifie: 4,
    maintienEchu: 5,
}

/**
 * Construit la frise à partir du résumé renvoyé par le serveur.
 *
 * Rien n'est déduit ici que l'affichage : l'étape elle-même vient de
 * `parcours.services.etape_parcours` (RG14).
 */
function construireFrise(resume: ResumeParcours): EtapeFrise[] {
    const periode = resume.periodeEssai as Record<string, unknown> | null
    const mentorat = resume.mentoratEnCours as Record<string, unknown> | null
    const qualification = resume.qualification

    /**
     * Le jalon où se trouve l'agent.
     *
     * Ce n'est pas tout à fait le rang de l'étape : quand la qualification est
     * obtenue, c'est le **maintien** qui devient la préoccupation dès que son
     * échéance approche (RG20). Sans cet ajustement, la frise signalait
     * l'alerte sur « Qualification », alors que la qualification, elle, va
     * très bien.
     */
    const rang = qualification && (qualification.enAlerte || qualification.echue)
        ? 5
        : RANG_ETAPE[resume.etape] ?? 0

    /**
     * Un jalon antérieur a-t-il réellement eu lieu ?
     *
     * Les étapes ne s'enchaînent pas mécaniquement : un agent peut atteindre
     * la formation sans être passé par le mentorat. Marquer « franchi » un
     * jalon qui n'a jamais eu lieu ferait dire à la frise quelque chose de
     * faux — on le marque donc « sauté ».
     */
    function aEuLieu(cle: typeof JALONS[number]['cle']): boolean {
        switch (cle) {
            case 'recrute': return true
            case 'essai': return periode !== null
            case 'mentorat': return mentorat !== null
            case 'formation': return resume.nombreFormations > 0
            case 'qualifie': return qualification !== null
            case 'maintien': return qualification !== null
            default: return true
        }
    }

    /** Un accident s'est-il produit sur le jalon courant ? */
    function etatDuJalonCourant(cle: typeof JALONS[number]['cle']): EtapeFrise['etat'] {
        if (resume.etape === 'contratRompu') return 'barree'
        if (resume.etape === 'essaiNonConcluant') return 'alerte'
        if (cle === 'maintien' && qualification?.echue) return 'alerte'
        if (cle === 'maintien' && qualification?.enAlerte) return 'alerte'
        return 'courante'
    }

    return JALONS.map((jalon, index) => {
        const etat: EtapeFrise['etat'] =
            index < rang
                ? (aEuLieu(jalon.cle) ? 'franchie' : 'sautee')
                : index === rang ? etatDuJalonCourant(jalon.cle)
                : 'avenir'

        return {
            libelle: jalon.libelle,
            icone: jalon.icone,
            etat,
            detail: detailDuJalon(jalon.cle, resume, periode, mentorat, etat),
        }
    })
}

/** La ligne sous le libellé : une date, un reste à faire, un avertissement. */
function detailDuJalon(
    cle: typeof JALONS[number]['cle'],
    resume: ResumeParcours,
    periode: Record<string, unknown> | null,
    mentorat: Record<string, unknown> | null,
    etat: EtapeFrise['etat'],
): string | undefined {
    // Un jalon à venir n'a rien à dire — sauf le maintien, dont l'échéance est
    // connue dès la qualification obtenue et mérite d'être lue d'avance (RG20).
    if (etat === 'avenir' && !(cle === 'maintien' && resume.qualification)) {
        return undefined
    }

    switch (cle) {
        case 'essai':
            if (resume.etape === 'contratRompu') return 'Contrat rompu (RG7)'
            if (resume.etape === 'essaiNonConcluant') return 'Non concluante (RG5)'
            if (periode?.note) return `${formaterNote(String(periode.note))}/100`
            if (periode?.dateFin) return `Jusqu'au ${formaterDateLongue(String(periode.dateFin))}`
            return undefined

        case 'mentorat':
            if (mentorat?.note) return `${formaterNote(String(mentorat.note))}/100`
            if (mentorat) return 'En cours'
            return undefined

        case 'formation':
            return resume.nombreFormations > 0
                ? `${resume.nombreFormations} formation${resume.nombreFormations > 1 ? 's' : ''}`
                : undefined

        case 'qualifie':
            return resume.qualification
                ? `Obtenue le ${formaterDateLongue(resume.qualification.dateObtention)}`
                : undefined

        case 'maintien':
            if (!resume.qualification) return undefined
            if (resume.qualification.echue) {
                return `Échu depuis ${-resume.qualification.joursAvantEcheance} jours`
            }
            if (resume.qualification.enAlerte) {
                return `Dans ${resume.qualification.joursAvantEcheance} jours`
            }
            return `Échéance le ${formaterDateLongue(resume.qualification.dateEcheanceMaintien)}`

        default:
            return undefined
    }
}

/**
 * Forme longue « 09 mars 2027 », réservée aux jalons de la frise : elle se
 * lit d'un coup d'œil, là où les lignes de données gardent le jj/mm/aaaa
 * commun au reste de l'application (`formaterDate`).
 */
function formaterDateLongue(valeur: string): string {
    return new Date(valeur).toLocaleDateString('fr-FR', {
        day: '2-digit', month: 'short', year: 'numeric',
    })
}

/**
 * Vue d'ensemble du parcours de l'agent connecté.
 *
 * RG14 — l'étape affichée est **déduite** des données (période d'essai,
 * mentorat, formations, qualification). Elle n'est jamais stockée, et ne
 * dépend d'aucun rôle.
 */
export default function PageMonParcours() {
    const [resume, setResume] = useState<ResumeParcours | null>(null)
    const [chargement, setChargement] = useState(true)
    const [erreur, setErreur] = useState<string | null>(null)

    useEffect(() => {
        let annule = false
        parcoursApi
            .resume()
            .then((reponse) => {
                if (!annule) setResume(reponse.data)
            })
            .catch((exception) => {
                if (!annule) setErreur(messageErreurApi(exception))
            })
            .finally(() => {
                if (!annule) setChargement(false)
            })
        return () => {
            annule = true
        }
    }, [])

    if (chargement) return <p className="text-[var(--text-muted)]">Chargement du parcours…</p>

    if (erreur) {
        return (
            <p role="alert" className="alerte alerte-erreur">
                {erreur}
            </p>
        )
    }

    if (!resume) return null

    const periode = resume.periodeEssai as Record<string, unknown> | null
    const mentorat = resume.mentoratEnCours as Record<string, unknown> | null

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Mon parcours"
                icone={Route}
                sousTitre="L'étape est déduite de vos données, jamais de votre rôle (RG14)."
                fil={[{ label: 'Parcours' }, { label: "Mon parcours" }]}
            />

            <section className="card" aria-labelledby="titre-frise">
                <div className="flex flex-wrap items-baseline justify-between gap-2 mb-6">
                    <h2 id="titre-frise" className="card-title">Avancement du parcours</h2>
                    <p className="text-sm">
                        <span className="text-[var(--admin-muted)]">Étape actuelle : </span>
                        <strong className="text-asecna-700">{resume.libelleEtape}</strong>
                    </p>
                </div>

                <Frise etapes={construireFrise(resume)} />
            </section>

            <div className="grid gap-4 sm:grid-cols-2">
                <Carte titre="Période d'essai" lien="/parcours/periodes-essai">
                    {periode ? (
                        <dl className="text-sm space-y-1">
                            <Ligne libelle="Début" valeur={formaterDate(String(periode.dateDebut ?? ''))} />
                            <Ligne libelle="Fin" valeur={formaterDate(String(periode.dateFin ?? ''))} />
                            <Ligne
                                libelle="Renouvellements"
                                valeur={`${periode.nombreRenouvellements ?? 0} / 1`}
                            />
                            <Ligne libelle="Note" valeur={formaterNote(String(periode.note ?? ''))} />
                        </dl>
                    ) : (
                        <EtatVide
                            titre="Aucune période d'essai"
                            message="Votre période d'essai sera ouverte par le chef d'unité."
                            icone={Hourglass}
                            compact
                        />
                    )}
                </Carte>

                <Carte titre="Mentorat en cours" lien="/parcours/mes-mentorats">
                    {mentorat ? (
                        <dl className="text-sm space-y-1">
                            <Ligne libelle="Début" valeur={formaterDate(String(mentorat.dateDebut ?? ''))} />
                            <Ligne libelle="Objectifs" valeur={String(mentorat.objectifs ?? '—')} />
                            <Ligne libelle="Note" valeur={formaterNote(String(mentorat.note ?? ''), 'non évalué')} />
                        </dl>
                    ) : (
                        <EtatVide
                            titre="Aucun mentorat"
                            message="Un mentor vous sera affecté si votre période d'essai est concluante (RG8)."
                            icone={HeartHandshake}
                            compact
                        />
                    )}
                </Carte>

                <Carte titre="Formations suivies" lien="/parcours/formations">
                    <p className="text-3xl font-bold text-[var(--text-strong)]">
                        {resume.nombreFormations}
                    </p>
                </Carte>

                <Carte titre="Qualification" lien="/parcours/echeances">
                    {resume.qualification ? (
                        <dl className="text-sm space-y-1">
                            <Ligne
                                libelle="Obtenue le"
                                valeur={formaterDate(resume.qualification.dateObtention)}
                            />
                            <Ligne
                                libelle="Maintien dû le"
                                valeur={formaterDate(resume.qualification.dateEcheanceMaintien)}
                            />
                            {resume.qualification.echue ? (
                                <p className="text-refus-700 font-medium pt-1">
                                    Échéance dépassée de {-resume.qualification.joursAvantEcheance} jours.
                                </p>
                            ) : resume.qualification.enAlerte ? (
                                <p className="text-attente-700 font-medium pt-1">
                                    Maintien à prévoir dans {resume.qualification.joursAvantEcheance} jours (RG20).
                                </p>
                            ) : null}
                        </dl>
                    ) : (
                        <p className="text-sm text-[var(--text-muted)]">Pas encore qualifié.</p>
                    )}
                </Carte>
            </div>

            <p className="text-sm">
                <Link to="/parcours/mes-pieces" className="text-asecna-700 hover:underline">
                    Déposer les pièces de mon dossier →
                </Link>
            </p>
        </div>
    )
}

function Carte({
    titre,
    lien,
    children,
}: {
    titre: string
    lien: string
    children: React.ReactNode
}) {
    return (
        <section className="card">
            <h2 className="font-semibold text-[var(--text-strong)] mb-3">{titre}</h2>
            {children}
            <Link to={lien} className="inline-block mt-3 text-sm text-asecna-700 hover:underline">
                Ouvrir →
            </Link>
        </section>
    )
}

function Ligne({ libelle, valeur }: { libelle: string; valeur: string }) {
    return (
        <div className="flex justify-between gap-4">
            <dt className="text-[var(--text-muted)]">{libelle}</dt>
            <dd className="font-medium text-[var(--text-strong)] text-right">{valeur}</dd>
        </div>
    )
}
