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

import { Link } from 'react-router-dom'
import { ChevronRight, Home, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

export interface MaillonFil {
    label: string
    /** Absent sur le dernier maillon : on ne lie pas la page courante. */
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
    return (
        <header className="content-header">
            <div className="min-w-0">
                {/* Le fil part toujours du tableau de bord : c'est le point de
                    repère commun à tous les rôles. */}
                <nav aria-label="Fil d'Ariane" className="breadcrumb mb-1.5">
                    <Link to="/dashboard" className="flex items-center gap-1 hover:text-asecna-700">
                        <Home size={11} aria-hidden="true" />
                        <span className="sr-only sm:not-sr-only">Tableau de bord</span>
                    </Link>
                    {fil.map((maillon, i) => (
                        <span key={`${maillon.label}-${i}`} className="flex items-center gap-1.5">
                            <ChevronRight size={11} aria-hidden="true" className="opacity-60" />
                            {maillon.to ? (
                                <Link to={maillon.to}>{maillon.label}</Link>
                            ) : (
                                <span aria-current="page" className="text-gray-600">{maillon.label}</span>
                            )}
                        </span>
                    ))}
                </nav>

                <h1 className="content-title">
                    {Icone && <Icone size={21} className="text-asecna-600" aria-hidden="true" />}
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
 * Encadré de statistique.
 *
 * Donne au chiffre une teinte et, quand une destination existe, rend
 * **toute la surface** cliquable : les cartes du tableau de bord affichaient
 * « 3 décisions en attente » sans qu'on puisse cliquer dessus pour les voir.
 */
export function StatBox({
    valeur, libelle, icone: Icone, teinte = 'asecna', to, onClick, titre,
}: {
    valeur: ReactNode
    libelle: string
    icone?: LucideIcon
    /** Famille de la palette : asecna, success, warning, danger, info, accent. */
    teinte?: 'asecna' | 'success' | 'warning' | 'danger' | 'info' | 'accent'
    to?: string
    onClick?: () => void
    titre?: string
}) {
    const style = { '--small-box-tint': `var(--color-${teinte}-500)` } as React.CSSProperties

    const contenu = (
        <>
            <div className="small-box-value">{valeur}</div>
            <div className="small-box-label">{libelle}</div>
            {Icone && <Icone size={44} className="small-box-icon" aria-hidden="true" />}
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
    // Sans destination, l'encadré n'imite pas un bouton : pas de survol, pas
    // de curseur en main. Un élément qui réagit sans rien faire est pire
    // qu'un élément inerte.
    return <div className="small-box" style={style}>{contenu}</div>
}
