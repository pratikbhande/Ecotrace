import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, Trash2, TrendingUp, TrendingDown, Leaf, Bell, Pencil } from 'lucide-react'
import { useApi } from '@/hooks/useApi'
import { getProjects, deleteProject } from '@/lib/api'
import Header from '@/components/Header'
import ProjectOnboardingModal from '@/components/ProjectOnboardingModal'
import EditProjectModal from '@/components/EditProjectModal'
import { clsx } from 'clsx'
import type { Project } from '@/lib/types'

export default function ProjectsPage() {
  const navigate = useNavigate()
  const { data: projects, loading, error, refetch } = useApi(getProjects)
  const [showModal, setShowModal] = useState(false)
  const [editingProject, setEditingProject] = useState<Project | null>(null)

  const totalAlerts = projects?.reduce((s, p) => s + p.unread_alerts, 0) ?? 0

  const handleDelete = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation()
    if (!confirm('Delete this project and all its data?')) return
    await deleteProject(id)
    refetch()
  }

  const handleEdit = (project: Project, e: React.MouseEvent) => {
    e.stopPropagation()
    setEditingProject(project)
  }

  return (
    <div className="flex flex-col h-full">
      <Header title="Projects" alertCount={totalAlerts} />
      <div className="p-6">
        <div className="flex items-center justify-between mb-6">
          <p className="text-gray-400 text-sm">{projects?.length ?? 0} projects tracked</p>
          <button
            onClick={() => setShowModal(true)}
            className="flex items-center gap-2 bg-brand-600 hover:bg-brand-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
          >
            <Plus size={16} /> New Project
          </button>
        </div>

        {loading && <p className="text-gray-400">Loading projects...</p>}
        {error && <p className="text-red-400">{error}</p>}

        {projects?.length === 0 && !loading && (
          <div className="flex flex-col items-center justify-center py-24 text-center">
            <Leaf size={48} className="text-gray-700 mb-4" />
            <h3 className="text-lg font-medium text-gray-400 mb-2">No projects yet</h3>
            <p className="text-gray-600 text-sm mb-6 max-w-xs">
              Create your first project to start tracking its carbon footprint in real-time.
            </p>
            <button
              onClick={() => setShowModal(true)}
              className="flex items-center gap-2 bg-brand-600 hover:bg-brand-500 text-white px-5 py-2.5 rounded-lg text-sm font-medium transition-colors"
            >
              <Plus size={16} /> Add Your First Project
            </button>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {projects?.map(project => (
            <div
              key={project.id}
              onClick={() => navigate(`/projects/${project.id}/dashboard`)}
              className="bg-gray-900 border border-gray-800 rounded-xl p-5 cursor-pointer hover:border-brand-700 transition-colors group"
              data-testid="project-card"
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Leaf size={18} className="text-brand-400" />
                  <h3 className="font-semibold text-white group-hover:text-brand-300 transition-colors">
                    {project.name}
                  </h3>
                </div>
                <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-all">
                  <button
                    onClick={e => handleEdit(project, e)}
                    className="p-1 text-gray-500 hover:text-brand-400 transition-colors"
                    title="Edit project"
                  >
                    <Pencil size={14} />
                  </button>
                  <button
                    onClick={e => handleDelete(project.id, e)}
                    className="p-1 text-gray-500 hover:text-red-400 transition-colors"
                    title="Delete project"
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              </div>

              {project.description && (
                <p className="text-gray-400 text-sm mb-4 line-clamp-2">{project.description}</p>
              )}

              <div className="flex items-center gap-2 mb-4">
                {project.ai_provider && project.ai_provider !== 'none' && (
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-purple-900/40 text-purple-400 border border-purple-800/50">
                    {project.ai_provider}
                  </span>
                )}
                {project.server_id && (
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-blue-900/40 text-blue-400 border border-blue-800/50">
                    infra
                  </span>
                )}
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-gray-800 text-gray-500">
                  {project.project_type}
                </span>
              </div>

              <div className="flex items-end justify-between">
                <div>
                  <p className="text-2xl font-bold text-white">
                    {project.monthly_co2.toFixed(2)}
                    <span className="text-sm font-normal text-gray-400 ml-1">kg CO₂</span>
                  </p>
                  <p className="text-xs text-gray-500 mt-0.5">this month</p>
                </div>
                <div className="flex flex-col items-end gap-1">
                  {project.monthly_co2 > 0 && (
                    <div
                      className={clsx(
                        'flex items-center gap-1 text-sm font-medium',
                        project.trend_pct > 0 ? 'text-red-400' : 'text-brand-400',
                      )}
                    >
                      {project.trend_pct > 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                      {Math.abs(project.trend_pct).toFixed(1)}%
                    </div>
                  )}
                  {project.unread_alerts > 0 && (
                    <div className="flex items-center gap-1 text-xs text-amber-400">
                      <Bell size={12} />
                      {project.unread_alerts} alert{project.unread_alerts > 1 ? 's' : ''}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {showModal && (
        <ProjectOnboardingModal
          onClose={() => setShowModal(false)}
          onCreated={() => {
            setShowModal(false)
            refetch()
          }}
        />
      )}

      {editingProject && (
        <EditProjectModal
          project={editingProject}
          onClose={() => setEditingProject(null)}
          onSaved={() => {
            setEditingProject(null)
            refetch()
          }}
        />
      )}
    </div>
  )
}
