/**
 * Bouton — variantes nommées, et un motif obligatoire quand il est désactivé.
 *
 * Sur les 130 contrôles de l'application, 17 étaient désactivés et **16 sans
 * la moindre explication** : un bouton grisé, rien d'autre. C'est très
 * exactement ce qui se lit comme « un bouton qui ne marche pas ». Rien, dans
 * l'interface, ne disait qu'il manquait une pièce jointe, qu'un champ était
 * vide ou qu'un rôle manquait.
 *
 * Le type de ce composant rend ce cas impossible : `disabled` exige
 * `disabledReason`, servi en infobulle et annoncé aux lecteurs d'écran. Un
 * bouton reste donc toujours explicable.
 *
 * Usage :
 *
 *     <Button variant="primary" icon={Plus} onClick={…}>Créer un examen</Button>
 *
 *     <Button
 *         variant="success"
 *         disabled={!scoreValide}
 *         disabledReason="Saisir d'abord une note comprise entre 0 et 10."
 *     >
 *         Enregistrer la note
 *     </Button>
 */

import type { ButtonHTMLAttributes, ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'

export type ButtonVariant =
    | 'primary' | 'secondary' | 'success' | 'danger' | 'info' | 'warning'
    | 'ghost'
    | 'soft-success' | 'soft-danger' | 'soft-info' | 'soft-asecna'

export type ButtonSize = 'sm' | 'md' | 'lg'

type NativeProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'className' | 'disabled'>

/**
 * Soit le bouton est actif, soit il est désactivé **et** porte son motif.
 *
 * L'union est le cœur du composant : dès que `disabled` est passé — fût-ce
 * une condition calculée — `disabledReason` devient obligatoire. Un bouton
 * inerte et muet ne peut donc plus être écrit par distraction. Ne rien passer
 * du tout reste permis : le bouton est alors simplement actif.
 */
type EtatProps =
    | { disabled?: undefined; disabledReason?: never }
    | { disabled: boolean; disabledReason: string }

export type ButtonProps = NativeProps & EtatProps & {
    variant?: ButtonVariant
    size?: ButtonSize
    /** Icône posée avant le libellé. */
    icon?: LucideIcon
    /** Icône posée après le libellé (chevron, lien externe…). */
    iconAfter?: LucideIcon
    /** Action en cours : le bouton se verrouille et annonce l'attente. */
    loading?: boolean
    /** Libellé affiché pendant l'attente, à défaut du libellé courant. */
    loadingLabel?: string
    /** Occupe toute la largeur disponible (formulaires, fenêtres). */
    block?: boolean
    /** Bouton réduit à son icône : `children` sert alors de nom accessible. */
    iconOnly?: boolean
    /** Classes supplémentaires, pour la mise en page uniquement. */
    className?: string
    children?: ReactNode
}

const TAILLES: Record<ButtonSize, string> = {
    sm: 'btn-sm',
    md: '',
    lg: 'btn-lg',
}

export default function Button({
    variant = 'primary',
    size = 'md',
    icon: Icon,
    iconAfter: IconAfter,
    loading = false,
    loadingLabel,
    block = false,
    iconOnly = false,
    disabled = false,
    disabledReason,
    className = '',
    children,
    title,
    type = 'button',
    ...rest
}: ButtonProps) {
    // Une action en cours verrouille le bouton : sans cela, un double clic
    // envoie deux fois la même requête.
    const inactif = disabled || loading

    const classes = [
        'btn', `btn-${variant}`, TAILLES[size],
        block ? 'btn-block' : '',
        iconOnly ? 'btn-icon' : '',
        className,
    ].filter(Boolean).join(' ')

    // L'infobulle dit pourquoi le bouton n'agit pas ; elle l'emporte sur le
    // `title` habituel, qui décrit l'action et n'a plus cours ici.
    const infobulle = loading
        ? (loadingLabel ?? 'Action en cours…')
        : (disabled ? disabledReason : title)

    const libelle = loading && loadingLabel ? loadingLabel : children

    return (
        <button
            {...rest}
            type={type}
            disabled={inactif}
            title={infobulle}
            // Un lecteur d'écran annonce le motif, pas seulement l'état grisé.
            aria-disabled={inactif || undefined}
            aria-label={iconOnly && typeof children === 'string' ? children : rest['aria-label']}
            aria-busy={loading || undefined}
            className={classes}
        >
            {loading ? (
                <span
                    aria-hidden="true"
                    className="inline-block w-3.5 h-3.5 rounded-full border-2 border-current border-t-transparent animate-spin"
                />
            ) : Icon ? (
                <Icon size={size === 'sm' ? 13 : 15} aria-hidden="true" className="shrink-0" />
            ) : null}

            {!iconOnly && libelle}

            {IconAfter && !loading && (
                <IconAfter size={size === 'sm' ? 13 : 15} aria-hidden="true" className="shrink-0" />
            )}
        </button>
    )
}
