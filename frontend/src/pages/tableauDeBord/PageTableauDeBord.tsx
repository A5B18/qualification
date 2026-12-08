import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
    ArrowRight,
    Award,
    BookCheck,
    BookOpen,
    BookUser,
    Building2,
    CalendarClock,
    CheckCheck,
    ClipboardList,
    CloudUpload,
    Dices,
    Download,
    FileClock,
    GraduationCap,
    HeartHandshake,
    ListChecks,
    Medal,
    PencilLine,
    ShieldAlert,
    ShieldCheck,
    Stamp,
    Users,
    type LucideIcon,
} from 'lucide-react'

import {
    authentificationApi,
    carnetApi,
    copiesApi,
    coursApi,
    documentsApi,
    evaluationsApi,
    mentoratsApi,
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
/**
 * Pictogramme propre à chaque indicateur. Sans lui, les trois tuiles d'un
 * même rôle portaient la même icône : rien ne les distinguait au premier
 * coup d'œil. La clé est le libellé renvoyé par le serveur ou composé ici.
 */
const ICONE_INDICATEUR: Record<string, LucideIcon> = {
    'Comptes actifs': Users,
    'Unités': Building2,
    'Connexions journalisées': FileClock,
    'Évaluations à composer': PencilLine,
    'Notes communiquées': Medal,
    'Documents à télécharger': Download,
    'Mentorats en cours': HeartHandshake,
    'Mentorats à évaluer': BookUser,
    'Copies à corriger': CheckCheck,
    'Corrections à valider': ListChecks,
    'Supports publiés': BookOpen,
    'Brouillons': CloudUpload,
    'Agents de mon unité': Users,
    'Carnets à viser': BookCheck,
    'Documents à valider': Stamp,
    "Évaluations d'essai à lancer": Dices,
    'Maintiens à prévoir (3 mois)': CalendarClock,
}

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
    // Le rouge est la couleur du refus dans toute l'application : sur la
    // tuile du chef d'unité, il faisait lire ses indicateurs comme une
    // alerte. L'or du logo marque mieux le rôle qui vise et valide.
    chefUnite: { icone: Stamp, teinte: 'bg-attente-100 text-attente-700', metrique: 'metrique-attente' },
    responsable: { icone: ClipboardList, teinte: 'bg-succes-100 text-succes-700', metrique: 'metrique-succes' },
}

export default function PageTableauDeBord() {
    const { utilisateur, aUnDesRoles } = useAuth()
    const [donnees, setDonnees] = useState<TableauDeBord | null>(null)
    const [erreur, setErreur] = useState<string | null>(null)
    const [chargement, setChargement] = useState(true)
    // RG3 — périodes d'essai à évaluer ; RG20 — maintiens à prévoir.
    const [essaisAEvaluer, setEssaisAEvaluer] = useState<number | null>(null)
    const [maintiensAPrevoir, setMaintiensAPrevoir] = useState<number | null>(null)
    // Les autres compteurs, par clé ; absents tant que la réponse n'est pas là.
    const [compteurs, setCompteurs] = useState<Record<string, number>>({})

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

    // Indicateurs des autres modules, demandés ici pour la même raison
    // (figure D1). Chaque rôle ne demande que ce qui le concerne ; un refus
    // reste sans effet, la tuile n'apparaît simplement pas.
    useEffect(() => {
        let annule = false
        const poser = (cle: string, valeur: number) => {
            if (!annule) setCompteurs((courants) => ({ ...courants, [cle]: valeur }))
        }
        const ignorer = () => undefined

        if (aUnDesRoles('agent')) {
            // RG15 — le serveur ne renvoie à l'agent que ses propres copies
            // et ses propres documents : les comptes sont déjà les siens.
            Promise.all([evaluationsApi.lister(), copiesApi.lister()])
                .then(([evaluations, copies]) => {
                    const rendues = new Set(
                        (copies.data.results ?? [])
                            .filter((copie) => copie.statut !== 'enCours')
                            .map((copie) => copie.evaluation),
                    )
                    // RG23 puis RG18, exactement comme l'écran « Mes évaluations ».
                    poser('aComposer', (evaluations.data.results ?? []).filter(
                        (evaluation) => evaluation.ouverte && !rendues.has(evaluation.id),
                    ).length)
                })
                .catch(ignorer)
            // RG16 — une note n'existe pour l'agent qu'une fois validée.
            copiesApi.lister({ statut: 'validee' })
                .then((r) => poser('notes', r.data.count)).catch(ignorer)
            // RG17 — seul un document validé se télécharge.
            documentsApi.lister({ statut: 'valide' })
                .then((r) => poser('aTelecharger', r.data.count)).catch(ignorer)
        }

        if (aUnDesRoles('mentor')) {
            mentoratsApi.lister()
                .then((r) => {
                    const miens = r.data.results ?? []
                    poser('mentoratsEnCours', miens.filter((m) => m.enCours).length)
                    // UC9 — un mentorat terminé attend encore sa note.
                    poser('mentoratsAEvaluer', miens.filter(
                        (m) => !m.enCours && m.note === null,
                    ).length)
                })
                .catch(ignorer)
        }

        if (aUnDesRoles('evaluateur')) {
            copiesApi.lister({ statut: 'soumise' })
                .then((r) => poser('aCorriger', r.data.count)).catch(ignorer)
            // UC16 — la note provisoire attend d'être rendue définitive.
            copiesApi.lister({ statut: 'corrigee' })
                .then((r) => poser('aValiderCopie', r.data.count)).catch(ignorer)
        }

        if (aUnDesRoles('instructeur')) {
            coursApi.lister()
                .then((r) => {
                    const miens = (r.data.results ?? []).filter(
                        (cours) => cours.instructeur === utilisateur?.id,
                    )
                    poser('supportsPublies', miens.filter((c) => c.publie).length)
                    poser('brouillons', miens.filter((c) => !c.publie).length)
                })
                .catch(ignorer)
        }

        if (aUnDesRoles('chefUnite')) {
            // UC24, RG10 — un carnet redevient « à viser » dès qu'une activité
            // y est consignée après le visa. Ceux qui n'ont aucune activité ne
            // sont pas comptés : il n'y a rien à viser.
            carnetApi.lister({ valide: 'false' })
                .then((r) => poser('carnetsAViser', (r.data.results ?? []).filter(
                    (carnet) => carnet.nombreElements > 0,
                ).length))
                .catch(ignorer)
        }

        if (aUnDesRoles('chefUnite', 'responsable')) {
            documentsApi.lister({ statut: 'enAttente' })
                .then((r) => poser('documentsAValider', r.data.count)).catch(ignorer)
        }

        return () => {
            annule = true
        }
    }, [aUnDesRoles, utilisateur?.id])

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

    /** Indicateurs des autres modules, selon le rôle du bloc. */
    function indicateursParcours(role: string) {
        const supplementaires: { libelle: string; valeur: number | string }[] = []
        const ajouter = (libelle: string, valeur: number | undefined) => {
            if (valeur !== undefined) supplementaires.push({ libelle, valeur })
        }

        if (role === 'agent') {
            ajouter('Évaluations à composer', compteurs.aComposer)
            ajouter('Notes communiquées', compteurs.notes)
            ajouter('Documents à télécharger', compteurs.aTelecharger)
        }
        if (role === 'mentor') {
            ajouter('Mentorats en cours', compteurs.mentoratsEnCours)
            ajouter('Mentorats à évaluer', compteurs.mentoratsAEvaluer)
        }
        if (role === 'evaluateur') {
            ajouter('Copies à corriger', compteurs.aCorriger)
            ajouter('Corrections à valider', compteurs.aValiderCopie)
        }
        if (role === 'instructeur') {
            ajouter('Supports publiés', compteurs.supportsPublies)
            ajouter('Brouillons', compteurs.brouillons)
        }
        if (role === 'chefUnite') {
            ajouter('Carnets à viser', compteurs.carnetsAViser)
        }
        if (role === 'chefUnite' || role === 'responsable') {
            ajouter('Documents à valider', compteurs.documentsAValider)
        }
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
                                const Icone = ICONE_INDICATEUR[indicateur.libelle]
                                    ?? presentation?.icone ?? ClipboardList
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
                                        {/* RG22 — le rôle n'est rappelé que
                                            lorsque le compte en cumule
                                            plusieurs : sinon il se répétait
                                            sous chacune des trois tuiles. */}
                                        {blocs.length > 1 && (
                                            <p className="text-xs font-semibold text-asecna-600 mt-1.5">
                                                {INTITULES_ROLES[indicateur.role as LibelleRole]
                                                 ?? indicateur.role}
                                            </p>
                                        )}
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
