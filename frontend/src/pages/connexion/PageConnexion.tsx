import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Loader2 } from 'lucide-react'

import { messageErreurApi } from '../../api'
import { useAuth } from '../../store/authContextValue'

/**
 * UC1 — S'authentifier (DS01).
 *
 * L'agent saisit son **identifiant** (`prenom.nom`, distinct du matricule) et
 * son mot de passe ; la vue API vérifie les identifiants, journalise la
 * connexion (RG12) et renvoie les rôles, à partir desquels le tableau de bord
 * se compose. Un compte désactivé est refusé avec un message explicite (ENF1).
 *
 * Cette page est routée **hors du `Layout`** (voir `App.tsx`) : elle n'a donc
 * ni barre latérale, ni barre du haut.
 *
 * Disposition : le panneau centré sur la photo, comme dans l'application
 * d'origine — l'unité y tient. `h-screen` et `overflow-hidden` pour qu'elle
 * tienne sur un écran sans défilement ; si l'écran est très court, c'est le
 * panneau qui défile, jamais la page.
 */
export default function PageConnexion() {
    const { utilisateur, connexion, connexionEnCours } = useAuth()
    const naviguer = useNavigate()

    const [identifiant, setIdentifiant] = useState('')
    const [motDePasse, setMotDePasse] = useState('')
    const [motDePasseVisible, setMotDePasseVisible] = useState(false)
    const [erreur, setErreur] = useState<string | null>(null)

    // Déjà connecté : on ne réaffiche pas la page de connexion.
    if (utilisateur) {
        return <Navigate to="/tableau-de-bord" replace />
    }

    async function soumettre(evenement: FormEvent) {
        evenement.preventDefault()
        setErreur(null)
        try {
            await connexion(identifiant.trim(), motDePasse)
            naviguer('/tableau-de-bord', { replace: true })
        } catch (exception) {
            setErreur(messageErreurApi(exception, 'Identifiants invalides.'))
        }
    }

    return (
        <div
            className="h-screen overflow-hidden relative flex items-center justify-center
                       bg-asecna-950 bg-cover bg-center"
            style={{ backgroundImage: "url('/asecna_bg.jpg')" }}
        >
            {/* Voile sombre : il garantit le contraste du texte quelle que
                soit la photo. */}
            <div
                aria-hidden="true"
                className="absolute inset-0 bg-gradient-to-br from-black/75
                           via-asecna-950/70 to-black/85"
            />

            {/* C'est cette colonne qui défile si l'écran est très court. */}
            <div className="relative w-full max-w-md max-h-full overflow-y-auto px-4 py-6">
                <header className="text-center mb-6">
                    <img
                        src="/asecna_logo.png"
                        alt="Logo de l'ASECNA"
                        className="w-20 h-20 object-contain mx-auto mb-3 rounded-full
                                   border-4 border-white/25 bg-white/10 p-1.5"
                    />
                    <h1 className="text-3xl font-bold text-white tracking-wide">ASECNA</h1>
                    <p className="text-asecna-200 text-xs mt-1 uppercase tracking-[0.14em]">
                        Suivi des agents — unité QIP
                    </p>
                    <div className="flex items-center justify-center gap-2 mt-2.5">
                        <span aria-hidden="true" className="h-px w-10 bg-white/25" />
                        <span className="text-white/50 text-xs">
                            Service MIRE-I · Burkina Faso
                        </span>
                        <span aria-hidden="true" className="h-px w-10 bg-white/25" />
                    </div>
                </header>

                <form
                    onSubmit={soumettre}
                    noValidate
                    className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 sm:p-7
                               border border-white/20 shadow-admin-lg"
                >
                    <h2 className="text-lg font-bold text-white mb-1">Connexion</h2>
                    <p className="text-white/60 text-sm mb-5">
                        Votre identifiant est de la forme <strong>prénom.nom</strong>.
                    </p>

                    {erreur && (
                        <p
                            role="alert"
                            className="bg-refus-600/25 border border-refus-500/40 rounded-lg
                                       px-3 py-2 mb-4 text-sm text-white"
                        >
                            {erreur}
                        </p>
                    )}

                    <div className="mb-4">
                        <label
                            htmlFor="identifiant"
                            className="block text-sm font-semibold text-white/90 mb-1.5"
                        >
                            Identifiant
                        </label>
                        <input
                            id="identifiant"
                            name="identifiant"
                            type="text"
                            autoComplete="username"
                            required
                            autoFocus
                            value={identifiant}
                            onChange={(evenement) => setIdentifiant(evenement.target.value)}
                            placeholder="prenom.nom"
                            className="w-full bg-white/10 border border-white/25 rounded-lg
                                       px-3.5 py-2.5 text-white placeholder-white/35 text-sm
                                       focus:outline-none focus:border-asecna-300
                                       focus:ring-4 focus:ring-asecna-400/25 transition"
                        />
                    </div>

                    <div className="mb-5">
                        <label
                            htmlFor="motDePasse"
                            className="block text-sm font-semibold text-white/90 mb-1.5"
                        >
                            Mot de passe
                        </label>
                        <div className="relative">
                            <input
                                id="motDePasse"
                                name="motDePasse"
                                type={motDePasseVisible ? 'text' : 'password'}
                                autoComplete="current-password"
                                required
                                value={motDePasse}
                                onChange={(evenement) => setMotDePasse(evenement.target.value)}
                                placeholder="••••••••"
                                className="w-full bg-white/10 border border-white/25 rounded-lg
                                           px-3.5 py-2.5 pr-11 text-white placeholder-white/35 text-sm
                                           focus:outline-none focus:border-asecna-300
                                           focus:ring-4 focus:ring-asecna-400/25 transition"
                            />
                            <button
                                type="button"
                                onClick={() => setMotDePasseVisible((visible) => !visible)}
                                aria-label={
                                    motDePasseVisible
                                        ? 'Masquer le mot de passe'
                                        : 'Afficher le mot de passe'
                                }
                                tabIndex={-1}
                                className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1
                                           text-white/50 hover:text-white transition-colors"
                            >
                                {motDePasseVisible ? <EyeOff size={16} /> : <Eye size={16} />}
                            </button>
                        </div>
                    </div>

                    <button
                        type="submit"
                        disabled={connexionEnCours || !identifiant || !motDePasse}
                        className="btn btn-primary btn-block btn-lg"
                    >
                        {connexionEnCours ? (
                            <>
                                <Loader2 size={17} className="animate-spin" aria-hidden="true" />
                                Connexion…
                            </>
                        ) : (
                            'Se connecter'
                        )}
                    </button>

                    <p className="mt-5 pt-4 border-t border-white/10 text-center
                                  text-xs text-white/45 leading-relaxed">
                        Accès réservé au personnel de l'unité QIP.<br />
                        En cas de difficulté, contactez votre administrateur.
                    </p>
                </form>

                <p className="text-center text-white/35 text-xs mt-4">
                    Application interne — réseau local, non publiée sur Internet.
                </p>
            </div>
        </div>
    )
}
