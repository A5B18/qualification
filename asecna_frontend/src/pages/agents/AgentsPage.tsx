import { useQuery } from '@tanstack/react-query'
import { agentsApi } from '../../api'
import { useNavigate } from 'react-router-dom'
import { Users, Search, ChevronRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import {
    AgentStatusLabels, AgentStatusColors,
    type AgentStatus, type User,
} from '../../types'
import { clickableRow } from '../../utils/clickableRow'
import PageHeader from '../../components/ui/PageHeader'

export default function AgentsPage() {
    const navigate = useNavigate()
    const [search, setSearch] = useState('')
    const [debounced, setDebounced] = useState('')
    const [statusFilter, setStatusFilter] = useState('')

    // La recherche part au serveur (`?search=`), qui interroge matricule, nom,
    // prénom et courriel sur l'ensemble des agents. Elle était purement locale
    // et ne portait donc que sur la page reçue : un agent absent de celle-ci
    // restait introuvable. On temporise la frappe pour ne pas lancer une
    // requête par caractère.
    useEffect(() => {
        const timer = setTimeout(() => setDebounced(search.trim()), 300)
        return () => clearTimeout(timer)
    }, [search])

    const { data, isLoading } = useQuery({
        queryKey: ['agents-profiles', debounced, statusFilter],
        queryFn: () => agentsApi.profiles({
            ...(debounced ? { search: debounced } : {}),
            ...(statusFilter ? { status: statusFilter } : {}),
        }).then(r => r.data),
        // Garde la liste précédente pendant la frappe : sans cela, chaque
        // caractère vidait le tableau le temps de la requête.
        placeholderData: (previous) => previous,
    })

    const filtered = data?.results ?? []

    return (
        <div className="space-y-6">
            <PageHeader
                titre="Agents"
                icone={Users}
                fil={[{ label: 'Agents' }]}
                sousTitre={`${data?.count ?? 0} agent${(data?.count ?? 0) > 1 ? 's' : ''}`
                    + ((debounced || statusFilter) ? ' trouvé(s)' : ' enregistré(s)')}
            />

            {/* Barre de recherche */}
            <div className="card p-4">
                <div className="flex flex-col md:flex-row gap-3">
                    <div className="relative flex-1">
                        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                        <input
                            type="text"
                            placeholder="Rechercher par matricule, nom, prénom, courriel..."
                            value={search}
                            onChange={e => setSearch(e.target.value)}
                            className="form-control pl-9"
                        />
                    </div>
                    <select
                        value={statusFilter}
                        onChange={e => setStatusFilter(e.target.value)}
                        className="form-control w-auto"
                    >
                        <option value="">Tous les statuts</option>
                        {Object.entries(AgentStatusLabels).map(([key, label]) => (
                            <option key={key} value={key}>{label}</option>
                        ))}
                    </select>
                </div>
            </div>

            {/* Liste */}
            <div className="card p-0 overflow-hidden">
                {isLoading ? (
                    <div className="flex items-center justify-center h-48">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-asecna-600" />
                    </div>
                ) : filtered.length === 0 ? (
                    <div className="text-center py-12 text-gray-400">
                        <Users size={40} className="mx-auto mb-2 opacity-30" />
                        <p>Aucun agent trouvé</p>
                    </div>
                ) : (
                    <table className="table-admin">
                        <thead>
                            <tr>
                                <th>Matricule</th>
                                <th>Nom complet</th>
                                <th>Statut</th>
                                <th>Unité</th>
                                <th>Recrutement</th>
                                <th />
                            </tr>
                        </thead>
                        <tbody>
                            {filtered.map((profile: User) => {
                                const status = profile.status as AgentStatus
                                return (
                                    <tr
                                        key={profile.id}
                                        className="is-linked"
                                        {...clickableRow(
                                            () => navigate(`/agents/${profile.user}`),
                                            `Ouvrir la fiche de ${profile.user_detail?.full_name ?? profile.user_detail?.matricule ?? 'cet agent'}`,
                                        )}
                                    >
                                        <td className="font-mono text-asecna-700 font-medium dark:text-asecna-400">
                                            {profile.user_detail?.matricule ?? `#${profile.user}`}
                                        </td>
                                        <td>
                                            {profile.user_detail
                                                ? `${profile.user_detail.first_name} ${profile.user_detail.last_name}`
                                                : '—'}
                                        </td>
                                        <td>
                                            <span className={`badge ${AgentStatusColors[status] ?? 'bg-gray-100 text-gray-600 dark:bg-white/5'}`}>
                                                {AgentStatusLabels[status] ?? status}
                                            </span>
                                        </td>
                                        <td className="text-gray-500 dark:text-gray-400">
                                            {profile.unit_detail?.code ?? '—'}
                                        </td>
                                        <td className="text-gray-500 dark:text-gray-400">
                                            {profile.hire_date
                                                ? new Date(profile.hire_date).toLocaleDateString('fr-FR')
                                                : '—'}
                                        </td>
                                        <td className="text-gray-400 dark:text-gray-500">
                                            <ChevronRight size={16} />
                                        </td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    )
}
