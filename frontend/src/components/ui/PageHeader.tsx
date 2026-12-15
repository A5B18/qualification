/**
 * En-tête de contenu — titre, fil d'Ariane, actions de l'écran.
 *
 * Chaque page écrivait son propre en-tête : un `<h1>` aux classes recopiées,
 * un sous-titre tantôt présent tantôt absent, le bouton d'action principal
 * posé à des hauteurs différentes, et aucun fil d'Ariane — on ne savait pas
 * d'où l'on venait dans les écrans de détail.
 *
 * C'est l'en-tête de contenu d'un tableau de bord d'administration : il tient
 * le même rôle sur toutes les pages, et les actions principales se trouvent
 * toujours au même endroit.
 *
 * Usage :
 *
 *     <PageHeader
 *         titre="Évaluations"
 *         icone={Award}
 *         sousTitre={`${exams.length} examens · ${sessions.length} sessions`}
 *         fil={[{ label: 'Évaluations' }]}
 *         actions={<Button icon={Plus}>Créer un examen</Button>}
 *     />
 */

import { Link, useLocation } from 'react-router-dom'
import { ChevronRight, Home, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

import { useAuth } from '../../store/authContextValue'
import { premierEcranDeRubrique, type EntreeMenu } from '../menu'

export interface MaillonFil {
    label: string
    /**
     * Destination explicite. Sur le dernier maillon elle est ignorée : on ne
     * lie pas la page courante. Sur les autres, elle est facultative — un
     * maillon qui porte le nom d'une rubrique du menu (« Administration »,
     * « Parcours ») trouve sa destination tout seul.
     */
    to?: string
}

export interface PageHeaderProps {
    titre: string
    icone?: LucideIcon
    sousTitre?: ReactNode
    /** Fil d'Ariane, sans le maillon « Tableau de bord » qui est ajouté. */
    fil?: MaillonFil[]
    actions?: ReactNode
}

export default function PageHeader({
    titre, icone: Icone, sousTitre, fil = [], actions,
}: PageHeaderProps) {
    const { aUnDesRoles } = useAuth()
    const cheminCourant = useLocation().pathname

    // Même règle d'affichage que le menu : l'administrateur ouvre tous les
    // écrans de suivi, les écrans personnels exceptés — ils ne montrent que
    // les données de leur titulaire et s'ouvriraient vides.
    const estAdministrateur = aUnDesRoles('administrateur')
    const peutVoir = (entree: EntreeMenu) =>
        entree.roles.length === 0
        || aUnDesRoles(...entree.roles)
        || (estAdministrateur && !entree.personnel)

    /**
     * Chaque maillon sait désormais où il mène.
     *
     * Le premier porte le nom d'une rubrique du menu, qui n'est pas un écran :
     * il ne menait nulle part, et rien ne le disait. Il ramène maintenant au
     * premier écran de sa rubrique — depuis « Journal des connexions »,
     * « Administration » revient aux « Comptes et dossiers ».
     *
     * Deux maillons restent du texte simple, et c'est voulu : le dernier, qui
     * est la page ouverte, et celui qui désignerait la page où l'on se trouve
     * déjà. Un lien vers soi-même n'avance personne.
     */
    const maillons = fil.map((maillon, index) => {
        const dernier = index === fil.length - 1
        const destination = dernier
            ? undefined
            : maillon.to ?? premierEcranDeRubrique(maillon.label, peutVoir)
        return {
            ...maillon,
            dernier,
            destination: destination === cheminCourant ? undefined : destination,
        }
    })

    return (
        <header className="content-header">
            <div className="min-w-0">
                {/* Le fil part toujours du tableau de bord : c'est le point de
                    repère commun à tous les rôles. */}
                <nav aria-label="Fil d'Ariane" className="breadcrumb mb-1.5">
                    {/* Sur le tableau de bord lui-meme, le premier maillon ne
                        mene nulle part : un lien vers la page courante n'aide
                        personne et trompe le lecteur d'ecran. */}
                    {fil.length === 0 ? (
                        <span aria-current="page" className="flex items-center gap-1">
                            <Home size={11} aria-hidden="true" />
                            <span className="sr-only sm:not-sr-only">Tableau de bord</span>
                        </span>
                    ) : (
                        <Link to="/tableau-de-bord" className="flex items-center gap-1">
                            <Home size={11} aria-hidden="true" />
                            <span className="sr-only sm:not-sr-only">Tableau de bord</span>
                        </Link>
                    )}
                    {maillons.map((maillon, i) => (
                        <span key={`${maillon.label}-${i}`} className="flex items-center gap-1.5">
                            <ChevronRight size={11} aria-hidden="true" className="opacity-60" />
                            {maillon.destination ? (
                                <Link to={maillon.destination}>{maillon.label}</Link>
                            ) : (
                                // `aria-current` ne désigne que la page ouverte.
                                // Il était posé sur chaque maillon inerte, et
                                // le lecteur d'écran en annonçait deux.
                                <span aria-current={maillon.dernier ? 'page' : undefined}>
                                    {maillon.label}
                                </span>
                            )}
                        </span>
                    ))}
                </nav>

                {/* La rubrique au-dessus du titre : l'« eyebrow » du template. */}
                {fil.length > 1 && <p className="eyebrow mb-1">{fil[0].label}</p>}

                <h1 className="content-title">
                    {Icone && (
                        <span className="page-icon">
                            <Icone size={22} aria-hidden="true" />
                        </span>
                    )}
                    {titre}
                </h1>
                {sousTitre && <p className="content-subtitle">{sousTitre}</p>}
            </div>

            {actions && (
                <div className="flex items-center gap-2 flex-wrap shrink-0">{actions}</div>
            )}
        </header>
    )
}

/**
 * Carte de métrique — anatomie de TailAdmin.
 *
 * Une tuile d'icône carrée en haut, puis le libellé et la valeur en bas à
 * gauche, l'indication d'écart alignée à droite. C'est le dessin de
 * `metric-card.tsx` de TailAdmin React 2.5.1, et non le gros chiffre centré
 * des tableaux de bord de la génération précédente : la tuile donne un point
 * d'accroche à l'œil, et le pied laisse la place à l'information qui qualifie
 * le chiffre.
 *
 * Quand une destination existe, **toute la surface** est cliquable : les
 * cartes du tableau de bord affichaient « 3 décisions en attente » sans qu'on
 * puisse cliquer dessus pour les voir.
 */
/**
 * Teinte du liseré de 4 px porté par `.small-box`.
 *
 * La feuille de style lit `--teinte-metrique` ; `--small-box-tint`, employé
 * jusqu'ici, n'était lu par personne — et les familles `success`, `warning`,
 * `info` et `accent` n'existent pas sous ces noms dans le thème (elles s'y
 * appellent `succes`, `attente`, `ciel`). La propriété `teinte` était donc
 * sans effet : toutes les cartes portaient le marine par défaut.
 *
 * Le liseré est décoratif : il peut porter l'or franc du logo, qui n'aurait
 * pas le contraste voulu pour du texte.
 */
const TEINTES_METRIQUE: Record<string, string> = {
    asecna: 'var(--admin-primary)',
    success: 'var(--color-succes-600)',
    warning: 'var(--admin-accent)',
    danger: 'var(--color-refus-600)',
    info: 'var(--color-ciel-400)',
    accent: 'var(--admin-accent)',
}

export function StatBox({
    valeur, libelle, icone: Icone, teinte = 'asecna', to, onClick, titre, ecart,
}: {
    valeur: ReactNode
    libelle: string
    icone?: LucideIcon
    /** Famille de la palette : asecna, success, warning, danger, info, accent. */
    teinte?: 'asecna' | 'success' | 'warning' | 'danger' | 'info' | 'accent'
    to?: string
    onClick?: () => void
    titre?: string
    /** Pastille de droite : une variation, un reste à traiter, un seuil. */
    ecart?: ReactNode
}) {
    const style = { '--teinte-metrique': TEINTES_METRIQUE[teinte] } as React.CSSProperties

    const contenu = (
        <>
            {Icone && (
                <span className="small-box-tile">
                    <Icone size={22} aria-hidden="true" />
                </span>
            )}
            <div className="small-box-foot">
                <div className="min-w-0">
                    <span className="small-box-label">{libelle}</span>
                    <p className="small-box-value">{valeur}</p>
                </div>
                {ecart}
            </div>
        </>
    )

    if (to) {
        return (
            <Link to={to} className="small-box" style={style} title={titre ?? `Ouvrir : ${libelle}`}>
                {contenu}
            </Link>
        )
    }
    if (onClick) {
        return (
            <button
                type="button"
                onClick={onClick}
                className="small-box text-left"
                style={style}
                title={titre ?? libelle}
            >
                {contenu}
            </button>
        )
    }
    // Sans destination, la carte n'imite pas un bouton : pas de survol, pas
    // de curseur en main. Un élément qui réagit sans rien faire est pire
    // qu'un élément franchement inerte.
    return <div className="small-box" style={style}>{contenu}</div>
}
