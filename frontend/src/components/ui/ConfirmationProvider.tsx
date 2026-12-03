import { useCallback, useRef, useState, type ReactNode } from 'react'
import { AlertTriangle, HelpCircle, ShieldAlert } from 'lucide-react'

import Modal from './Modal'
import {
    ConfirmationContext,
    type DemandeConfirmation,
} from './confirmationContext'

/**
 * Fournisseur de la demande de confirmation.
 *
 * Une seule boîte pour toute l'application : `confirmer()` renvoie une
 * promesse que le composant résout selon le bouton choisi. Les écrans
 * écrivent donc `if (!(await confirmer({...}))) return`, sans gérer d'état.
 *
 * Pourquoi pas `window.confirm` : la boîte du navigateur ne permet ni de
 * nommer la conséquence, ni de distinguer la gravité, ni d'exiger une saisie
 * sur les actions irréversibles — et elle jure avec le reste de l'interface.
 */

const ICONES = {
    normal: HelpCircle,
    avertissement: AlertTriangle,
    danger: ShieldAlert,
} as const

const CLASSES_BOUTON = {
    normal: 'btn btn-primary',
    avertissement: 'btn btn-warning',
    danger: 'btn btn-danger',
} as const

export function ConfirmationProvider({ children }: { children: ReactNode }) {
    const [demande, setDemande] = useState<DemandeConfirmation | null>(null)
    const [saisie, setSaisie] = useState('')
    const resoudre = useRef<((accepte: boolean) => void) | null>(null)

    const confirmer = useCallback((nouvelle: DemandeConfirmation) => {
        setSaisie('')
        setDemande(nouvelle)
        return new Promise<boolean>((resolve) => {
            resoudre.current = resolve
        })
    }, [])

    const repondre = useCallback((accepte: boolean) => {
        setDemande(null)
        setSaisie('')
        resoudre.current?.(accepte)
        resoudre.current = null
    }, [])

    const gravite = demande?.gravite ?? 'normal'
    const Icone = ICONES[gravite]

    // Une saisie attendue bloque le bouton tant que le mot n'est pas recopié.
    const saisieRequise = demande?.saisieAttendue
    const saisieValide = !saisieRequise
        || saisie.trim().toUpperCase() === saisieRequise.toUpperCase()

    return (
        <ConfirmationContext.Provider value={confirmer}>
            {children}

            <Modal
                ouvert={demande !== null}
                titre={demande?.titre ?? ''}
                gravite={gravite}
                icone={<Icone size={18} aria-hidden="true" />}
                onFermer={() => repondre(false)}
                actions={
                    <>
                        <button
                            type="button"
                            className="btn btn-secondary"
                            onClick={() => repondre(false)}
                        >
                            Annuler
                        </button>
                        <button
                            type="button"
                            className={CLASSES_BOUTON[gravite]}
                            disabled={!saisieValide}
                            onClick={() => repondre(true)}
                        >
                            {demande?.libelleAction ?? 'Confirmer'}
                        </button>
                    </>
                }
            >
                {demande?.message && (
                    <p className="text-sm text-[var(--admin-text)]">{demande.message}</p>
                )}

                {demande?.consequence && (
                    <p
                        className={`alerte mt-3 ${
                            gravite === 'danger' ? 'alerte-erreur' : 'alerte-alerte'
                        }`}
                    >
                        {demande.consequence}
                    </p>
                )}

                {saisieRequise && (
                    <div className="mt-4">
                        <label htmlFor="saisie-confirmation" className="form-label">
                            Pour confirmer, saisissez{' '}
                            <strong className="font-mono">{saisieRequise}</strong>
                        </label>
                        <input
                            id="saisie-confirmation"
                            type="text"
                            autoComplete="off"
                            value={saisie}
                            onChange={(evenement) => setSaisie(evenement.target.value)}
                            className="form-control font-mono"
                        />
                    </div>
                )}
            </Modal>
        </ConfirmationContext.Provider>
    )
}
