import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { agentsApi, probationApi, mentoringApi, arcepApi, reportsApi } from '../../api'
import { apiErrorMessage } from '../../api/client'
import {
    ArrowLeft, User, Briefcase, ClipboardList,
    BookOpen, BookMarked, FileText, ExternalLink,
    Wrench, BadgeCheck, TrendingUp, AlertTriangle,
    Download, Paperclip, Plus, Trash2,
    type LucideIcon
} from 'lucide-react'
import {
    AgentStatusLabels, AgentStatusColors,
    ProbationStatusLabels, ProbationStatusColors,
    MentoringStatusLabels, MentoringStatusColors,
    ReportStatusLabels, ReportStatusColors, ReportTypeLabels,
    type AgentStatus, type ProbationStatus, type MentoringStatus, type ReportStatus, type ReportType
} from '../../types'
import { useNow, daysUntil } from '../../utils/dates'
import { telechargerFichier } from '../../utils/download'
import { hasRole, isAdmin } from '../../utils/roles'
import { useAuth } from '../../store/authContextValue'
import {
    QualificationsPanel, QualificationAlertBadge,
} from '../../components/ARCEPBookSections'
import Modal, { ModalActions } from '../../components/ui/Modal'
import { useToast } from '../../components/ui/toastContext'
import type {
    User as UserType, AgentProfile, AgentSkill, AgentCertification,
    PerformanceIndicator, ARCEPBook, ARCEPEntry,
    ProbationPeriod, MentoringRecord, Report,
} from '../../types'
import Button from '../../components/ui/Button'

type Tab =
    | 'profil' | 'probation' | 'mentorat' | 'arcep' | 'rapports'
    | 'competences' | 'certifications' | 'performances'

const TABS: { key: Tab; label: string; icon: LucideIcon }[] = [
    { key: 'profil', label: 'Profil', icon: User },
    { key: 'probation', label: 'Probation', icon: ClipboardList },
    { key: 'mentorat', label: 'Mentorat', icon: BookOpen },
    { key: 'arcep', label: 'Carnet ARCEP', icon: BookMarked },
    { key: 'rapports', label: 'Rapports', icon: FileText },
    // Ces trois onglets manquaient : les données correspondantes sont
    // peuplées par `seed_demo` et servies par /agents/, mais aucun écran ne
    // les affichait.
    { key: 'competences', label: 'Compétences', icon: Wrench },
    { key: 'certifications', label: 'Certifications', icon: BadgeCheck },
    { key: 'performances', label: 'Performances', icon: TrendingUp },
]

export default function AgentDetailPage() {
    const { id } = useParams<{ id: string }>()
    const navigate = useNavigate()
    const { user: courant } = useAuth()

    // Qui écrit dans ce dossier.
    //
    // Le serveur applique `OwnRecordWriteMixin` : seul le titulaire — ou un
    // administrateur — ajoute et retire ses compétences et ses certifications.
    // Les indicateurs de performance, eux, relèvent de l'évaluateur
    // (`IsEvaluator`). L'interface n'offre donc que ce que le serveur
    // accepterait : le bouton absent n'est pas un bouton qui échoue.
    const estTitulaire = String(courant?.id ?? '') === String(id)
    const peutEcrireDossier = estTitulaire || isAdmin(courant)
    const peutNoter = hasRole(courant, 'EVALUATOR')
    const [activeTab, setActiveTab] = useState<Tab>('profil')

    // Données utilisateur
    const { data: userData, isLoading: loadingUser } = useQuery({
        queryKey: ['agent', id],
        queryFn: () => agentsApi.get(Number(id)).then(r => r.data),
        enabled: !!id,
    })

    // Probation
    const { data: probData } = useQuery({
        queryKey: ['agent-probations', id],
        queryFn: () => probationApi.list({ agent: String(id) }).then(r => r.data),
        enabled: !!id,
    })

    // Mentorat
    const { data: mentData } = useQuery({
        queryKey: ['agent-mentoring', id],
        queryFn: () => mentoringApi.list({ agent: String(id) }).then(r => r.data),
        enabled: !!id,
    })

    // ARCEP
    const { data: arcepData } = useQuery({
        queryKey: ['agent-arcep', id],
        queryFn: () => arcepApi.books({ agent: String(id) }).then(r => r.data),
        enabled: !!id,
    })

    // Rapports
    const { data: reportsData } = useQuery({
        queryKey: ['agent-reports', id],
        queryFn: () => reportsApi.list({ agent: String(id) }).then(r => r.data),
        enabled: !!id,
    })

    // Compétences, certifications et performances — filtrées côté serveur
    // par `?agent=`, ajouté aux trois vues de l'app `agents`.
    const { data: skillsData } = useQuery({
        queryKey: ['agent-skills', id],
        queryFn: () => agentsApi.skills({ agent: String(id) }).then(r => r.data),
        enabled: !!id,
    })
    const { data: certsData } = useQuery({
        queryKey: ['agent-certifications', id],
        queryFn: () => agentsApi.certifications({ agent: String(id) }).then(r => r.data),
        enabled: !!id,
    })
    const { data: perfData } = useQuery({
        queryKey: ['agent-performances', id],
        queryFn: () => agentsApi.performances({ agent: String(id) }).then(r => r.data),
        enabled: !!id,
    })

    if (loadingUser) return (
        <div className="flex items-center justify-center h-48">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-info-600" />
        </div>
    )

    if (!userData) return (
        <div className="card text-center text-gray-400 py-12">Agent introuvable.</div>
    )

    const profile = userData.agent_profile
    const status = profile?.status as AgentStatus | undefined

    return (
        <div className="space-y-6 max-w-5xl">
            {/* En-tête */}
            <div className="flex items-center gap-4">
                <button onClick={() => navigate(-1)} className="p-2 hover:bg-gray-100 rounded-lg transition-colors">
                    <ArrowLeft size={20} className="text-gray-600" />
                </button>
                <div className="w-12 h-12 rounded-full bg-info-100 flex items-center justify-center">
                    <span className="text-info-700 font-bold text-lg">
                        {userData.first_name?.[0]}{userData.last_name?.[0]}
                    </span>
                </div>
                <div>
                    <h1 className="text-xl font-bold text-gray-900">
                        {userData.first_name} {userData.last_name}
                    </h1>
                    <p className="text-gray-500 font-mono text-sm">{userData.matricule}</p>
                </div>
                {status && (
                    <span className={`badge ml-auto ${AgentStatusColors[status]}`}>
                        {AgentStatusLabels[status]}
                    </span>
                )}
            </div>

            {/* Onglets */}
            <div className="border-b border-gray-200 flex gap-1">
                {TABS.map(({ key, label, icon: Icon }) => (
                    <button
                        key={key}
                        onClick={() => setActiveTab(key)}
                        className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${activeTab === key
                                ? 'border-info-600 text-info-600'
                                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                            }`}
                    >
                        <Icon size={15} />
                        {label}
                    </button>
                ))}
            </div>

            {/* Contenu des onglets */}
            {activeTab === 'profil' && (
                <ProfilTab user={userData} profile={profile} />
            )}
            {activeTab === 'probation' && (
                <ProbationTab probations={probData?.results ?? []} agentId={Number(id)} />
            )}
            {activeTab === 'mentorat' && (
                <MentoratTab mentorings={mentData?.results ?? []} />
            )}
            {activeTab === 'arcep' && (
                <ARCEPTab books={arcepData?.results ?? []} />
            )}
            {activeTab === 'rapports' && (
                <RapportsTab reports={reportsData?.results ?? []} />
            )}
            {activeTab === 'competences' && (
                <CompetencesTab
                    skills={skillsData?.results ?? []}
                    agentId={Number(id)}
                    editable={peutEcrireDossier}
                />
            )}
            {activeTab === 'certifications' && (
                <CertificationsTab
                    certifications={certsData?.results ?? []}
                    agentId={Number(id)}
                    editable={peutEcrireDossier}
                />
            )}
            {activeTab === 'performances' && (
                <PerformancesTab
                    performances={perfData?.results ?? []}
                    agentId={Number(id)}
                    editable={peutNoter}
                />
            )}
        </div>
    )
}

/** Message d'onglet vide — même forme pour les huit onglets du dossier. */
function EmptyTab({ icon: Icon, text }: { icon: LucideIcon; text: string }) {
    return (
        <div className="card text-center py-12 text-gray-400">
            <Icon size={40} className="mx-auto mb-2 opacity-30" aria-hidden="true" />
            <p className="text-sm">{text}</p>
        </div>
    )
}

// ─── Onglet Compétences ───────────────────────────────────────────

function CompetencesTab({ skills, agentId, editable }: {
    skills: AgentSkill[]; agentId: number; editable: boolean
}) {
    const qc = useQueryClient()
    const { notify, notifyError } = useToast()
    const [ouvert, setOuvert] = useState(false)
    const [form, setForm] = useState({ name: '', level: 1, acquired_at: '', notes: '' })

    const rafraichir = () => qc.invalidateQueries({ queryKey: ['agent-skills'] })

    const ajouter = useMutation({
        mutationFn: () => agentsApi.createSkill({
            agent: agentId,
            name: form.name.trim(),
            level: Number(form.level),
            // Une date vide n'est pas une date : le serveur attend `null`.
            acquired_at: form.acquired_at || null,
            notes: form.notes.trim(),
        }),
        onSuccess: () => {
            rafraichir()
            setOuvert(false)
            setForm({ name: '', level: 1, acquired_at: '', notes: '' })
            notify('Compétence ajoutée')
        },
        onError: (err) => notifyError(apiErrorMessage(err, "La compétence n'a pas pu être ajoutée.")),
    })

    const retirer = useMutation({
        mutationFn: (skillId: number) => agentsApi.deleteSkill(skillId),
        onSuccess: () => { rafraichir(); notify('Compétence retirée', 'info') },
        onError: (err) => notifyError(apiErrorMessage(err, "La compétence n'a pas pu être retirée.")),
    })

    return (
        <div className="space-y-3">
            {editable && (
                <div className="flex justify-end">
                    <button
                        onClick={() => setOuvert(true)}
                        className="flex items-center gap-2 px-3 py-2 bg-info-600 hover:bg-info-700 text-white rounded-xl text-sm font-medium"
                    >
                        <Plus size={15} aria-hidden="true" /> Ajouter une compétence
                    </button>
                </div>
            )}

            {skills.length === 0 ? (
                <EmptyTab icon={Wrench} text="Aucune compétence enregistrée pour cet agent." />
            ) : (
                <div className="space-y-2">
                    {skills.map((skill: AgentSkill) => (
                        <div key={skill.id} className="card py-4 flex items-center justify-between gap-4">
                            <div className="min-w-0">
                                <p className="font-medium text-gray-900">{skill.name}</p>
                                {skill.notes && <p className="text-sm text-gray-500 mt-0.5">{skill.notes}</p>}
                                {skill.acquired_at && (
                                    <p className="text-xs text-gray-400 mt-1">
                                        Acquise le {new Date(skill.acquired_at).toLocaleDateString('fr-FR')}
                                    </p>
                                )}
                            </div>
                            <div className="shrink-0 text-right flex items-center gap-3">
                                <div>
                                    {/* Niveau de 1 (débutant) à 5 (expert) */}
                                    <div className="flex gap-1 justify-end mb-1">
                                        {[1, 2, 3, 4, 5].map(n => (
                                            <span
                                                key={n}
                                                className={`w-2.5 h-2.5 rounded-full ${n <= skill.level ? 'bg-info-600' : 'bg-gray-200'}`}
                                            />
                                        ))}
                                    </div>
                                    <span className="text-xs text-gray-400">niveau {skill.level}/5</span>
                                </div>
                                {editable && (
                                    <button
                                        onClick={() => retirer.mutate(skill.id)}
                                        disabled={retirer.isPending}
                                        aria-label={`Retirer la compétence ${skill.name}`}
                                        className="p-2 rounded-lg text-gray-400 hover:text-danger-600 hover:bg-danger-50 disabled:opacity-40"
                                    >
                                        <Trash2 size={15} aria-hidden="true" />
                                    </button>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            )}

            <Modal
                titre="Ajouter une compétence"
                description="Niveau de 1 (débutant) à 5 (expert)."
                ouvert={ouvert}
                onClose={() => setOuvert(false)}
            >
                <form
                    onSubmit={(e) => { e.preventDefault(); ajouter.mutate() }}
                    className="space-y-3"
                >
                    <div>
                        <label className="block text-xs font-medium text-gray-600 mb-1">Intitulé</label>
                        <input
                            required value={form.name}
                            onChange={(e) => setForm(f => ({ ...f, name: e.target.value }))}
                            placeholder="Ex. Maintenance radar primaire"
                            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-info-500"
                        />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="block text-xs font-medium text-gray-600 mb-1">Niveau</label>
                            <input
                                type="number" min={1} max={5} value={form.level}
                                onChange={(e) => setForm(f => ({ ...f, level: Number(e.target.value) }))}
                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-medium text-gray-600 mb-1">
                                Acquise le (facultatif)
                            </label>
                            <input
                                type="date" value={form.acquired_at}
                                onChange={(e) => setForm(f => ({ ...f, acquired_at: e.target.value }))}
                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm"
                            />
                        </div>
                    </div>
                    <div>
                        <label className="block text-xs font-medium text-gray-600 mb-1">Notes</label>
                        <textarea
                            value={form.notes} rows={2}
                            onChange={(e) => setForm(f => ({ ...f, notes: e.target.value }))}
                            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm resize-none"
                        />
                    </div>
                    <ModalActions>
                        <button
                            type="button" onClick={() => setOuvert(false)}
                            className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl"
                        >
                            Annuler
                        </button>
                        <Button
                            type="submit"
                            variant="info"
                            loading={ajouter.isPending}
                            loadingLabel="Ajout…"
                            disabled={form.name.trim() === ''}
                            disabledReason="Saisir l'intitulé de la compétence."
                        >
                            Ajouter
                        </Button>
                    </ModalActions>
                </form>
            </Modal>
        </div>
    )
}

// ─── Onglet Certifications ───────────────────────────────────────

function CertificationsTab({ certifications, agentId, editable }: {
    certifications: AgentCertification[]; agentId: number; editable: boolean
}) {
    const qc = useQueryClient()
    const { notify, notifyError } = useToast()
    const [ouvert, setOuvert] = useState(false)
    const [enTelechargement, setEnTelechargement] = useState<number | null>(null)
    const [form, setForm] = useState({
        name: '', issuing_body: '', issue_date: '', expiry_date: '',
    })
    const [fichier, setFichier] = useState<File | null>(null)

    const rafraichir = () => {
        qc.invalidateQueries({ queryKey: ['agent-certifications'] })
        // Le carnet ARCEP lit les mêmes certifications pour ses échéances.
        qc.invalidateQueries({ queryKey: ['arcep-books'] })
        qc.invalidateQueries({ queryKey: ['arcep-book'] })
    }

    const ajouter = useMutation({
        mutationFn: () => {
            // Avec un certificat joint, la requête part en multipart : c'est
            // la seule façon de transporter un fichier, et le client axios
            // laisse alors le navigateur poser la frontière.
            const corps = new FormData()
            corps.append('agent', String(agentId))
            corps.append('name', form.name.trim())
            corps.append('issuing_body', form.issuing_body.trim())
            corps.append('issue_date', form.issue_date)
            if (form.expiry_date) corps.append('expiry_date', form.expiry_date)
            if (fichier) corps.append('certificate_file', fichier)
            return agentsApi.createCertification(corps)
        },
        onSuccess: () => {
            rafraichir()
            setOuvert(false)
            setForm({ name: '', issuing_body: '', issue_date: '', expiry_date: '' })
            setFichier(null)
            notify('Certification déclarée')
        },
        onError: (err) => notifyError(apiErrorMessage(err, "La certification n'a pas pu être déclarée.")),
    })

    const retirer = useMutation({
        mutationFn: (certId: number) => agentsApi.deleteCertification(certId),
        onSuccess: () => { rafraichir(); notify('Certification retirée', 'info') },
        onError: (err) => notifyError(apiErrorMessage(err, "La certification n'a pas pu être retirée.")),
    })

    const telecharger = async (cert: AgentCertification) => {
        setEnTelechargement(cert.id)
        const erreur = await telechargerFichier(
            () => agentsApi.downloadCertification(cert.id),
            cert.file_name ?? `${cert.name}.pdf`,
        )
        setEnTelechargement(null)
        if (erreur) notifyError(erreur)
    }

    const today = new Date()

    return (
        <div className="space-y-3">
            {editable && (
                <div className="flex justify-end">
                    <button
                        onClick={() => setOuvert(true)}
                        className="flex items-center gap-2 px-3 py-2 bg-info-600 hover:bg-info-700 text-white rounded-xl text-sm font-medium"
                    >
                        <Plus size={15} aria-hidden="true" /> Déclarer une certification
                    </button>
                </div>
            )}

            {certifications.length === 0 ? (
                <EmptyTab icon={BadgeCheck} text="Aucune certification enregistrée pour cet agent." />
            ) : (
                <div className="space-y-2">
                    {certifications.map((cert: AgentCertification) => {
                        // Une certification expirée doit sauter aux yeux : c'est elle qui
                        // conditionne le maintien de qualification.
                        const expiry = cert.expiry_date ? new Date(cert.expiry_date) : null
                        const expired = expiry !== null && expiry < today
                        return (
                            <div key={cert.id} className={`card py-4 ${expired ? 'border-l-4 border-l-danger-500' : ''}`}>
                                <div className="flex items-start justify-between gap-4">
                                    <div className="min-w-0">
                                        <p className="font-medium text-gray-900">{cert.name}</p>
                                        {cert.issuing_body && (
                                            <p className="text-sm text-gray-500 mt-0.5">{cert.issuing_body}</p>
                                        )}
                                    </div>
                                    <div className="flex items-center gap-2 shrink-0">
                                        {expired && (
                                            <span className="badge bg-danger-100 text-danger-700 flex items-center gap-1">
                                                <AlertTriangle size={11} aria-hidden="true" /> Expirée
                                            </span>
                                        )}
                                        {/* Le certificat déposé devient enfin récupérable :
                                            le champ existait en base sans aucune commande
                                            pour le déposer ni le relire. */}
                                        {cert.has_file ? (
                                            <button
                                                onClick={() => telecharger(cert)}
                                                disabled={enTelechargement === cert.id}
                                                className="text-xs flex items-center gap-1 px-2.5 py-1.5 bg-asecna-50 text-asecna-700 hover:bg-asecna-100 rounded-lg disabled:opacity-40"
                                                title={cert.file_name ?? 'Télécharger le certificat'}
                                            >
                                                <Download size={13} aria-hidden="true" />
                                                {enTelechargement === cert.id ? '…' : 'Certificat'}
                                            </button>
                                        ) : (
                                            <span className="text-xs text-gray-400 flex items-center gap-1"
                                                title="Aucun certificat joint">
                                                <Paperclip size={12} aria-hidden="true" /> sans pièce
                                            </span>
                                        )}
                                        {editable && (
                                            <button
                                                onClick={() => retirer.mutate(cert.id)}
                                                disabled={retirer.isPending}
                                                aria-label={`Retirer la certification ${cert.name}`}
                                                className="p-2 rounded-lg text-gray-400 hover:text-danger-600 hover:bg-danger-50 disabled:opacity-40"
                                            >
                                                <Trash2 size={15} aria-hidden="true" />
                                            </button>
                                        )}
                                    </div>
                                </div>
                                <div className="flex flex-wrap gap-4 text-xs text-gray-500 mt-3 pt-3 border-t border-gray-50">
                                    <span>Obtenue le {new Date(cert.issue_date).toLocaleDateString('fr-FR')}</span>
                                    <span className={expired ? 'text-danger-600 font-medium' : ''}>
                                        {expiry
                                            ? `Expire le ${expiry.toLocaleDateString('fr-FR')}`
                                            : "Sans date d'expiration"}
                                    </span>
                                </div>
                            </div>
                        )
                    })}
                </div>
            )}

            <Modal
                titre="Déclarer une certification"
                description="Le certificat joint reste accessible aux seuls profils habilités à lire ce dossier."
                ouvert={ouvert}
                onClose={() => setOuvert(false)}
            >
                <form
                    onSubmit={(e) => { e.preventDefault(); ajouter.mutate() }}
                    className="space-y-3"
                >
                    <div>
                        <label className="block text-xs font-medium text-gray-600 mb-1">Intitulé</label>
                        <input
                            required value={form.name}
                            onChange={(e) => setForm(f => ({ ...f, name: e.target.value }))}
                            placeholder="Ex. Licence de contrôleur aérien"
                            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-info-500"
                        />
                    </div>
                    <div>
                        <label className="block text-xs font-medium text-gray-600 mb-1">
                            Organisme (facultatif)
                        </label>
                        <input
                            value={form.issuing_body}
                            onChange={(e) => setForm(f => ({ ...f, issuing_body: e.target.value }))}
                            placeholder="Ex. EAMAC"
                            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm"
                        />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="block text-xs font-medium text-gray-600 mb-1">Obtenue le</label>
                            <input
                                required type="date" value={form.issue_date}
                                onChange={(e) => setForm(f => ({ ...f, issue_date: e.target.value }))}
                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-medium text-gray-600 mb-1">
                                Expire le (facultatif)
                            </label>
                            <input
                                type="date" value={form.expiry_date}
                                onChange={(e) => setForm(f => ({ ...f, expiry_date: e.target.value }))}
                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm"
                            />
                        </div>
                    </div>
                    <div>
                        <label className="block text-xs font-medium text-gray-600 mb-1">
                            Certificat (facultatif)
                        </label>
                        <input
                            type="file"
                            accept=".pdf,.jpg,.jpeg,.png"
                            onChange={(e) => setFichier(e.target.files?.[0] ?? null)}
                            className="w-full text-sm text-gray-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-sm file:bg-gray-100 file:text-gray-700 hover:file:bg-gray-200"
                        />
                        {fichier && (
                            <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                                <Paperclip size={11} aria-hidden="true" /> {fichier.name}
                            </p>
                        )}
                    </div>
                    <ModalActions>
                        <button
                            type="button" onClick={() => setOuvert(false)}
                            className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl"
                        >
                            Annuler
                        </button>
                        <Button
                            type="submit"
                            variant="info"
                            loading={ajouter.isPending}
                            loadingLabel="Enregistrement…"
                            disabled={form.name.trim() === '' || !form.issue_date}
                            disabledReason="Saisir l'intitulé et la date d'obtention."
                        >
                            Déclarer
                        </Button>
                    </ModalActions>
                </form>
            </Modal>
        </div>
    )
}

// ─── Onglet Performances ─────────────────────────────────────────

function PerformancesTab({ performances, agentId, editable }: {
    performances: PerformanceIndicator[]; agentId: number; editable: boolean
}) {
    const qc = useQueryClient()
    const { notify, notifyError } = useToast()
    const [ouvert, setOuvert] = useState(false)
    const [form, setForm] = useState({
        year: new Date().getFullYear(), score: '', comments: '',
    })

    const noter = useMutation({
        mutationFn: () => agentsApi.createPerformance({
            agent: agentId,
            year: Number(form.year),
            score: Number(form.score),
            comments: form.comments.trim(),
        }),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['agent-performances'] })
            setOuvert(false)
            setForm({ year: new Date().getFullYear(), score: '', comments: '' })
            notify('Indicateur enregistré')
        },
        onError: (err) => notifyError(apiErrorMessage(
            err,
            // La contrainte `unique_perf_per_agent_year` remonte en 409 : le
            // message du serveur est plus parlant qu'un « Erreur ».
            "L'indicateur n'a pas pu être enregistré.",
        )),
    })

    const note = Number(form.score)
    const noteValide = form.score.trim() !== '' && Number.isFinite(note)
        && note >= 0 && note <= 100

    const sorted = [...performances].sort((a, b) => b.year - a.year)

    return (
        <div className="space-y-3">
            {editable && (
                <div className="flex justify-end">
                    <button
                        onClick={() => setOuvert(true)}
                        className="flex items-center gap-2 px-3 py-2 bg-info-600 hover:bg-info-700 text-white rounded-xl text-sm font-medium"
                    >
                        <Plus size={15} aria-hidden="true" /> Noter l'agent
                    </button>
                </div>
            )}

            {sorted.length === 0 ? (
                <EmptyTab icon={TrendingUp} text="Aucun indicateur de performance pour cet agent." />
            ) : (
                <div className="space-y-2">
                    {sorted.map((perf: PerformanceIndicator) => {
                        const valeur = Number(perf.score)
                        return (
                            <div key={perf.id} className="card py-4">
                                <div className="flex items-center justify-between gap-4">
                                    <span className="font-medium text-gray-900">{perf.year}</span>
                                    <span className={`text-lg font-bold ${valeur >= 70 ? 'text-success-600' : 'text-danger-600'}`}>
                                        {valeur}/100
                                    </span>
                                </div>
                                {/* Barre de lecture : la position vaut mieux qu'un nombre seul */}
                                <div className="h-2 bg-gray-100 rounded-full mt-2 overflow-hidden">
                                    <div
                                        className={`h-full rounded-full ${valeur >= 70 ? 'bg-success-500' : 'bg-danger-500'}`}
                                        style={{ width: `${Math.max(0, Math.min(100, valeur))}%` }}
                                    />
                                </div>
                                {perf.comments && (
                                    <p className="text-sm text-gray-500 mt-2">{perf.comments}</p>
                                )}
                            </div>
                        )
                    })}
                </div>
            )}

            <Modal
                titre="Noter l'agent"
                description="Un seul indicateur par agent et par année (règle métier)."
                ouvert={ouvert}
                onClose={() => setOuvert(false)}
            >
                <form
                    onSubmit={(e) => { e.preventDefault(); noter.mutate() }}
                    className="space-y-3"
                >
                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="block text-xs font-medium text-gray-600 mb-1">Année</label>
                            <input
                                required type="number" min={2000} max={2100} value={form.year}
                                onChange={(e) => setForm(f => ({ ...f, year: Number(e.target.value) }))}
                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm"
                            />
                        </div>
                        <div>
                            <label className="block text-xs font-medium text-gray-600 mb-1">
                                Score (0 à 100)
                            </label>
                            <input
                                required type="number" min={0} max={100} step="0.01" value={form.score}
                                onChange={(e) => setForm(f => ({ ...f, score: e.target.value }))}
                                placeholder="0"
                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm"
                            />
                        </div>
                    </div>
                    <div>
                        <label className="block text-xs font-medium text-gray-600 mb-1">Appréciation</label>
                        <textarea
                            value={form.comments} rows={3}
                            onChange={(e) => setForm(f => ({ ...f, comments: e.target.value }))}
                            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm resize-none"
                        />
                    </div>
                    <ModalActions>
                        <button
                            type="button" onClick={() => setOuvert(false)}
                            className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-xl"
                        >
                            Annuler
                        </button>
                        <Button
                            type="submit"
                            variant="info"
                            loading={noter.isPending}
                            loadingLabel="Enregistrement…"
                            disabled={!noteValide}
                            disabledReason="Saisir un score compris entre 0 et 100."
                        >
                            Enregistrer
                        </Button>
                    </ModalActions>
                </form>
            </Modal>
        </div>
    )
}

// ─── Onglet Profil ────────────────────────────────────────────────────────────
function ProfilTab({ user, profile }: { user: UserType; profile: AgentProfile | null | undefined }) {
    return (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="card space-y-4">
                <h2 className="font-semibold text-gray-900 flex items-center gap-2 text-sm uppercase tracking-wide text-gray-500">
                    <User size={14} /> Identité
                </h2>
                {[
                    { label: 'Matricule', value: user.matricule },
                    { label: 'Email', value: user.email },
                    { label: 'Prénom', value: user.first_name },
                    { label: 'Nom', value: user.last_name },
                    { label: 'Compte actif', value: user.is_active ? '✅ Oui' : '❌ Non' },
                ].map(({ label, value }) => (
                    <div key={label}>
                        <p className="text-xs text-gray-400">{label}</p>
                        <p className="text-sm font-medium text-gray-900">{value || '—'}</p>
                    </div>
                ))}
            </div>

            {profile && (
                <div className="card space-y-4">
                    <h2 className="font-semibold text-gray-900 flex items-center gap-2 text-sm uppercase tracking-wide text-gray-500">
                        <Briefcase size={14} /> Parcours
                    </h2>
                    {[
                        { label: 'Statut', value: profile.status ? AgentStatusLabels[profile.status as AgentStatus] : '—' },
                        { label: 'Unité', value: profile.unit_detail?.name ?? profile.unit_detail?.code ?? '—' },
                        { label: 'Spécialité', value: profile.specialty_detail?.name ?? '—' },
                        { label: 'Date de recrutement', value: profile.hire_date ? new Date(profile.hire_date).toLocaleDateString('fr-FR') : '—' },
                        { label: 'Qualification', value: profile.qualification_date ? new Date(profile.qualification_date).toLocaleDateString('fr-FR') : 'Pas encore qualifié' },
                    ].map(({ label, value }) => (
                        <div key={label}>
                            <p className="text-xs text-gray-400">{label}</p>
                            <p className="text-sm font-medium text-gray-900">{value}</p>
                        </div>
                    ))}
                </div>
            )}
        </div>
    )
}

// ─── Onglet Probation ─────────────────────────────────────────────────────────
function ProbationTab({ probations }: { probations: ProbationPeriod[]; agentId?: number }) {
    const now = useNow()
    if (probations.length === 0) return (
        <div className="card text-center py-10 text-gray-400">
            <ClipboardList size={36} className="mx-auto mb-2 opacity-30" />
            <p>Aucune période d'essai enregistrée pour cet agent</p>
            <Link to="/probation" className="mt-3 inline-flex items-center gap-1 text-sm text-info-600 hover:underline">
                <ExternalLink size={13} /> Voir toutes les probations
            </Link>
        </div>
    )
    return (
        <div className="space-y-3">
            <div className="flex items-center justify-between">
                <h2 className="font-semibold text-gray-900">{probations.length} période(s) d'essai</h2>
                <Link to="/probation" className="text-sm text-info-600 hover:underline flex items-center gap-1">
                    <ExternalLink size={13} /> Vue complète
                </Link>
            </div>
            {probations.map((p: ProbationPeriod) => {
                const status = p.probation_status as ProbationStatus
                const daysLeft = daysUntil(p.end_date, now)
                return (
                    <div key={p.id} className="card border-l-4 border-l-info-400 space-y-3">
                        <div className="flex items-center justify-between">
                            <span className="font-medium text-gray-900">Tentative #{p.attempt_number}</span>
                            <span className={`badge ${ProbationStatusColors[status]}`}>
                                {ProbationStatusLabels[status]}
                            </span>
                        </div>
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                            <div><p className="text-xs text-gray-400">Début</p><p>{new Date(p.start_date).toLocaleDateString('fr-FR')}</p></div>
                            <div><p className="text-xs text-gray-400">Fin prévue</p><p>{new Date(p.end_date).toLocaleDateString('fr-FR')}</p></div>
                            {status === 'IN_PROGRESS' && daysLeft > 0 && (
                                <div><p className="text-xs text-gray-400">Jours restants</p><p className="text-warning-600 font-semibold">{daysLeft} jours</p></div>
                            )}
                            {p.actual_end_date && (
                                <div><p className="text-xs text-gray-400">Fin effective</p><p>{new Date(p.actual_end_date).toLocaleDateString('fr-FR')}</p></div>
                            )}
                        </div>
                        {p.unit_chief_comment && (
                            <div className="bg-gray-50 rounded-lg p-3">
                                <p className="text-xs text-gray-400 mb-1">Commentaire chef d'unité</p>
                                <p className="text-sm text-gray-700">{p.unit_chief_comment}</p>
                            </div>
                        )}
                        {p.mentor_comment && (
                            <div className="bg-info-50 rounded-lg p-3">
                                <p className="text-xs text-info-400 mb-1">Commentaire mentor</p>
                                <p className="text-sm text-gray-700">{p.mentor_comment}</p>
                            </div>
                        )}
                    </div>
                )
            })}
        </div>
    )
}

// ─── Onglet Mentorat ──────────────────────────────────────────────────────────
function MentoratTab({ mentorings }: { mentorings: MentoringRecord[] }) {
    if (mentorings.length === 0) return (
        <div className="card text-center py-10 text-gray-400">
            <BookOpen size={36} className="mx-auto mb-2 opacity-30" />
            <p>Aucune fiche de mentorat pour cet agent</p>
            <Link to="/mentoring" className="mt-3 inline-flex items-center gap-1 text-sm text-info-600 hover:underline">
                <ExternalLink size={13} /> Voir toutes les fiches
            </Link>
        </div>
    )
    return (
        <div className="space-y-3">
            <div className="flex items-center justify-between">
                <h2 className="font-semibold text-gray-900">{mentorings.length} fiche(s) de mentorat</h2>
                <Link to="/mentoring" className="text-sm text-info-600 hover:underline flex items-center gap-1">
                    <ExternalLink size={13} /> Vue complète
                </Link>
            </div>
            {mentorings.map((m: MentoringRecord) => {
                const status = m.mentoring_status as MentoringStatus
                return (
                    <div key={m.id} className="card border-l-4 border-l-info-400 space-y-3">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-xs text-gray-400">Mentor</p>
                                <p className="font-medium text-gray-900">
                                    {m.mentor_detail ? `${m.mentor_detail.first_name} ${m.mentor_detail.last_name}` : `#${m.mentor}`}
                                </p>
                            </div>
                            <span className={`badge ${MentoringStatusColors[status]}`}>
                                {MentoringStatusLabels[status]}
                            </span>
                        </div>
                        <div>
                            <p className="text-xs text-gray-400 mb-1">Objectifs</p>
                            <p className="text-sm text-gray-700">{m.objectives || '—'}</p>
                        </div>
                        {m.mentor_observations && (
                            <div className="bg-info-50 rounded-lg p-3">
                                <p className="text-xs text-info-400 mb-1">Observations du mentor</p>
                                <p className="text-sm text-gray-700">{m.mentor_observations}</p>
                            </div>
                        )}
                        <div className="flex gap-4 text-xs text-gray-400">
                            <span>Début : {new Date(m.start_date).toLocaleDateString('fr-FR')}</span>
                            {m.end_date && <span>Fin : {new Date(m.end_date).toLocaleDateString('fr-FR')}</span>}
                        </div>
                    </div>
                )
            })}
        </div>
    )
}

// ─── Onglet ARCEP ─────────────────────────────────────────────────────────────
function ARCEPTab({ books }: { books: ARCEPBook[] }) {
    if (books.length === 0) return (
        <div className="card text-center py-10 text-gray-400">
            <BookMarked size={36} className="mx-auto mb-2 opacity-30" />
            <p>Aucun carnet ARCEP pour cet agent</p>
            <Link to="/arcep" className="mt-3 inline-flex items-center gap-1 text-sm text-info-600 hover:underline">
                <ExternalLink size={13} /> Voir tous les carnets
            </Link>
        </div>
    )
    return (
        <div className="space-y-4">
            {books.map((book: ARCEPBook) => (
                <ARCEPBookDetail key={book.id} book={book} />
            ))}
        </div>
    )
}

function ARCEPBookDetail({ book }: { book: ARCEPBook }) {
    const { data: entriesData } = useQuery({
        queryKey: ['arcep-entries-agent', book.id],
        queryFn: () => arcepApi.entries(book.id).then(r => r.data),
    })
    const entries = entriesData?.results ?? []
    const totalHours = entries.reduce((s: number, e: ARCEPEntry) => s + Number(e.duration_hours), 0)

    return (
        <div className="card space-y-4">
            <div className="flex items-center justify-between gap-3 flex-wrap">
                <div className="flex items-center gap-3 flex-wrap">
                    <span className={`badge ${book.is_active ? 'bg-success-100 text-success-700' : 'bg-gray-100 text-gray-500'}`}>
                        {book.is_active ? '● Actif' : '○ Inactif'}
                    </span>
                    <span className="text-sm text-gray-500">
                        Ouvert le {new Date(book.opened_at).toLocaleDateString('fr-FR')}
                    </span>
                    {/* L'identite de l'agent est deja l'en-tete de cette fiche :
                        on ne la repete pas, mais l'etat des echeances et des
                        visas fait partie du carnet et doit se lire ici aussi. */}
                    <QualificationAlertBadge summary={book.qualifications_summary} />
                    {(book.pending_signature_count ?? 0) > 0 && (
                        <span className="badge bg-accent-100 text-accent-700 text-xs">
                            {book.pending_signature_count} entrée(s) sans visa
                        </span>
                    )}
                </div>
                <div className="text-right">
                    <p className="text-2xl font-bold text-info-700">{totalHours}h</p>
                    <p className="text-xs text-gray-400">total enregistré</p>
                </div>
            </div>

            {/* Qualifications et echeances du titulaire — meme tableau que
                l'ecran « Carnets ARCEP ». */}
            <QualificationsPanel
                items={book.qualifications ?? []}
                summary={book.qualifications_summary}
            />

            {entries.length > 0 && (
                <div>
                    <p className="text-sm font-medium text-gray-700 mb-2">{entries.length} entrée(s)</p>
                    <div className="space-y-2">
                        {entries.slice(0, 5).map((e: ARCEPEntry) => (
                            <div key={e.id} className="flex items-center justify-between bg-gray-50 rounded-lg px-3 py-2 text-sm">
                                <div>
                                    <span className="text-gray-500 text-xs mr-2">{new Date(e.entry_date).toLocaleDateString('fr-FR')}</span>
                                    <span className="text-gray-800">{e.activity}</span>
                                </div>
                                <span className="font-medium text-info-600">{e.duration_hours}h</span>
                            </div>
                        ))}
                        {entries.length > 5 && (
                            <p className="text-xs text-gray-400 pl-3">+ {entries.length - 5} autres entrées</p>
                        )}
                    </div>
                </div>
            )}
        </div>
    )
}

// ─── Onglet Rapports ──────────────────────────────────────────────────────────
function RapportsTab({ reports }: { reports: Report[] }) {
    if (reports.length === 0) return (
        <div className="card text-center py-10 text-gray-400">
            <FileText size={36} className="mx-auto mb-2 opacity-30" />
            <p>Aucun rapport pour cet agent</p>
            <Link to="/reports" className="mt-3 inline-flex items-center gap-1 text-sm text-info-600 hover:underline">
                <ExternalLink size={13} /> Voir tous les rapports
            </Link>
        </div>
    )
    return (
        <div className="space-y-3">
            <div className="flex items-center justify-between">
                <h2 className="font-semibold text-gray-900">{reports.length} rapport(s)</h2>
                <Link to="/reports" className="text-sm text-info-600 hover:underline flex items-center gap-1">
                    <ExternalLink size={13} /> Vue complète
                </Link>
            </div>
            {reports.map((r: Report) => {
                const status = r.report_status as ReportStatus
                const type = r.report_type as ReportType
                return (
                    <div key={r.id} className="card border-l-4 border-l-accent-400 space-y-2">
                        <div className="flex items-start justify-between">
                            <div>
                                <p className="font-medium text-gray-900">{r.title}</p>
                                <p className="text-xs text-gray-400 mt-0.5">{ReportTypeLabels[type]}</p>
                            </div>
                            <span className={`badge ${ReportStatusColors[status]}`}>
                                {ReportStatusLabels[status]}
                            </span>
                        </div>
                        {r.content && (
                            <p className="text-sm text-gray-600 line-clamp-2">{r.content}</p>
                        )}
                        {r.conclusion && (
                            <div className="bg-accent-50 rounded p-2">
                                <p className="text-xs text-accent-400 mb-0.5">Conclusion</p>
                                <p className="text-sm text-gray-700">{r.conclusion}</p>
                            </div>
                        )}
                        <p className="text-xs text-gray-400">
                            Créé le {new Date(r.created_at).toLocaleDateString('fr-FR')}
                        </p>
                    </div>
                )
            })}
        </div>
    )
}
