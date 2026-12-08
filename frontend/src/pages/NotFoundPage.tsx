import { Link, useLocation } from 'react-router-dom'
import { Compass } from 'lucide-react'

/**
 * Page affichée pour toute URL ne correspondant à aucune route.
 *
 * Anatomie de la page d'erreur du template DAPPN : le code en gros, la
 * carte posée au milieu, et le retour vers un point connu.
 *
 * L'adresse demandée est rappelée : c'est souvent une faute de frappe, ou un
 * lien périmé — et sans elle, l'utilisateur ne sait pas quoi signaler.
 *
 * La page s'affiche **dans** la mise en page de l'application (App.tsx) : la
 * hauteur ne vaut donc plus tout l'écran, sinon la carte descendait sous la
 * barre du haut.
 */
export default function NotFoundPage() {
    const emplacement = useLocation()

    return (
        <div className="min-h-[60vh] flex items-center justify-center p-6">
            <div className="carte-erreur">
                <p className="code-erreur">404</p>

                <Compass
                    size={36}
                    aria-hidden="true"
                    className="mx-auto mb-4 text-[var(--admin-muted)]"
                />

                <h1 className="text-xl font-bold text-[var(--admin-text)]">
                    Page introuvable
                </h1>

                <p className="text-sm text-[var(--admin-muted)] mt-2">
                    L'adresse demandée n'existe pas, ou n'est plus accessible.
                </p>

                <p className="mt-3 px-3 py-2 rounded-lg bg-[var(--admin-surface-soft)]
                              border border-[var(--admin-border)] font-mono text-xs
                              text-[var(--admin-muted)] break-all">
                    {emplacement.pathname}
                </p>

                <Link to="/tableau-de-bord" className="btn btn-primary mt-6">
                    Retour au tableau de bord
                </Link>
            </div>
        </div>
    )
}
