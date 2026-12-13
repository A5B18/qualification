import { Link } from 'react-router-dom'

/**
 * Un agent dans une cellule de tableau — pastille et nom.
 *
 * Reprise du `table-media` du template. Les listes d'agents consacraient
 * jusqu'ici deux colonnes à la même personne — « Agent » puis « Matricule » —
 * ou empilaient les deux lignes sans repère visuel. Une pastille d'initiales
 * donne le point d'accroche qui manquait pour suivre une ligne de l'œil.
 *
 * Le matricule ne s'affiche plus : il identifie l'agent dans les pièces de
 * service, pas à l'écran, où le nom suffit. `sousTitre` reste ouvert aux
 * appelants qui ont autre chose à mettre sous le nom.
 */

export interface AgentResumeAffiche {
    id?: number
    matricule?: string
    nomComplet?: string
    prenom?: string
    nom?: string
    photo?: string | null
}

/** Initiales : à partir du prénom et du nom, sinon du nom complet. */
function initiales(agent: AgentResumeAffiche): string {
    if (agent.prenom || agent.nom) {
        return `${agent.prenom?.[0] ?? ''}${agent.nom?.[0] ?? ''}`.toUpperCase()
    }
    const morceaux = (agent.nomComplet ?? '').trim().split(/\s+/)
    if (morceaux.length >= 2) {
        return `${morceaux[0][0]}${morceaux[morceaux.length - 1][0]}`.toUpperCase()
    }
    return (morceaux[0]?.[0] ?? '?').toUpperCase()
}

export default function CelluleAgent({
    agent,
    sousTitre,
    lien = false,
    taille = 'sm',
}: {
    agent: AgentResumeAffiche | null | undefined
    /** Ligne secondaire sous le nom. Sans elle, le nom tient seul. */
    sousTitre?: string
    /** Rend le nom cliquable vers la fiche de l'agent (administrateur). */
    lien?: boolean
    taille?: 'sm' | 'md'
}) {
    if (!agent) {
        return <span className="text-[var(--admin-muted)]">—</span>
    }

    const nom = agent.nomComplet ?? '—'
    const dessous = sousTitre ?? ''

    return (
        <div className="cellule-agent">
            {agent.photo ? (
                <img
                    src={agent.photo}
                    alt=""
                    aria-hidden="true"
                    className={`avatar avatar-${taille}`}
                />
            ) : (
                <span aria-hidden="true" className={`avatar avatar-${taille}`}>
                    {initiales(agent)}
                </span>
            )}

            <span className="min-w-0">
                {lien && agent.id ? (
                    <Link
                        to={`/comptes/utilisateurs/${agent.id}`}
                        className="block font-semibold text-[var(--admin-text)]
                                   hover:text-asecna-700 truncate"
                    >
                        {nom}
                    </Link>
                ) : (
                    <span className="block font-semibold text-[var(--admin-text)] truncate">
                        {nom}
                    </span>
                )}
                {dessous && (
                    <span className="block text-xs font-mono text-[var(--admin-muted)] truncate">
                        {dessous}
                    </span>
                )}
            </span>
        </div>
    )
}
