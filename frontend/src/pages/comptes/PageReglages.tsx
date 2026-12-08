import { useState, type FormEvent } from 'react'
import {
    Building2,
    Check,
    IdCard,
    KeyRound,
    Moon,
    Palette,
    Settings,
    Sun,
    UserRound,
} from 'lucide-react'

import { authentificationApi, messageErreurApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import { useTheme } from '../../store/themeContextValue'
import { INTITULES_ROLES } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { useConfirmation } from '../../components/ui/confirmationContext'
import { formaterDate } from '../../utils/dates'

/**
 * Réglages — ce que l'utilisateur peut changer pour lui-même.
 *
 * Le périmètre est dicté par le serveur, pas par le gabarit : la page de
 * réglages du template propose des réglages d'application (notifications,
 * langue, intégrations) dont rien n'existe ici. L'API n'autorise
 * l'utilisateur qu'à modifier **son adresse, son téléphone et sa photo**
 * (`ProfilModifiableSerializer`) et **son mot de passe**. Le reste —
 * matricule, identifiant, unité, rôles — relève de l'administrateur (UC2,
 * UC3) et n'est affiché qu'en lecture.
 *
 * L'apparence s'y ajoute : c'est un réglage réel, même s'il ne quitte pas le
 * navigateur.
 */
export default function PageReglages() {
    const { utilisateur, rafraichirProfil } = useAuth()
    const { theme, setTheme } = useTheme()
    const confirmer = useConfirmation()

    const [messageProfil, setMessageProfil] = useState<string | null>(null)
    const [erreurProfil, setErreurProfil] = useState<string | null>(null)
    const [envoiProfil, setEnvoiProfil] = useState(false)

    const [messageMotDePasse, setMessageMotDePasse] = useState<string | null>(null)
    const [erreurMotDePasse, setErreurMotDePasse] = useState<string | null>(null)
    const [envoiMotDePasse, setEnvoiMotDePasse] = useState(false)

    if (!utilisateur) return null

    async function enregistrerProfil(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)

        // Un champ fichier vide ne doit pas écraser la photo existante.
        const photo = donnees.get('photo')
        if (photo instanceof File && photo.size === 0) {
            donnees.delete('photo')
        }

        setMessageProfil(null)
        setErreurProfil(null)
        setEnvoiProfil(true)
        try {
            await authentificationApi.modifierMonProfil(donnees)
            await rafraichirProfil?.()
            setMessageProfil('Profil enregistré.')
        } catch (exception) {
            setErreurProfil(messageErreurApi(exception))
        } finally {
            setEnvoiProfil(false)
        }
    }

    async function changerMotDePasse(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)
        const ancien = String(donnees.get('ancienMotDePasse') ?? '')
        const nouveau = String(donnees.get('nouveauMotDePasse') ?? '')
        const confirmation = String(donnees.get('confirmation') ?? '')

        setMessageMotDePasse(null)
        setErreurMotDePasse(null)

        // Contrôle immédiat : le serveur ne reçoit pas la confirmation, c'est
        // donc à l'écran de vérifier que les deux saisies concordent.
        if (nouveau !== confirmation) {
            setErreurMotDePasse('Les deux saisies du nouveau mot de passe diffèrent.')
            return
        }

        if (!(await confirmer({
            titre: 'Changer votre mot de passe ?',
            consequence: "Votre mot de passe actuel cessera de fonctionner. Votre "
                + "session en cours reste ouverte, mais il faudra le nouveau mot "
                + 'de passe à la prochaine connexion.',
            libelleAction: 'Changer le mot de passe',
            gravite: 'avertissement',
        }))) return

        setEnvoiMotDePasse(true)
        try {
            await authentificationApi.changerMotDePasse(ancien, nouveau)
            setMessageMotDePasse('Mot de passe changé.')
            formulaire.reset()
        } catch (exception) {
            setErreurMotDePasse(messageErreurApi(exception))
        } finally {
            setEnvoiMotDePasse(false)
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Réglages"
                icone={Settings}
                sousTitre="Votre profil, votre mot de passe et l'apparence de l'application."
                fil={[{ label: 'Mon compte' }, { label: 'Réglages' }]}
            />

            <div className="grid gap-6 lg:grid-cols-2">
                {/* ── Mon profil ─────────────────────────────────────────── */}
                <form onSubmit={enregistrerProfil} className="card">
                    <h2 className="card-title mb-1">
                        <UserRound size={18} aria-hidden="true" className="text-asecna-600" />
                        Mon profil
                    </h2>
                    <p className="text-sm text-[var(--admin-muted)] mb-5">
                        Les seuls champs que vous pouvez modifier vous-même.
                    </p>

                    {messageProfil && (
                        <p className="alerte alerte-succes mb-4">{messageProfil}</p>
                    )}
                    {erreurProfil && (
                        <p role="alert" className="alerte alerte-erreur mb-4">{erreurProfil}</p>
                    )}

                    <div className="mb-4">
                        <label htmlFor="email" className="form-label">
                            Adresse électronique
                        </label>
                        <input
                            id="email"
                            name="email"
                            type="email"
                            defaultValue={utilisateur.email}
                            required
                            className="form-control"
                        />
                    </div>

                    <div className="mb-4">
                        <label htmlFor="telephone" className="form-label">Téléphone</label>
                        <input
                            id="telephone"
                            name="telephone"
                            type="tel"
                            defaultValue={utilisateur.telephone ?? ''}
                            placeholder="+226 ..."
                            className="form-control"
                        />
                    </div>

                    <div className="mb-5">
                        <label htmlFor="photo" className="form-label">Photo</label>
                        <div className="flex items-center gap-4">
                            {utilisateur.photo ? (
                                <img
                                    src={utilisateur.photo}
                                    alt=""
                                    aria-hidden="true"
                                    className="w-14 h-14 rounded-full object-cover
                                               border border-[var(--admin-border)]"
                                />
                            ) : (
                                <span
                                    aria-hidden="true"
                                    className="w-14 h-14 rounded-full grid place-items-center
                                               bg-asecna-600 text-white font-bold"
                                >
                                    {`${utilisateur.prenom[0] ?? ''}${utilisateur.nom[0] ?? ''}`
                                        .toUpperCase()}
                                </span>
                            )}
                            <input
                                id="photo"
                                name="photo"
                                type="file"
                                accept="image/*"
                                className="form-control"
                            />
                        </div>
                        <p className="form-hint">
                            Laissez vide pour conserver la photo actuelle. 5 Mo au plus (RG24).
                        </p>
                    </div>

                    <button type="submit" disabled={envoiProfil} className="btn btn-primary">
                        {envoiProfil ? 'Enregistrement…' : 'Enregistrer'}
                    </button>
                </form>

                {/* ── Mot de passe ───────────────────────────────────────── */}
                <form onSubmit={changerMotDePasse} className="card">
                    <h2 className="card-title mb-1">
                        <KeyRound size={18} aria-hidden="true" className="text-asecna-600" />
                        Mot de passe
                    </h2>
                    <p className="text-sm text-[var(--admin-muted)] mb-5">
                        Le nouveau mot de passe est contrôlé par les règles de Django :
                        longueur, mots trop courants, ressemblance avec votre identifiant.
                    </p>

                    {messageMotDePasse && (
                        <p className="alerte alerte-succes mb-4">{messageMotDePasse}</p>
                    )}
                    {erreurMotDePasse && (
                        <p role="alert" className="alerte alerte-erreur mb-4">
                            {erreurMotDePasse}
                        </p>
                    )}

                    <div className="mb-4">
                        <label htmlFor="ancienMotDePasse" className="form-label">
                            Mot de passe actuel
                        </label>
                        <input
                            id="ancienMotDePasse"
                            name="ancienMotDePasse"
                            type="password"
                            autoComplete="current-password"
                            required
                            className="form-control"
                        />
                    </div>

                    <div className="mb-4">
                        <label htmlFor="nouveauMotDePasse" className="form-label">
                            Nouveau mot de passe
                        </label>
                        <input
                            id="nouveauMotDePasse"
                            name="nouveauMotDePasse"
                            type="password"
                            autoComplete="new-password"
                            required
                            minLength={8}
                            className="form-control"
                        />
                    </div>

                    <div className="mb-5">
                        <label htmlFor="confirmation" className="form-label">
                            Confirmer le nouveau mot de passe
                        </label>
                        <input
                            id="confirmation"
                            name="confirmation"
                            type="password"
                            autoComplete="new-password"
                            required
                            className="form-control"
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={envoiMotDePasse}
                        className="btn btn-primary"
                    >
                        {envoiMotDePasse ? 'Changement…' : 'Changer le mot de passe'}
                    </button>
                </form>

                {/* ── Apparence ──────────────────────────────────────────── */}
                <section className="card">
                    <h2 className="card-title mb-1">
                        <Palette size={18} aria-hidden="true" className="text-asecna-600" />
                        Apparence
                    </h2>
                    <p className="text-sm text-[var(--admin-muted)] mb-5">
                        Le choix est mémorisé dans ce navigateur. L'impression reste
                        toujours en clair, quel que soit le mode.
                    </p>

                    <div
                        role="radiogroup"
                        aria-label="Mode d'affichage"
                        className="grid gap-3 sm:grid-cols-2"
                    >
                        {([
                            { valeur: 'light' as const, libelle: 'Clair', Icone: Sun },
                            { valeur: 'dark' as const, libelle: 'Sombre', Icone: Moon },
                        ]).map(({ valeur, libelle, Icone }) => {
                            const choisi = theme === valeur
                            return (
                                <button
                                    key={valeur}
                                    type="button"
                                    role="radio"
                                    aria-checked={choisi}
                                    onClick={() => setTheme(valeur)}
                                    className={`flex items-center gap-3 rounded-lg border p-4
                                                text-left transition-colors ${
                                        // `bg-asecna-50` restait clair en mode
                                        // sombre, où le texte passe en clair :
                                        // le mode choisi devenait illisible. La
                                        // teinte suit maintenant le thème.
                                        choisi
                                            ? 'border-[var(--admin-primary)] bg-[var(--admin-sidebar-soft)]'
                                            : 'border-[var(--admin-border)] hover:bg-[var(--admin-surface-soft)]'
                                    }`}
                                >
                                    <Icone
                                        size={20}
                                        aria-hidden="true"
                                        className={choisi ? 'text-asecna-600' : 'text-[var(--admin-muted)]'}
                                    />
                                    <span className="flex-1 font-semibold">{libelle}</span>
                                    {choisi && (
                                        <Check size={18} aria-hidden="true" className="text-asecna-600" />
                                    )}
                                </button>
                            )
                        })}
                    </div>
                </section>

                {/* ── Mon compte, en lecture seule ───────────────────────── */}
                <section className="card">
                    <h2 className="card-title mb-1">
                        <IdCard size={18} aria-hidden="true" className="text-asecna-600" />
                        Mon compte
                    </h2>
                    <p className="text-sm text-[var(--admin-muted)] mb-5">
                        Ces informations relèvent de l'administrateur (UC2, UC3) : vous ne
                        pouvez pas les modifier vous-même.
                    </p>

                    <dl className="text-sm">
                        <Ligne libelle="Nom complet" valeur={utilisateur.nomComplet} />
                        <Ligne libelle="Matricule" valeur={utilisateur.matricule} mono />
                        <Ligne libelle="Identifiant" valeur={utilisateur.identifiant} mono />
                        <Ligne
                            libelle="Unité"
                            valeur={utilisateur.unite?.libelle ?? '—'}
                            icone={Building2}
                        />
                        <Ligne
                            libelle="Date de recrutement"
                            valeur={formaterDate(utilisateur.dateRecrutement)}
                        />
                    </dl>

                    <div className="mt-4 pt-4 border-t border-[var(--admin-border)]">
                        <p className="text-sm text-[var(--admin-muted)] mb-2">
                            Rôles détenus
                        </p>
                        <div className="flex flex-wrap gap-2">
                            {utilisateur.roles.map((role) => (
                                <span key={role} className="badge badge-info">
                                    {INTITULES_ROLES[role] ?? role}
                                </span>
                            ))}
                        </div>
                        {utilisateur.roles.length > 1 && (
                            <p className="form-hint">
                                Un compte peut cumuler plusieurs rôles (RG22).
                            </p>
                        )}
                    </div>
                </section>
            </div>
        </div>
    )
}

function Ligne({
    libelle, valeur, mono = false, icone: Icone,
}: {
    libelle: string
    valeur: string
    mono?: boolean
    icone?: typeof Building2
}) {
    return (
        <div className="flex items-baseline justify-between gap-4 py-2
                        border-b border-[var(--admin-border)] last:border-0">
            <dt className="text-[var(--admin-muted)] shrink-0">{libelle}</dt>
            <dd className={`text-right font-semibold ${mono ? 'font-mono' : ''}`}>
                {Icone && (
                    <Icone
                        size={14}
                        aria-hidden="true"
                        className="inline-block mr-1.5 text-[var(--admin-muted)]"
                    />
                )}
                {valeur}
            </dd>
        </div>
    )
}
