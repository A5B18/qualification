import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
    ArrowRight,
    Award,
    BookUser,
    ClipboardList,
    GraduationCap,
    ListChecks,
    ShieldAlert,
    ShieldCheck,
    Stamp,
    type LucideIcon,
} from 'lucide-react'

import {
    authentificationApi,
    messageErreurApi,
    periodesEssaiApi,
    qualificationsApi,
} from '../../api'
import type { LibelleRole, TableauDeBord } from '../../types'
import EtatVide from '../../components/ui/EtatVide'
import { INTITULES_ROLES } from '../../types'
import { useAuth } from '../../store/authContextValue'

/**
 * UC1 — tableau de bord d'accueil.
 *
 * Le dossier demande « une page React d'accueil qui affiche un bloc par rôle
 * détenu » (section 3). Les blocs et leurs indicateurs sont calculés côté
 * serveur, à partir des rôles réellement attribués (RG22).
 *
 * Les indicateurs du module « parcours » (RG3 et RG20) sont demandés ici, et
 * non par le serveur : le diagramme de paquetages (figure D1) veut que
 * `comptes` ne dépende d'aucune autre application.
 */
/**
 * Pictogramme et teinte de chaque bloc. Purement decoratif : le bloc lui-meme
 * et ses indicateurs viennent du serveur, a partir des roles reellement
 * attribues (RG22).
 */
const PRESENTATION_ROLE: Record<
    string,
    { icone: LucideIcon; teinte: string; metrique: string }
> = {
    // Le bleu ciel du logo remplace le marine sur les tuiles : le marine
    // reste à l'action principale et au texte fort.
    administrateur: { icone: ShieldCheck, teinte: 'bg-ciel-100 text-ciel-700', metrique: 'metrique-info' },
    agent: { icone: GraduationCap, teinte: 'bg-ciel-100 text-ciel-700', metrique: 'metrique-info' },
    mentor: { icone: BookUser, teinte: 'bg-succes-100 text-succes-700', metrique: 'metrique-succes' },
    evaluateur: { icone: ListChecks, teinte: 'bg-ciel-100 text-ciel-700', metrique: 'metrique-info' },
    instructeur: { icone: Award, teinte: 'bg-attente-100 text-attente-700', metrique: 'metrique-attente' },
    chefUnite: { icone: Stamp, teinte: 'bg-refus-100 text-refus-700', metrique: 'metrique-refus' },
    responsable: { icone: ClipboardList, teinte: 'bg-succes-100 text-succes-700', metrique: 'metrique-succes' },
}

export default function PageTableauDeBord() {
    const { utilisateur } = useAuth()
    const [donnees, setDonnees] = useState<TableauDeBord | null>(null)
    const [erreur, setErreur] = useState<string | null>(null)
    const [chargement, setChargement] = useState(true)
    // RG3 — périodes d'essai à évaluer ; RG20 — maintiens à prévoir.
    const [essaisAEvaluer, setEssaisAEvaluer] = useState<number | null>(null)
    const [maintiensAPrevoir, setMaintiensAPrevoir] = useState<number | null>(null)

    useEffect(() => {
        let annule = false
        authentificationApi
            .tableauDeBord()
            .then((reponse) => {
                if (!annule) setDonnees(reponse.data)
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

    // Indicateurs du module « parcours ». Un refus (403) est normal lorsque
    // le rôle ne donne pas accès à ces écrans : on n'affiche alors rien.
    useEffect(() => {
        let annule = false
        periodesEssaiApi
            .aEvaluer()
            .then((r) => { if (!annule) setEssaisAEvaluer(r.data.count) })
            .catch(() => undefined)
        qualificationsApi
            .echeances()
            .then((r) => { if (!annule) setMaintiensAPrevoir(r.data.count) })
            .catch(() => undefined)
        return () => {
            annule = true
        }
    }, [])

    if (chargement) {
        return <p className="text-[var(--text-muted)]">Chargement du tableau de bord…</p>
    }

    if (erreur) {
        return (
            <p role="alert" className="alerte alerte-erreur">
                {erreur}
            </p>
        )
    }

    const blocs = donnees?.blocs ?? []

    /** Indicateurs du module « parcours », selon le rôle du bloc. */
    function indicateursParcours(role: string) {
        const supplementaires: { libelle: string; valeur: number | string }[] = []
        if (
            (role === 'chefUnite' || role === 'evaluateur')
            && essaisAEvaluer !== null
        ) {
            supplementaires.push({
                libelle:"Évaluations d'essai à lancer", valeur: essaisAEvaluer,
            })
        }
        if (
            (role === 'responsable' || role === 'chefUnite')
            && maintiensAPrevoir !== null
        ) {
            supplementaires.push({
                libelle: 'Maintiens à prévoir (3 mois)', valeur: maintiensAPrevoir,
            })
        }
        return supplementaires
    }

    /**
     * Les chiffres à mettre en vedette, tous rôles confondus.
     *
     * On s'en tient aux trois premiers : au-delà, la rangée de cartes cesse
     * d'attirer l'œil, et les mêmes chiffres restent lisibles dans le bloc de
     * leur rôle juste en dessous.
     */
    const indicateursEnVedette = blocs
        .flatMap((bloc) =>
            [...bloc.indicateurs, ...indicateursParcours(bloc.role)].map(
                (indicateur) => ({ ...indicateur, role: bloc.role }),
            ),
        )
        .slice(0, 3)

    return (
        <div className="space-y-6">
            <header>
                <h1 className="content-title">
                    Bonjour {utilisateur?.prenom}
                </h1>
                <p className="text-sm text-[var(--text-muted)] mt-1">
                    {utilisateur?.matricule}
                    {utilisateur?.unite && ` · ${utilisateur.unite.libelle}`}
                </p>
            </header>

            {blocs.length === 0 ? (
                <div className="card">
                    <EtatVide
                        titre="Aucun rôle ne vous est attribué"
                        message="Sans rôle, aucun écran ne vous est ouvert. Demandez à
                                 l'administrateur de vous en attribuer un : un compte peut
                                 en cumuler plusieurs (RG22)."
                        icone={ShieldAlert}
                    />
                </div>
            ) : (
                <>
                    {/* Chiffres mis en avant : les indicateurs de tous les blocs,
                        pour que l'essentiel se lise d'un coup d'œil. */}
                    {indicateursEnVedette.length > 0 && (
                        <section
                            aria-label="Chiffres clés"
                            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
                        >
                            {indicateursEnVedette.map((indicateur) => {
                                const presentation = PRESENTATION_ROLE[indicateur.role]
                                const Icone = presentation?.icone ?? ClipboardList
                                return (
                                    <article
                                        key={`${indicateur.role}-${indicateur.libelle}`}
                                        // `small-box` porte le liseré de couleur
                                        // de 4 px, signature des métriques du
                                        // template ; la teinte suit le rôle.
                                        className={`small-box ${presentation?.metrique ?? ''}`}
                                    >
                                        <span aria-hidden="true" className="small-box-tile mb-3">
                                            <Icone size={18} />
                                        </span>
                                        <p className="small-box-label">{indicateur.libelle}</p>
                                        <p className="small-box-value">{indicateur.valeur}</p>
                                        <p className="text-xs font-semibold text-asecna-600 mt-1.5">
                                            {INTITULES_ROLES[indicateur.role as LibelleRole]
                                             ?? indicateur.role}
                                        </p>
                                    </article>
                                )
                            })}
                        </section>
                    )}

                    {/* Un bloc par rôle détenu (section 3 du dossier). */}
                    <section
                        aria-label="Blocs par rôle"
                        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
                    >
                        {blocs.map((bloc) => {
                            const presentation = PRESENTATION_ROLE[bloc.role]
                            const Icone = presentation?.icone ?? ClipboardList
                            return (
                                <article key={bloc.role} className="card flex flex-col">
                                    <div className="flex items-start gap-3">
                                        <span
                                            aria-hidden="true"
                                            className={`small-box-tile ${
                                                presentation?.teinte
                                                ?? 'bg-[var(--surface-sunken)] text-[var(--text)]'
                                            }`}
                                        >
                                            <Icone size={18} />
                                        </span>
                                        <div className="min-w-0">
                                            <h2 className="card-title">{bloc.titre}</h2>
                                            <p className="text-[11px] uppercase tracking-[0.08em]
                                                          text-[var(--text-faint)] font-semibold mt-0.5">
                                                {INTITULES_ROLES[bloc.role] ?? bloc.role}
                                            </p>
                                        </div>
                                    </div>

                                    <p className="text-sm text-[var(--text-muted)] mt-3 flex-1">
                                        {bloc.description}
                                    </p>

                                    {(bloc.indicateurs.length > 0
                                      || indicateursParcours(bloc.role).length > 0) && (
                                        <dl className="mt-4 pt-3 border-t border-[var(--border)] space-y-1.5">
                                            {[
                                                ...bloc.indicateurs,
                                                ...indicateursParcours(bloc.role),
                                            ].map((indicateur) => (
                                                <div
                                                    key={indicateur.libelle}
                                                    className="flex items-center justify-between gap-3 text-sm"
                                                >
                                                    <dt className="text-[var(--text-muted)] min-w-0 truncate">
                                                        {indicateur.libelle}
                                                    </dt>
                                                    <dd className="font-bold text-[var(--text-strong)] shrink-0">
                                                        {indicateur.valeur}
                                                    </dd>
                                                </div>
                                            ))}
                                        </dl>
                                    )}

                                    <Link
                                        to={bloc.chemin}
                                        className="mt-4 inline-flex items-center gap-1.5 text-sm
                                                   font-semibold text-asecna-600 hover:text-asecna-700"
                                    >
                                        Ouvrir
                                        <ArrowRight size={15} aria-hidden="true" />
                                    </Link>
                                </article>
                            )
                        })}
                    </section>
                </>
            )}
        </div>
    )
}
