/**
 * Gabarit de document officiel ASECNA.
 *
 * Un carnet ARCEP, une attestation, un rapport signé : ce sont des pièces
 * opposables, qui se lisent, s'impriment et s'archivent. Elles ont toutes la
 * même ossature — en-tête de l'agence, référence et date, identité du
 * titulaire, corps, bloc de signature, pied de page paginé — et c'est elle
 * qui est posée ici, une fois.
 *
 * Trois raisons d'un gabarit plutôt que d'une page de plus :
 *
 *   1. l'ossature d'un document officiel ne change pas d'une pièce à l'autre ;
 *      la recopier, c'est la laisser diverger ;
 *   2. l'impression demande des règles propres (marges, sauts de page, masquer
 *      la navigation) qu'on ne veut écrire qu'une fois — voir le bloc
 *      `@media print` de `src/index.css` ;
 *   3. « Télécharger » n'est pas un bouton de plus : c'est la boîte
 *      d'impression du navigateur, qui sait enregistrer en PDF. Le document
 *      téléchargé est donc exactement celui qui est à l'écran.
 *
 * Usage :
 *
 *     <DocumentOfficiel
 *         titre="Carnet ARCEP"
 *         reference={`ARCEP/${book.id}`}
 *         sousTitre="Relevé d'activités visé par le chef d'unité"
 *         actions={<BoutonExportCsv … />}
 *         signatures={[{ role: "Le titulaire", nom: … }, …]}
 *     >
 *         … le corps du document …
 *     </DocumentOfficiel>
 */

import { Download, Printer } from 'lucide-react'
import type { ReactNode } from 'react'

export interface BlocSignature {
    /** « Le titulaire », « Le chef d'unité »… */
    role: string
    nom?: string | null
    /** Date de la signature, déjà formatée, ou null si la case reste à remplir. */
    date?: string | null
}

export interface DocumentOfficielProps {
    titre: string
    sousTitre?: string
    /** Référence du document, portée en haut à droite comme sur une pièce papier. */
    reference?: string
    /** Date d'édition, déjà formatée. */
    editeLe?: string
    /** Paires libellé / valeur de l'en-tête (identité du titulaire). */
    entete?: Array<{ label: string; valeur: ReactNode }>
    /** Boutons propres au document (export CSV…), posés à côté de l'impression. */
    actions?: ReactNode
    signatures?: BlocSignature[]
    /** Mention légale du pied de page. */
    mention?: string
    children: ReactNode
}

export default function DocumentOfficiel({
    titre, sousTitre, reference, editeLe, entete = [],
    actions, signatures = [], mention, children,
}: DocumentOfficielProps) {
    return (
        <div className="space-y-4">
            {/* Barre d'actions — absente du document imprimé. */}
            <div className="flex items-center justify-end gap-2 print:hidden">
                {actions}
                <button
                    onClick={() => window.print()}
                    className="flex items-center gap-2 px-4 py-2 bg-asecna-600 hover:bg-asecna-700 text-white rounded-xl text-sm font-medium transition-colors shadow-sm"
                    title="Ouvre la boîte d'impression : choisir « Enregistrer au format PDF » pour télécharger"
                >
                    <Download size={15} aria-hidden="true" /> Télécharger (PDF)
                </button>
                <button
                    onClick={() => window.print()}
                    aria-label="Imprimer le document"
                    className="p-2 rounded-xl border border-gray-200 text-gray-500 hover:bg-gray-50"
                    title="Imprimer"
                >
                    <Printer size={15} aria-hidden="true" />
                </button>
            </div>

            {/* La feuille. `document-officiel` porte les règles d'impression. */}
            <article className="document-officiel bg-white border border-gray-200 rounded-2xl shadow-sm p-6 sm:p-10">
                <header className="border-b-2 border-asecna-700 pb-4 mb-6">
                    <div className="flex items-start justify-between gap-6 flex-wrap">
                        <div>
                            <p className="text-xs font-semibold tracking-[0.18em] text-asecna-700 uppercase">
                                ASECNA
                            </p>
                            <p className="text-[11px] text-gray-500 leading-snug mt-0.5">
                                Agence pour la Sécurité de la Navigation aérienne<br />
                                en Afrique et à Madagascar
                            </p>
                        </div>
                        <div className="text-right text-[11px] text-gray-500 leading-snug">
                            {reference && <p>Réf. <span className="font-mono text-gray-700">{reference}</span></p>}
                            {editeLe && <p>Édité le {editeLe}</p>}
                        </div>
                    </div>

                    <h1 className="text-xl sm:text-2xl font-bold text-gray-900 mt-5 uppercase tracking-wide">
                        {titre}
                    </h1>
                    {sousTitre && <p className="text-sm text-gray-500 mt-1">{sousTitre}</p>}
                </header>

                {entete.length > 0 && (
                    <dl className="grid grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-3 mb-7 pb-6 border-b border-gray-200">
                        {entete.map(({ label, valeur }) => (
                            <div key={label}>
                                <dt className="text-[11px] uppercase tracking-wide text-gray-400">{label}</dt>
                                <dd className="text-sm text-gray-900 mt-0.5 break-words">{valeur || '—'}</dd>
                            </div>
                        ))}
                    </dl>
                )}

                <div className="space-y-7">{children}</div>

                {signatures.length > 0 && (
                    <div className="mt-10 pt-6 border-t border-gray-200 grid grid-cols-1 sm:grid-cols-3 gap-6 break-inside-avoid">
                        {signatures.map(({ role, nom, date }) => (
                            <div key={role}>
                                <p className="text-[11px] uppercase tracking-wide text-gray-400">{role}</p>
                                <p className="text-sm text-gray-900 mt-0.5">{nom || '—'}</p>
                                <p className="text-[11px] text-gray-400">{date ? `le ${date}` : 'date —'}</p>
                                {/* Cadre de signature manuscrite, utile sur le papier. */}
                                <div className="mt-2 h-14 border-b border-dashed border-gray-300" />
                            </div>
                        ))}
                    </div>
                )}

                <footer className="mt-8 pt-4 border-t border-gray-100 text-[10px] text-gray-400 leading-snug">
                    {mention ?? (
                        <>Document édité par le système de gestion du parcours des agents ASECNA.
                            Toute reproduction doit conserver l'intégralité de la pièce.</>
                    )}
                </footer>
            </article>
        </div>
    )
}
