import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { carnetApi, messageErreurApi } from '../../api'
import type { CarnetDetail } from '../../types'
import PageHeader from '../../components/ui/PageHeader'
import { formaterHeures } from '../../utils/nombres'
import FilActivite, { type Evenement } from '../../components/ui/FilActivite'
import EtatVide from '../../components/ui/EtatVide'
import { Download, NotebookPen } from 'lucide-react'
import { formaterDate } from '../../utils/dates'

/**
 * UC23 — Consigner une activité dans le carnet ARCEP (DS15).
 *
 * RG10 — un seul carnet par agent, validé par le chef d'unité, et **tout
 * ajout relance la validation** : dès qu'un élément est consigné, le carnet
 * repasse « non validé » et doit être visé de nouveau. L'écran l'annonce
 * explicitement, car c'est la conséquence la plus surprenante de la règle.
 */
/**
 * Le carnet, lu comme une chronologie.
 *
 * RG10 — le visa du chef d'unité est placé **à sa date** au milieu des
 * activités : on voit alors immédiatement ce qui a été consigné après lui,
 * et donc pourquoi la validation a été relancée. Un tableau trié par date ne
 * le montrait pas.
 */
function construireFil(carnet: CarnetDetail): Evenement[] {
    const evenements: Evenement[] = carnet.elements.map((element) => {
        // Une activité consignée après le visa est ce qui l'a annulé.
        const apresVisa = carnet.dateValidation !== null
            && new Date(element.dateCreation) > new Date(carnet.dateValidation)

        return {
            date: new Date(element.date).toLocaleDateString('fr-FR', {
                day: '2-digit', month: 'short', year: 'numeric',
            }),
            libelle: element.nature,
            detail: (
                <>
                    {element.description || 'Aucune précision.'}
                    {Number(element.dureeHeures) > 0 && (
                        <span className="text-[var(--admin-muted)]">
                            {' · '}{formaterHeures(element.dureeHeures)}
                        </span>
                    )}
                    {apresVisa && (
                        <span className="block text-attente-700 font-semibold mt-1">
                            Consignée après le visa — la validation a été relancée (RG10).
                        </span>
                    )}
                </>
            ),
            ton: apresVisa ? 'attente' : 'info',
            horodatage: new Date(element.dateCreation).getTime(),
        } as Evenement & { horodatage: number }
    })

    // Le visa prend place dans la chronologie, à sa date.
    if (carnet.dateValidation) {
        evenements.push({
            date: new Date(carnet.dateValidation).toLocaleDateString('fr-FR', {
                day: '2-digit', month: 'short', year: 'numeric',
            }),
            libelle: "Visa du chef d'unité",
            detail: carnet.chefUniteDetail?.nomComplet ?? 'Validé',
            ton: 'succes',
            marquant: true,
            horodatage: new Date(carnet.dateValidation).getTime(),
        } as Evenement & { horodatage: number })
    }

    // Du plus récent au plus ancien.
    return (evenements as (Evenement & { horodatage: number })[])
        .sort((a, b) => b.horodatage - a.horodatage)
}

export default function PageMonCarnet() {
    const [carnet, setCarnet] = useState<CarnetDetail | null>(null)
    const [chargement, setChargement] = useState(true)
    const [envoiEnCours, setEnvoiEnCours] = useState(false)
    const [erreur, setErreur] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)
    const [relance, setRelance] = useState(false)

    const charger = useCallback(async () => {
        setChargement(true)
        try {
            const reponse = await carnetApi.mien()
            setCarnet(reponse.data)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setChargement(false)
        }
    }, [])

    useEffect(() => {
        void charger()
    }, [charger])

    async function consigner(evenement: FormEvent<HTMLFormElement>) {
        evenement.preventDefault()
        const formulaire = evenement.currentTarget
        const donnees = new FormData(formulaire)

        setErreur(null)
        setMessage(null)
        setRelance(false)
        setEnvoiEnCours(true)
        try {
            const reponse = await carnetApi.ajouterElement({
                date: String(donnees.get('date')),
                nature: String(donnees.get('nature')),
                description: String(donnees.get('description') ?? ''),
                dureeHeures: String(donnees.get('dureeHeures') ?? '0') || '0',
            })
            setMessage('Activité consignée dans votre carnet.')
            // RG10 — le serveur dit si le visa précédent vient d'être annulé.
            setRelance(reponse.data.validationRelancee)
            formulaire.reset()
            await charger()
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        } finally {
            setEnvoiEnCours(false)
        }
    }

    async function telecharger() {
        if (!carnet) return
        setErreur(null)
        setMessage(null)
        try {
            const nom = await carnetApi.telecharger(carnet.id)
            setMessage(`« ${nom} » téléchargé : il reste à l'imprimer et à le signer.`)
        } catch (exception) {
            setErreur(messageErreurApi(exception))
        }
    }

    const aujourdhui = new Date().toISOString().slice(0, 10)

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Mon carnet ARCEP"
                icone={NotebookPen}
                sousTitre="UC23 — RG10 : toute activité consignée après un visa relance la validation"
                fil={[{ label: 'Suivi' }, { label: "Mon carnet ARCEP" }]}
            />

            {message && (
                <p className="alerte alerte-succes">
                    {message}
                </p>
            )}
            {relance && (
                <p className="alerte alerte-alerte">
                    Votre carnet était validé : l'ajout de cette activité a <strong>annulé le
                    visa</strong> (RG10). Le chef d'unité doit le valider de nouveau avant que
                    le carnet puisse être téléchargé.
                </p>
            )}
            {erreur && (
                <p role="alert" className="alerte alerte-erreur">
                    {erreur}
                </p>
            )}

            {chargement ? (
                <p className="text-[var(--text-muted)]">Chargement…</p>
            ) : !carnet ? (
                <p className="card text-[var(--text-muted)]">
                    Carnet indisponible.
                </p>
            ) : (
                <>
                    <section className="card">
                        <div className="flex flex-wrap items-start justify-between gap-4">
                            <dl className="grid gap-x-8 gap-y-2 sm:grid-cols-2 text-sm">
                                <div>
                                    <dt className="text-[var(--text-muted)]">Ouvert le</dt>
                                    <dd className="font-medium text-[var(--text-strong)]">
                                        {formaterDate(carnet.dateOuverture)}
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-[var(--text-muted)]">Activités consignées</dt>
                                    <dd className="font-medium text-[var(--text-strong)]">
                                        {carnet.nombreElements}
                                        {carnet.totalHeures > 0 && (
                                            <span className="text-[var(--text-muted)] font-normal">
                                                {' '}· {formaterHeures(carnet.totalHeures)} au total
                                            </span>
                                        )}
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-[var(--text-muted)]">État</dt>
                                    <dd>
                                        <span
                                            className={`badge ${
                                                carnet.valide
                                                    ? 'badge-success'
                                                    : 'badge-warning'
                                            }`}
                                        >
                                            {carnet.libelleEtat}
                                        </span>
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-[var(--text-muted)]">Visa</dt>
                                    <dd className="font-medium text-[var(--text-strong)]">
                                        {carnet.dateValidation
                                            ? `${formaterDate(carnet.dateValidation)}` +
                                              (carnet.chefUniteDetail
                                                  ? ` — ${carnet.chefUniteDetail.nomComplet}`
                                                  : '')
                                            : 'En attente du chef d’unité'}
                                    </dd>
                                </div>
                            </dl>

                            {carnet.televersable ? (
                                <button
                                    type="button"
                                    onClick={telecharger}
                                    className="btn btn-accent"
                                >
                                    <Download size={14} aria-hidden="true" />
                                    Télécharger le carnet validé
                                </button>
                            ) : (
                                <p className="text-xs text-[var(--text-muted)] max-w-xs">
                                    Le carnet ne peut être téléchargé qu'une fois validé par
                                    le chef d'unité.
                                </p>
                            )}
                        </div>
                    </section>

                    <form onSubmit={consigner} className="card space-y-4">
                        <h2 className="text-lg font-semibold text-[var(--text-strong)]">
                            Consigner une activité
                        </h2>
                        {carnet.valide && (
                            <p className="alerte alerte-alerte">
                                Attention : votre carnet est actuellement validé. Consigner une
                                nouvelle activité annulera le visa du chef d'unité (RG10).
                            </p>
                        )}

                        <div className="grid gap-4 sm:grid-cols-3">
                            <div>
                                <label htmlFor="date" className="block text-sm font-medium text-[var(--text)] mb-1">
                                    Date <span className="text-refus-600">*</span>
                                </label>
                                <input
                                    id="date" name="date" type="date" required max={aujourdhui}
                                    defaultValue={aujourdhui}
                                    className="w-full form-control"
                                />
                                <p className="text-xs text-[var(--text-muted)] mt-1">
                                    Une activité ne se consigne pas à l'avance.
                                </p>
                            </div>
                            <div className="sm:col-span-2">
                                <label htmlFor="nature" className="block text-sm font-medium text-[var(--text)] mb-1">
                                    Nature de l'activité <span className="text-refus-600">*</span>
                                </label>
                                <input
                                    id="nature" name="nature" type="text" required maxLength={120}
                                    placeholder="Ex. Maintenance préventive VOR/DME"
                                    className="w-full form-control"
                                />
                            </div>
                        </div>

                        <div className="grid gap-4 sm:grid-cols-4">
                            <div className="sm:col-span-3">
                                <label htmlFor="description" className="block text-sm font-medium text-[var(--text)] mb-1">
                                    Description
                                </label>
                                <textarea
                                    id="description" name="description" rows={3}
                                    placeholder="Ce qui a été fait, les observations utiles."
                                    className="w-full form-control"
                                />
                            </div>
                            <div>
                                <label htmlFor="dureeHeures" className="block text-sm font-medium text-[var(--text)] mb-1">
                                    Durée (heures)
                                </label>
                                <input
                                    id="dureeHeures" name="dureeHeures" type="number"
                                    min="0" max="24" step="0.5" defaultValue="0"
                                    className="w-full form-control"
                                />
                            </div>
                        </div>

                        <button
                            type="submit"
                            disabled={envoiEnCours}
                            className="btn btn-primary"
                        >
                            {envoiEnCours ? 'Enregistrement…' : 'Consigner'}
                        </button>
                    </form>

                    <section className="card card-flush overflow-x-auto">
                        <h2 className="text-lg font-semibold text-[var(--text-strong)] px-5 pt-5">
                            Activités consignées
                        </h2>
                        {carnet.elements.length === 0 ? (
                            <EtatVide
                                titre="Aucune activité consignée"
                                message="Votre carnet est ouvert mais vide. Consignez une
                                         première activité ci-dessus : elle y figurera
                                         aussitôt, et le chef d'unité pourra viser le carnet."
                                icone={NotebookPen}
                                compact
                            />
                        ) : (
                            <div className="p-5">
                                <FilActivite
                                    evenements={construireFil(carnet)}
                                    intitule="Activités de mon carnet ARCEP"
                                />
                            </div>
                        )}
                    </section>
                </>
            )}
        </div>
    )
}
