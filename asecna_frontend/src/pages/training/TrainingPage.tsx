import { useQuery, useQueryClient } from '@tanstack/react-query'
import { trainingApi, agentsApi } from '../../api'
import { useAuth } from '../../store/authContextValue'
import {
    Download, Paperclip,
    GraduationCap, BookOpen, Plus, X, Users,
    Clock, Target, BookCheck, FileText, Eye, EyeOff, Trash2,
} from 'lucide-react'
import { useState } from 'react'
import { apiErrorMessage } from '../../api/client'
import type { User, Internship, Training, Course, Specialty } from '../../types'
import { hasAnyRole, hasRole } from '../../utils/roles'
import { useToast } from '../../components/ui/toastContext'
import { telechargerFichier } from '../../utils/download'
import Modal from '../../components/ui/Modal'
import PageHeader from '../../components/ui/PageHeader'
import Button from '../../components/ui/Button'

const TYPE_LABELS: Record<string, string> = {
    QUALIFYING: 'Qualification', CONTINUING: 'Formation continue',
    REFRESHER: 'Recyclage', INITIAL: 'Formation initiale',
}
const TYPE_COLORS: Record<string, string> = {
    QUALIFYING: 'bg-asecna-100 text-asecna-700 dark:bg-asecna-500/20 dark:text-asecna-400', CONTINUING: 'bg-info-100 text-info-700 dark:bg-info-500/20 dark:text-info-400',
    REFRESHER: 'bg-warning-100 text-warning-700 dark:bg-warning-500/20 dark:text-warning-400', INITIAL: 'bg-accent-100 text-accent-700 dark:bg-accent-500/20 dark:text-accent-400',
}

const canCreate = (user: User | null) => hasAnyRole(user, 'INSTRUCTOR', 'UNIT_CHIEF')

/**
 * Seul un INSTRUCTEUR (ou un admin) dépose et publie un cours : c'est la
 * règle de `CourseViewSet.get_permissions` côté serveur. Un chef d'unité
 * recevrait un 403.
 */
const canManageCourses = (user: User | null) => hasRole(user, 'INSTRUCTOR')

export default function TrainingPage() {
    const { user } = useAuth()
    const qc = useQueryClient()
    const [activeTab, setActiveTab] = useState<'trainings' | 'courses' | 'internships'>('trainings')
    const [showCreateInternship, setShowCreateInternship] = useState(false)
    const [showCreateCourse, setShowCreateCourse] = useState(false)
    const [internForm, setInternForm] = useState({ agent: '', training: '', start_date: '', end_date: '' })
    const [courseForm, setCourseForm] = useState({ title: '', training: '', content: '', order: 0 })
    const [support, setSupport] = useState<File | null>(null)
    const [enTelechargement, setEnTelechargement] = useState<number | null>(null)

    // Les messages passent par la pile partagée (components/ui/Toast) :
    // la confirmation reste visible même quand l'action part du bas de la
    // page, là où l'ancien bandeau en tête de contenu était hors écran.
    const { notify: pushToast } = useToast()
    const notify = (text: string, ok = true) =>
        pushToast(text, ok ? 'success' : 'error')

    const { data: specialtiesData } = useQuery({
        queryKey: ['specialties'],
        queryFn: () => trainingApi.specialties().then(r => r.data),
    })
    const { data: trainingsData, isLoading: loadingT } = useQuery({
        queryKey: ['trainings'],
        queryFn: () => trainingApi.trainings().then(r => r.data),
    })
    const { data: internshipsData, isLoading: loadingI } = useQuery({
        queryKey: ['internships'],
        queryFn: () => trainingApi.internships().then(r => r.data),
    })
    const { data: agentsData } = useQuery({
        queryKey: ['agents-select-training'],
        queryFn: () => agentsApi.list().then(r => r.data),
        enabled: showCreateInternship,
    })
    // Cours e-learning. Le backend filtre déjà par rôle : un agent ne reçoit
    // que les cours publiés, un instructeur voit aussi ses brouillons.
    const { data: coursesData, isLoading: loadingC } = useQuery({
        queryKey: ['courses'],
        queryFn: () => trainingApi.courses().then(r => r.data),
    })

    const courses = coursesData?.results ?? []
    const specialties = specialtiesData?.results ?? []
    const trainings = trainingsData?.results ?? []
    const internships = internshipsData?.results ?? []
    const agents = agentsData?.results ?? []

    const activeInternships = internships.filter((i: Internship) => !i.is_passed)
    const passedInternships = internships.filter((i: Internship) => i.is_passed)

    const refreshCourses = () => qc.invalidateQueries({ queryKey: ['courses'] })

    const telechargerSupport = async (cours: Course) => {
        setEnTelechargement(cours.id)
        const erreur = await telechargerFichier(
            () => trainingApi.downloadCourse(cours.id),
            cours.file_name ?? `${cours.title}.pdf`,
        )
        setEnTelechargement(null)
        if (erreur) notify(erreur, false)
    }

    const handleCreateCourse = async (e: React.FormEvent) => {
        e.preventDefault()
        try {
            // `instructor` est imposé côté serveur (utilisateur connecté) et
            // `is_published` vaut false : un cours naît en brouillon.
            //
            // Avec un support joint, la requête part en multipart : c'est la
            // seule façon de transporter un fichier.
            const corps = new FormData()
            corps.append('title', courseForm.title)
            corps.append('training', String(Number(courseForm.training)))
            corps.append('content', courseForm.content)
            corps.append('order', String(Number(courseForm.order) || 0))
            if (support) corps.append('file', support)
            await trainingApi.createCourse(corps)
            refreshCourses()
            setShowCreateCourse(false)
            setCourseForm({ title: '', training: '', content: '', order: 0 })
            setSupport(null)
            notify('Cours créé — il reste en brouillon tant qu\'il n\'est pas publié.')
        } catch (err: unknown) {
            notify(apiErrorMessage(err, 'Création du cours impossible.'), false)
        }
    }

    const togglePublish = async (course: Course) => {
        try {
            if (course.is_published) {
                await trainingApi.unpublishCourse(course.id)
                notify('Cours dépublié — il disparaît de la vue des agents.')
            } else {
                await trainingApi.publishCourse(course.id)
                notify('Cours publié — il est visible des agents.')
            }
            refreshCourses()
        } catch (err: unknown) {
            notify(apiErrorMessage(err, 'Opération impossible.'), false)
        }
    }

    const removeCourse = async (course: Course) => {
        try {
            await trainingApi.deleteCourse(course.id)
            refreshCourses()
            notify('Cours supprimé.')
        } catch (err: unknown) {
            notify(apiErrorMessage(err, 'Suppression impossible.'), false)
        }
    }

    const handleCreateInternship = async (e: React.FormEvent) => {
        e.preventDefault()
        try {
            // L'import dynamique de `api/client` annulait le decoupage du
            // bundle : le module est deja importe statiquement par ailleurs,
            // Vite emettait un avertissement et gardait tout dans le meme
            // morceau. On passe par la couche `api`, comme les autres ecrans.
            await trainingApi.createInternship({
                agent: Number(internForm.agent),
                training: Number(internForm.training),
                start_date: internForm.start_date,
                end_date: internForm.end_date,
            })
            qc.invalidateQueries({ queryKey: ['internships'] })
            setShowCreateInternship(false)
            setInternForm({ agent: '', training: '', start_date: '', end_date: '' })
            notify('Stage créé avec succès')
        } catch (err: unknown) {
            notify(apiErrorMessage(err, 'Erreur'), false)
        }
    }

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Formations & stages"
                icone={GraduationCap}
                fil={[{ label: 'Formations' }]}
                sousTitre={`${trainingsData?.count ?? 0} formations · ${internshipsData?.count ?? 0} stages`}
                actions={canCreate(user) && (
                    <Button icon={Plus} onClick={() => setShowCreateInternship(true)}>
                        Inscrire à un stage
                    </Button>
                )}
            />


            {/* Spécialités */}
            {specialties.length > 0 && (
                <div className="flex flex-wrap gap-2">
                    {specialties.map((s: Specialty) => (
                        <span key={s.id} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-asecna-50 border border-asecna-100 text-asecna-700 rounded-full text-sm dark:bg-asecna-500/15 dark:text-asecna-400">
                            <span className="font-bold font-mono text-xs">{s.code}</span>
                            <span>{s.name}</span>
                        </span>
                    ))}
                </div>
            )}

            {/* Stats rapides */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="card text-center py-4">
                    <div className="text-2xl font-bold text-accent-600">{trainingsData?.count ?? 0}</div>
                    <div className="text-xs text-gray-500 mt-1">Formations</div>
                </div>
                <div className="card text-center py-4">
                    <div className="text-2xl font-bold text-info-600">{activeInternships.length}</div>
                    <div className="text-xs text-gray-500 mt-1">Stages en cours</div>
                </div>
                <div className="card text-center py-4">
                    <div className="text-2xl font-bold text-success-600">{passedInternships.length}</div>
                    <div className="text-xs text-gray-500 mt-1">Stages réussis</div>
                </div>
                <div className="card text-center py-4">
                    <div className="text-2xl font-bold text-gray-600 dark:text-gray-300">
                        {trainings.filter((t: Training) => t.training_type === 'QUALIFYING').length}
                    </div>
                    <div className="text-xs text-gray-500 mt-1">Qualifiantes</div>
                </div>
            </div>

            {/* Tabs */}
            <div className="flex gap-1 bg-gray-100 p-1 rounded-xl w-fit dark:bg-white/5">
                {([
                    ['trainings', 'Formations', BookOpen],
                    ['courses', 'Cours', FileText],
                    ['internships', 'Stages', Users],
                ] as const).map(([key, label, Icon]) => (
                    <button key={key} onClick={() => setActiveTab(key)}
                        className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${activeTab === key ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}>
                        <Icon size={15} /> {label}
                    </button>
                ))}
            </div>

            {/* Onglet Formations */}
            {activeTab === 'trainings' && (
                loadingT ? (
                    <div className="flex items-center justify-center h-40">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-accent-600" />
                    </div>
                ) : trainings.length === 0 ? (
                    <div className="card text-center py-12 text-gray-400">
                        <BookOpen size={40} className="mx-auto mb-2 opacity-30" />
                        <p>Aucune formation enregistrée</p>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {trainings.map((t: Training) => (
                            <div key={t.id} className="card hover:shadow-md transition-shadow">
                                <div className="flex items-start justify-between mb-3">
                                    <div className="flex-1">
                                        <h3 className="card-title">{t.title}</h3>
                                        <p className="text-xs text-gray-400 mt-0.5">{t.specialty_detail?.name ?? '—'}</p>
                                    </div>
                                    <span className={`badge ml-2 text-xs ${TYPE_COLORS[t.training_type] ?? 'bg-gray-100 text-gray-600 dark:bg-white/5'}`}>
                                        {TYPE_LABELS[t.training_type] ?? t.training_type}
                                    </span>
                                </div>
                                {t.description && <p className="text-sm text-gray-600 mb-3 line-clamp-2 dark:text-gray-300">{t.description}</p>}
                                <div className="flex flex-wrap gap-3 text-xs text-gray-500 pt-3 border-t border-gray-50">
                                    <span className="flex items-center gap-1"><Clock size={11} /> {t.duration_days}j</span>
                                    <span className="flex items-center gap-1"><Target size={11} /> Seuil {t.passing_score}%</span>
                                    <span className="flex items-center gap-1"><BookCheck size={11} />
                                        {internships.filter((i: Internship) => i.training === t.id).length} stagiaire(s)
                                    </span>
                                    <span className={`ml-auto font-medium ${t.is_active ? 'text-success-600' : 'text-gray-400'}`}>
                                        {t.is_active ? '● Actif' : '○ Inactif'}
                                    </span>
                                </div>
                            </div>
                        ))}
                    </div>
                )
            )}

            {/* Onglet Cours */}
            {activeTab === 'courses' && (
                <div className="space-y-4">
                    {canManageCourses(user) && (
                        <div className="flex justify-end">
                            <button
                                onClick={() => setShowCreateCourse(v => !v)}
                                className="btn btn-accent"
                            >
                                {showCreateCourse ? <X size={16} /> : <Plus size={16} />}
                                {showCreateCourse ? 'Annuler' : 'Nouveau cours'}
                            </button>
                        </div>
                    )}

                    {showCreateCourse && (
                        <form onSubmit={handleCreateCourse} className="card space-y-3">
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <div className="md:col-span-2">
                                    <label className="form-label">Titre *</label>
                                    <input
                                        required value={courseForm.title}
                                        onChange={e => setCourseForm(f => ({ ...f, title: e.target.value }))}
                                        className="form-control"
                                        placeholder="Ex : Phraséologie — module 1"
                                    />
                                </div>
                                <div>
                                    <label className="form-label">Formation *</label>
                                    <select
                                        required value={courseForm.training}
                                        onChange={e => setCourseForm(f => ({ ...f, training: e.target.value }))}
                                        className="form-control"
                                    >
                                        <option value="">— Choisir —</option>
                                        {trainings.map((t: Training) => (
                                            <option key={t.id} value={t.id}>{t.title}</option>
                                        ))}
                                    </select>
                                </div>
                            </div>
                            <div>
                                <label className="form-label">Contenu *</label>
                                <textarea
                                    required rows={4} value={courseForm.content}
                                    onChange={e => setCourseForm(f => ({ ...f, content: e.target.value }))}
                                    className="form-control"
                                />
                            </div>
                                <div>
                                    <label className="form-label">
                                        Support à télécharger (facultatif)
                                    </label>
                                    <input
                                        type="file"
                                        accept=".pdf,.doc,.docx,.ppt,.pptx,.zip"
                                        onChange={(e) => setSupport(e.target.files?.[0] ?? null)}
                                        className="w-full text-sm text-gray-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-sm file:bg-gray-100 file:text-gray-700 hover:file:bg-gray-200 dark:text-gray-300"
                                    />
                                    {support && (
                                        <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                                            <Paperclip size={11} aria-hidden="true" /> {support.name}
                                        </p>
                                    )}
                                </div>
                            <button type="submit" className="btn btn-accent">
                                Créer le cours
                            </button>
                        </form>
                    )}

                    {loadingC ? (
                        <div className="flex items-center justify-center h-40">
                            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-accent-600" />
                        </div>
                    ) : courses.length === 0 ? (
                        <div className="card text-center py-12 text-gray-400">
                            <FileText size={40} className="mx-auto mb-2 opacity-30" />
                            <p>Aucun cours disponible</p>
                        </div>
                    ) : (
                        <div className="space-y-3">
                            {courses.map((c: Course) => (
                                <div key={c.id} className="card flex items-start justify-between gap-4">
                                    <div className="min-w-0">
                                        <div className="flex items-center gap-2 flex-wrap mb-1">
                                            <h3 className="card-title">{c.title}</h3>
                                            <span className={`badge text-xs ${c.is_published ? 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400' : 'bg-gray-100 text-gray-500 dark:bg-white/5'}`}>
                                                {c.is_published ? 'Publié' : 'Brouillon'}
                                            </span>
                                        </div>
                                        <p className="text-xs text-gray-400 mb-2">
                                            {c.training_detail?.title ?? trainings.find((t: Training) => t.id === c.training)?.title ?? '—'}
                                        </p>
                                        <p className="text-sm text-gray-600 line-clamp-2 whitespace-pre-wrap dark:text-gray-300">{c.content}</p>
                                    </div>
                                    <div className="flex items-center gap-2 shrink-0">
                                        {/* Le support déposé devient récupérable :
                                            un cours « à télécharger » sans rien à
                                            télécharger n'avait pas de sens. */}
                                        {c.has_file && (
                                            <button
                                                onClick={() => telechargerSupport(c)}
                                                disabled={enTelechargement === c.id}
                                                title={c.file_name ?? 'Télécharger le support'}
                                                className="btn btn-soft-asecna btn-sm"
                                            >
                                                <Download size={13} aria-hidden="true" />
                                                {enTelechargement === c.id ? '…' : 'Support'}
                                            </button>
                                        )}
                                        {canManageCourses(user) && (
                                            <>
                                            <button
                                                onClick={() => togglePublish(c)}
                                                className={`text-xs px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition-colors ${c.is_published
                                                    ? 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                                                    : 'bg-success-600 text-white hover:bg-success-700'}`}
                                            >
                                                {c.is_published ? <><EyeOff size={13} /> Dépublier</> : <><Eye size={13} /> Publier</>}
                                            </button>
                                            <button
                                                onClick={() => removeCourse(c)}
                                                title="Supprimer le cours"
                                                className="p-2 rounded-lg text-gray-400 hover:text-danger-600 hover:bg-danger-50"
                                            >
                                                <Trash2 size={15} />
                                            </button>
                                            </>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            )}

            {/* Onglet Stages */}
            {activeTab === 'internships' && (
                loadingI ? (
                    <div className="flex items-center justify-center h-40">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-accent-600" />
                    </div>
                ) : internships.length === 0 ? (
                    <div className="card text-center py-12 text-gray-400">
                        <Users size={40} className="mx-auto mb-2 opacity-30" />
                        <p>Aucun stage enregistré</p>
                        {canCreate(user) && (
                            <button onClick={() => setShowCreateInternship(true)}
                                className="mt-3 text-sm text-accent-600 hover:underline">
                                Inscrire un agent →
                            </button>
                        )}
                    </div>
                ) : (
                    <div className="card p-0 overflow-hidden">
                        <table className="table-admin">
                            <thead>
                                <tr>
                                    {['Agent', 'Formation', 'Début', 'Fin', 'Statut'].map(h => (
                                        <th key={h}>{h}</th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody>
                                {internships.map((i: Internship) => (
                                    <tr key={i.id}>
                                        <td>
                                            <div className="font-medium text-gray-900 dark:text-white">{i.agent_detail?.first_name} {i.agent_detail?.last_name}</div>
                                            <div className="text-xs text-gray-400 font-mono">{i.agent_detail?.matricule}</div>
                                        </td>
                                        <td className="text-gray-600 dark:text-gray-300">{i.training_detail?.title ?? '—'}</td>
                                        <td className="text-gray-500 dark:text-gray-400 text-xs">{new Date(i.start_date).toLocaleDateString('fr-FR')}</td>
                                        <td className="text-gray-500 dark:text-gray-400 text-xs">{new Date(i.end_date).toLocaleDateString('fr-FR')}</td>
                                        <td>
                                            <span className={`badge text-xs ${i.is_passed ? 'bg-success-100 text-success-700 dark:bg-success-500/20 dark:text-success-400' : 'bg-info-100 text-info-700 dark:bg-info-500/20 dark:text-info-400'}`}>
                                                {i.is_passed ? 'Réussi ✓' : 'En cours'}
                                            </span>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )
            )}

            {/* Modal : Inscrire à un stage */}
            {showCreateInternship && (
                <Modal
                    titre="Inscrire un agent à un stage"
                    onClose={() => setShowCreateInternship(false)}
                >
                    <form onSubmit={handleCreateInternship} className="space-y-4">
                        <div>
                            <label className="form-label">Agent *</label>
                            <select required value={internForm.agent} onChange={e => setInternForm(f => ({ ...f, agent: e.target.value }))}
                                className="form-control">
                                <option value="">— Choisir un agent —</option>
                                {agents.map((a: User) => (
                                    <option key={a.id} value={a.id}>{a.first_name} {a.last_name} ({a.matricule})</option>
                                ))}
                            </select>
                        </div>
                        <div>
                            <label className="form-label">Formation *</label>
                            <select required value={internForm.training} onChange={e => setInternForm(f => ({ ...f, training: e.target.value }))}
                                className="form-control">
                                <option value="">— Choisir une formation —</option>
                                {trainings.map((t: Training) => (
                                    <option key={t.id} value={t.id}>{t.title}</option>
                                ))}
                            </select>
                        </div>
                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="form-label">Début *</label>
                                <input required type="date" value={internForm.start_date}
                                    onChange={e => setInternForm(f => ({ ...f, start_date: e.target.value }))}
                                    className="form-control" />
                            </div>
                            <div>
                                <label className="form-label">Fin *</label>
                                <input required type="date" value={internForm.end_date}
                                    onChange={e => setInternForm(f => ({ ...f, end_date: e.target.value }))}
                                    className="form-control" />
                            </div>
                        </div>
                        <div className="flex gap-3 justify-end pt-2">
                            <button type="button" onClick={() => setShowCreateInternship(false)} className="btn btn-ghost">Annuler</button>
                            <button type="submit"
                                className="btn btn-accent">
                                Créer le stage
                            </button>
                        </div>
                    </form>
                </Modal>
            )}
        </div>
    )
}
