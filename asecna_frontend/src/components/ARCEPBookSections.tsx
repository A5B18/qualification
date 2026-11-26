/**
 * Blocs communs aux vues du carnet ARCEP.
 *
 * Le carnet se lit à trois endroits : la liste « Carnets ARCEP », la pièce
 * elle-même (`pages/arcep/ARCEPBookPage`) et l'onglet « Carnet ARCEP » de la
 * fiche agent. Le tableau des échéances et la pastille d'alerte sont définis
 * ici une fois, pour qu'ils ne divergent pas.
 *
 * L'en-tête d'identité du titulaire a quitté ce module : c'est désormais
 * `components/ui/DocumentOfficiel` qui le porte, avec le reste de l'ossature
 * d'une pièce opposable (référence, date d'édition, bloc de signature, règles
 * d'impression).
 */

import { AlertTriangle, Award, CalendarClock, ShieldCheck } from 'lucide-react'

import {
    QualificationStatusColors, QualificationStatusLabels,
    type ARCEPQualification, type ARCEPQualificationsSummary,
} from '../types'
import { formatDate } from '../utils/dates'

/** Teintes de la pastille d'alerte des echeances. */
const ALERT_TONES: Record<string, string> = {
    OK: 'bg-success-100 text-success-700',
    WARNING: 'bg-warning-100 text-warning-700',
    CRITICAL: 'bg-danger-100 text-danger-700',
}

/** Resume d'une ligne d'echeance, pour la pastille du carnet replie. */
function alertText(summary?: ARCEPQualificationsSummary): string | null {
    if (!summary || summary.total === 0) return null
    if (summary.expired > 0) {
        return `${summary.expired} échéance${summary.expired > 1 ? 's' : ''} dépassée${summary.expired > 1 ? 's' : ''}`
    }
    if (summary.expiring_soon > 0) {
        return `${summary.expiring_soon} échéance${summary.expiring_soon > 1 ? 's' : ''} proche${summary.expiring_soon > 1 ? 's' : ''}`
    }
    return 'Qualifications à jour'
}

/** Pastille d'alerte des echeances, avec l'icone qui va avec le niveau. */
export function QualificationAlertBadge({ summary }: {
    summary?: ARCEPQualificationsSummary
}) {
    const label = alertText(summary)
    if (!label) return null
    const level = summary?.alert_level ?? 'OK'
    return (
        <span className={`badge text-xs flex items-center gap-1 ${ALERT_TONES[level]}`}
            title={`Fenêtre d'alerte : ${summary?.warning_window_days ?? 90} jours`}>
            {level === 'OK' ? <ShieldCheck size={10} /> : <AlertTriangle size={10} />}
            {label}
        </span>
    )
}

// ─── Premiere page du carnet : identite du titulaire ─────────────────────────

export function SectionTitle({ icon, label }: { icon: React.ReactNode; label: string }) {
    return (
        <div className="text-xs text-gray-400 font-medium uppercase tracking-wide mb-3 flex items-center gap-1.5">
            {icon} {label}
        </div>
    )
}

// ─── Deuxieme page : qualifications et echeances ──────────────────────────────

export function QualificationsPanel({ items, summary }: {
    items: ARCEPQualification[]; summary?: ARCEPQualificationsSummary
}) {
    return (
        <div>
            <SectionTitle icon={<Award size={12} />} label="Qualifications et échéances" />

            {summary && summary.total > 0 && (
                <div className="flex flex-wrap items-center gap-2 mb-3">
                    <span className={`badge text-xs ${ALERT_TONES[summary.alert_level]}`}>
                        {summary.valid} valide(s) · {summary.expiring_soon} à surveiller · {summary.expired} dépassée(s)
                    </span>
                    {summary.next_due_date && (
                        <span className="text-xs text-gray-500 flex items-center gap-1">
                            <CalendarClock size={11} />
                            Prochaine échéance : {formatDate(summary.next_due_date)}
                            {summary.next_due_in_days !== null && ` (J+${summary.next_due_in_days})`}
                            {summary.next_due_label && ` — ${summary.next_due_label}`}
                        </span>
                    )}
                </div>
            )}

            {items.length === 0 ? (
                <p className="text-sm text-gray-400 py-3">
                    Aucune qualification enregistrée pour cet agent.
                </p>
            ) : (
                <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                        <thead>
                            <tr className="text-xs text-gray-400 uppercase tracking-wide text-left">
                                <th className="py-2 pr-3 font-medium">Qualification</th>
                                <th className="py-2 pr-3 font-medium">Origine</th>
                                <th className="py-2 pr-3 font-medium">Obtenue le</th>
                                <th className="py-2 pr-3 font-medium">Échéance</th>
                                <th className="py-2 pr-3 font-medium">État</th>
                            </tr>
                        </thead>
                        <tbody>
                            {items.map((item, i) => (
                                <tr key={`${item.kind}-${item.label}-${i}`}
                                    className="border-t border-gray-100 align-top">
                                    <td className="py-2 pr-3">
                                        <div className="text-gray-900">{item.label}</div>
                                        {item.issuer && (
                                            <div className="text-xs text-gray-400">{item.issuer}</div>
                                        )}
                                        {item.score && (
                                            <div className="text-xs text-gray-500">Score : {item.score}/100</div>
                                        )}
                                    </td>
                                    <td className="py-2 pr-3 text-xs text-gray-500">{item.kind_label}</td>
                                    <td className="py-2 pr-3 text-xs text-gray-500">{formatDate(item.obtained_on)}</td>
                                    <td className="py-2 pr-3 text-xs">
                                        <span className="text-gray-700">{formatDate(item.due_date)}</span>
                                        {/* Le compte a rebours n'a de sens que sur une
                                            echeance encore a tenir. */}
                                        {item.tracks_due && item.days_remaining !== null && (
                                            <span className={`block ${item.days_remaining < 0 ? 'text-danger-600' : 'text-gray-400'}`}>
                                                {item.days_remaining < 0
                                                    ? `${Math.abs(item.days_remaining)} j de retard`
                                                    : `dans ${item.days_remaining} j`}
                                            </span>
                                        )}
                                    </td>
                                    <td className="py-2 pr-3">
                                        <span className={`badge text-xs ${QualificationStatusColors[item.status]}`}>
                                            {QualificationStatusLabels[item.status] ?? item.status_label}
                                        </span>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    )
}
