import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'

import { messageErreurApi } from '../../api'
import { useAuth } from '../../store/authContextValue'

/**
 * UC1 — S'authentifier (DS01).
 *
 * L'agent saisit son identifiant et son mot de passe ; la vue API vérifie les
 * identifiants, journalise la connexion (RG12) et renvoie les rôles, à partir
 * desquels le tableau de bord se compose.
 *
 * Un compte désactivé est refusé avec un message explicite (réponse P2).
 */
export default function PageConnexion() {
    const { utilisateur, connexion, connexionEnCours } = useAuth()
    const naviguer = useNavigate()

    const [identifiant, setIdentifiant] = useState('')
    const [motDePasse, setMotDePasse] = useState('')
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
        <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4">
            <div className="w-full max-w-md">
                <header className="text-center mb-8">
                    <h1 className="text-2xl font-bold text-slate-900">
                        Suivi des agents — unité QIP
                    </h1>
                    <p className="text-sm text-slate-600 mt-1">
                        ASECNA · service MIRE-I · Burkina Faso
                    </p>
                </header>

                <form
                    onSubmit={soumettre}
                    className="bg-white rounded-lg shadow p-6 space-y-5"
                    noValidate
                >
                    <h2 className="text-lg font-semibold text-slate-900">Connexion</h2>

                    {erreur && (
                        <p
                            role="alert"
                            className="text-sm text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2"
                        >
                            {erreur}
                        </p>
                    )}

                    <div>
                        <label
                            htmlFor="identifiant"
                            className="block text-sm font-medium text-slate-700 mb-1"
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
                            onChange={(e) => setIdentifiant(e.target.value)}
                            className="w-full rounded border border-slate-300 px-3 py-2
                                       focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    <div>
                        <label
                            htmlFor="motDePasse"
                            className="block text-sm font-medium text-slate-700 mb-1"
                        >
                            Mot de passe
                        </label>
                        <input
                            id="motDePasse"
                            name="motDePasse"
                            type="password"
                            autoComplete="current-password"
                            required
                            value={motDePasse}
                            onChange={(e) => setMotDePasse(e.target.value)}
                            className="w-full rounded border border-slate-300 px-3 py-2
                                       focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={connexionEnCours || !identifiant || !motDePasse}
                        className="w-full rounded bg-blue-700 text-white py-2 font-medium
                                   hover:bg-blue-800 disabled:bg-slate-300 disabled:cursor-not-allowed"
                    >
                        {connexionEnCours ? 'Connexion…' : 'Se connecter'}
                    </button>
                </form>

                <p className="text-center text-xs text-slate-500 mt-6">
                    Application interne — réseau local, non publiée sur Internet.
                </p>
            </div>
        </div>
    )
}
