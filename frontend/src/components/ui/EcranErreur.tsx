import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ShieldAlert, type LucideIcon } from 'lucide-react'

/**
 * Écran d'impasse affiché *à l'intérieur* du cadre : accès refusé, fiche
 * introuvable, action déjà accomplie.
 *
 * La page 404 soigne son message — icône, carte centrée, retour vers un
 * point connu — alors que ces trois cas-là se contentaient d'une phrase
 * posée sur le fond. Ils partagent désormais la même anatomie. L'utilisateur
 * qui bute sur un mur doit comprendre *pourquoi*, et savoir où aller
 * ensuite : sans issue, il ne lui reste que le bouton « précédent ».
 */
export default function EcranErreur({
    titre,
    message,
    icone: Icone = ShieldAlert,
    ton = 'neutre',
    action,
}: {
    titre: string
    message: ReactNode
    icone?: LucideIcon
    /** `refus` teinte l'icône en rouge : l'accès est bloqué, pas seulement vide. */
    ton?: 'neutre' | 'refus'
    /** Issue proposée ; par défaut, le retour au tableau de bord. */
    action?: { libelle: string; vers: string }
}) {
    const issue = action ?? { libelle: 'Retour au tableau de bord', vers: '/tableau-de-bord' }

    return (
        <div className="flex justify-center py-10">
            <div className="carte-erreur">
                <span
                    aria-hidden="true"
                    className={`page-icon mx-auto mb-4 ${
                        ton === 'refus' ? 'page-icon-refus' : ''
                    }`}
                >
                    <Icone size={22} />
                </span>

                <h1 className="text-xl font-bold text-[var(--admin-text)]">{titre}</h1>

                <p className="text-sm text-[var(--admin-muted)] mt-2">{message}</p>

                <Link to={issue.vers} className="btn btn-primary mt-6">
                    {issue.libelle}
                </Link>
            </div>
        </div>
    )
}
