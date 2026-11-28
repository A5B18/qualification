/**
 * Messages d'action — une pile flottante, toujours visible.
 *
 * Chaque écran portait son propre état de message (`flash`, `actionMsg`,
 * `notify`), rendu dans un bandeau *en haut du contenu*. Conséquence : on
 * crée un examen depuis le bas de la page, la fenêtre se referme… et la
 * confirmation s'affiche à 800 pixels au-dessus, hors de l'écran. Rien ne
 * semblait se passer.
 *
 * Deux pages (Unités, Registre) n'avaient même aucun mécanisme de message.
 *
 * Cette pile est posée une fois pour toute l'application, en position fixe :
 * le message arrive au même endroit quel que soit l'écran et quel que soit le
 * défilement.
 */

import {
    useCallback, useEffect, useMemo, useRef, useState, type ReactNode,
} from 'react'
import { AlertTriangle, CheckCircle2, Info, X } from 'lucide-react'

import { ToastContext, type Toast, type ToastTone } from './toastContext'

/** Durée d'affichage : assez pour lire une phrase, assez court pour ne pas gêner. */
const DISMISS_AFTER_MS = 5000

const TONES: Record<ToastTone, { icon: typeof CheckCircle2; className: string }> = {
    success: { icon: CheckCircle2, className: 'bg-success-50 border-success-200 text-success-800 dark:bg-success-500/15 dark:text-success-400 dark:border-success-500/30' },
    error: { icon: AlertTriangle, className: 'bg-danger-50 border-danger-200 text-danger-800 dark:bg-danger-500/15 dark:text-danger-400 dark:border-danger-500/30' },
    info: { icon: Info, className: 'bg-info-50 border-info-200 text-info-800 dark:bg-info-500/15 dark:text-info-400 dark:border-info-500/30' },
}

export function ToastProvider({ children }: { children: ReactNode }) {
    const [toasts, setToasts] = useState<Toast[]>([])
    const nextId = useRef(1)
    // Les minuteries sont annulées au démontage : sans cela, un `setToasts`
    // après démontage déclenche un avertissement React et fuit la fermeture.
    const timers = useRef<number[]>([])

    useEffect(() => () => timers.current.forEach(window.clearTimeout), [])

    const dismiss = useCallback((id: number) => {
        setToasts(current => current.filter(toast => toast.id !== id))
    }, [])

    const notify = useCallback((text: string, tone: ToastTone = 'success') => {
        const id = nextId.current++
        setToasts(current => [...current, { id, tone, text }])
        timers.current.push(window.setTimeout(() => dismiss(id), DISMISS_AFTER_MS))
    }, [dismiss])

    const notifyError = useCallback((text: string) => notify(text, 'error'), [notify])

    const api = useMemo(() => ({ notify, notifyError, dismiss }), [notify, notifyError, dismiss])

    return (
        <ToastContext.Provider value={api}>
            {children}
            <ToastStack toasts={toasts} onDismiss={dismiss} />
        </ToastContext.Provider>
    )
}

function ToastStack({ toasts, onDismiss }: {
    toasts: Toast[]; onDismiss: (id: number) => void
}) {
    if (toasts.length === 0) return null
    return (
        <div
            // `aria-live` : un lecteur d'écran annonce le message sans que
            // l'utilisateur ait à le chercher.
            aria-live="polite"
            aria-atomic="false"
            className="fixed z-[100] bottom-4 right-4 left-4 sm:left-auto sm:w-96 flex flex-col gap-2 print:hidden"
        >
            {toasts.map(toast => {
                const { icon: Icon, className } = TONES[toast.tone]
                return (
                    <div
                        key={toast.id}
                        role={toast.tone === 'error' ? 'alert' : 'status'}
                        className={`flex items-start gap-2.5 p-3 pr-2 rounded-xl border shadow-lg text-sm ${className}`}
                    >
                        <Icon size={16} className="shrink-0 mt-0.5" aria-hidden="true" />
                        <span className="flex-1 break-words">{toast.text}</span>
                        <button
                            onClick={() => onDismiss(toast.id)}
                            aria-label="Fermer le message"
                            className="shrink-0 p-1 rounded-lg hover:bg-black/5"
                        >
                            <X size={14} aria-hidden="true" />
                        </button>
                    </div>
                )
            })}
        </div>
    )
}
