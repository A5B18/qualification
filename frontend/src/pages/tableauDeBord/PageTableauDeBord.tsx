import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { authentificationApi, messageErreurApi } from '../../api'
import type { TableauDeBord } from '../../types'
import { INTITULES_ROLES } from '../../types'
import { useAuth } from '../../store/authContextValue'

/**
 * UC1 — tableau de bord d'accueil.
 *
 * Le dossier demande « une page React d'accueil qui affiche un bloc par rôle
 * détenu » (section 3). Les blocs et leurs indicateurs sont calculés côté
 * serveur, à partir des rôles réellement attribués (RG22).
 */
export default function PageTableauDeBord() {
    const { utilisateur } = useAuth()
    const [donnees, setDonnees] = useState<TableauDeBord | null>(null)
    const [erreur, setErreur] = useState<string | null>(null)
    const [chargement, setChargement] = useState(true)

    useEffect(() => {
        let annule = false
        authentificationApi
            .tableauDeBord()
            .then((reponse) => {
                if (!annule) setDonnees(reponse.data)
            })
            .catch((exception) => {
                if (!annule) setErreur(messageErreurApi(exception))
            })
            .finally(() => {
                if (!annule) setChargement(false)
            })
        return () => {
            annule = true
        }
    }, [])

    if (chargement) {
        return <p className="text-slate-600">Chargement du tableau de bord…</p>
    }

    if (erreur) {
        return (
            <p role="alert" className="text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
                {erreur}
            </p>
        )
    }

    const blocs = donnees?.blocs ?? []

    return (
        <div className="space-y-6">
            <header>
                <h1 className="text-2xl font-bold text-slate-900">
                    Bonjour {utilisateur?.prenom}
                </h1>
                <p className="text-sm text-slate-600 mt-1">
                    {utilisateur?.matricule}
                    {utilisateur?.unite && ` · ${utilisateur.unite.libelle}`}
                </p>
            </header>

            {blocs.length === 0 ? (
                <p className="text-slate-600">
                    Aucun rôle ne vous est attribué. Contactez l'administrateur.
                </p>
            ) : (
                <section
                    aria-label="Blocs par rôle"
                    className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
                >
                    {blocs.map((bloc) => (
                        <article
                            key={bloc.role}
                            className="bg-white rounded-lg shadow p-5 flex flex-col"
                        >
                            <h2 className="text-lg font-semibold text-slate-900">
                                {bloc.titre}
                            </h2>
                            <p className="text-xs uppercase tracking-wide text-blue-700 mt-0.5">
                                {INTITULES_ROLES[bloc.role] ?? bloc.role}
                            </p>
                            <p className="text-sm text-slate-600 mt-2 flex-1">
                                {bloc.description}
                            </p>

                            {bloc.indicateurs.length > 0 && (
                                <dl className="mt-4 space-y-1">
                                    {bloc.indicateurs.map((indicateur) => (
                                        <div
                                            key={indicateur.libelle}
                                            className="flex justify-between text-sm"
                                        >
                                            <dt className="text-slate-600">
                                                {indicateur.libelle}
                                            </dt>
                                            <dd className="font-semibold text-slate-900">
                                                {indicateur.valeur}
                                            </dd>
                                        </div>
                                    ))}
                                </dl>
                            )}

                            <Link
                                to={bloc.chemin}
                                className="mt-4 text-sm font-medium text-blue-700 hover:underline"
                            >
                                Ouvrir →
                            </Link>
                        </article>
                    ))}
                </section>
            )}
        </div>
    )
}
