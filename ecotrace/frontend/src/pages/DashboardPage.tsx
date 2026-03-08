import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { Wind, Cpu, Code2, TrendingUp, TrendingDown, Trees, Car, RefreshCw, Pencil } from 'lucide-react'
import { useApi } from '@/hooks/useApi'
import { getDashboard, getProject, refreshProject } from '@/lib/api'
import Header from '@/components/Header'
import CategoryPieChart from '@/components/charts/CategoryPieChart'
import MonthlyTrendChart from '@/components/charts/MonthlyTrendChart'
import TopEmissionDaysChart from '@/components/charts/TopEmissionDaysChart'
import AIModelChart from '@/components/charts/AIModelChart'
import ChatWidget from '@/components/ChatWidget'
import EditProjectModal from '@/components/EditProjectModal'
import { clsx } from 'clsx'
import type { Project } from '@/lib/types'

const TIME_RANGES = [
  { label: '7D', days: 7 },
  { label: '30D', days: 30 },
  { label: '90D', days: 90 },
  { label: '6M', days: 180 },
]

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <h3 className="text-sm font-medium text-gray-400 mb-4">{title}</h3>
      {children}
    </div>
  )
}

export default function DashboardPage() {
  const { id } = useParams<{ id: string }>()
  const projectId = Number(id)

  const [days, setDays] = useState(30)
  const [editProject, setEditProject] = useState<Project | null>(null)
  const [refreshing, setRefreshing] = useState(false)
  const [refreshMsg, setRefreshMsg] = useState('')

  const { data: project, refetch: refetchProject } = useApi(() => getProject(projectId), [projectId])
  const { data: dashboard, loading, error, refetch: refetchDashboard } = useApi(
    () => getDashboard(projectId, days),
    [projectId, days],
  )

  const summary = dashboard?.monthly_summary

  const handleRefresh = async () => {
    setRefreshing(true)
    setRefreshMsg('')
    try {
      const result = await refreshProject(projectId)
      setRefreshMsg(result.message)
      refetchDashboard()
      refetchProject()
    } catch {
      setRefreshMsg('Refresh failed')
    } finally {
      setRefreshing(false)
      setTimeout(() => setRefreshMsg(''), 4000)
    }
  }

  const trendLabel = days <= 14 ? 'Daily Trend' : 'Monthly Trend'

  return (
    <div className="flex flex-col h-full">
      <Header title={project?.name ?? 'Dashboard'} alertCount={project?.unread_alerts} />
      <div className="p-6 space-y-6">

        {/* Top toolbar: time range + refresh + edit */}
        <div className="flex items-center justify-between flex-wrap gap-3">
          {/* Time range selector */}
          <div className="flex items-center gap-1 bg-gray-900 border border-gray-800 rounded-lg p-1">
            {TIME_RANGES.map(r => (
              <button
                key={r.days}
                onClick={() => setDays(r.days)}
                className={clsx(
                  'px-3 py-1 rounded-md text-sm font-medium transition-colors',
                  days === r.days
                    ? 'bg-brand-600 text-white'
                    : 'text-gray-400 hover:text-white',
                )}
              >
                {r.label}
              </button>
            ))}
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-2">
            {refreshMsg && (
              <span className="text-xs text-brand-400 bg-brand-900/20 px-3 py-1 rounded-lg border border-brand-800/40">
                {refreshMsg}
              </span>
            )}
            <button
              onClick={handleRefresh}
              disabled={refreshing}
              className={clsx(
                'flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors',
                refreshing
                  ? 'border-gray-700 text-gray-500 cursor-not-allowed'
                  : 'border-gray-700 text-gray-300 hover:border-brand-600 hover:text-brand-400',
              )}
            >
              <RefreshCw size={14} className={refreshing ? 'animate-spin' : ''} />
              {refreshing ? 'Refreshing...' : 'Refresh Data'}
            </button>
            {project && (
              <button
                onClick={() => setEditProject(project)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium border border-gray-700 text-gray-300 hover:border-brand-600 hover:text-brand-400 transition-colors"
              >
                <Pencil size={14} />
                Edit Project
              </button>
            )}
          </div>
        </div>

        {loading && (
          <div className="flex items-center gap-3 text-gray-400">
            <div className="w-4 h-4 border-2 border-gray-600 border-t-brand-500 rounded-full animate-spin" />
            Loading dashboard...
          </div>
        )}
        {error && <p className="text-red-400">{error}</p>}

        {summary && (
          <>
            {/* CO2 summary cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4" data-testid="summary-cards">
              {[
                { label: 'Total CO₂', value: summary.total_co2, icon: Wind, color: 'text-brand-400', bg: 'bg-brand-900/20' },
                { label: 'Infrastructure', value: summary.infrastructure_co2, icon: Cpu, color: 'text-blue-400', bg: 'bg-blue-900/20' },
                { label: 'AI Usage', value: summary.ai_co2, icon: Cpu, color: 'text-purple-400', bg: 'bg-purple-900/20' },
                { label: 'Developer', value: summary.developer_co2, icon: Code2, color: 'text-amber-400', bg: 'bg-amber-900/20' },
              ].map(({ label, value, icon: Icon, color, bg }) => (
                <div key={label} className={clsx('rounded-xl p-4 border border-gray-800', bg)}>
                  <div className={clsx('mb-2', color)}>
                    <Icon size={20} />
                  </div>
                  <p className="text-2xl font-bold text-white">{value.toFixed(3)}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{label} · kg CO₂</p>
                </div>
              ))}
            </div>

            {/* Trend + equivalencies */}
            <div className="flex flex-wrap items-center gap-4 text-sm">
              <div className={clsx(
                'flex items-center gap-1.5 font-medium',
                summary.trend_pct > 0 ? 'text-red-400' : 'text-brand-400',
              )}>
                {summary.trend_pct > 0 ? <TrendingUp size={15} /> : <TrendingDown size={15} />}
                {Math.abs(summary.trend_pct).toFixed(1)}% vs previous period
              </div>
              <div className="flex items-center gap-1.5 text-green-400">
                <Trees size={15} />
                <span>{summary.trees_needed.toFixed(1)} trees needed to offset</span>
              </div>
              <div className="flex items-center gap-1.5 text-orange-400">
                <Car size={15} />
                <span>{summary.car_km_equivalent.toFixed(0)} km by car equivalent</span>
              </div>
            </div>
          </>
        )}

        {/* No data state */}
        {dashboard && summary && summary.total_co2 === 0 && (
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-8 text-center">
            <Wind size={36} className="text-gray-700 mx-auto mb-3" />
            <p className="text-gray-400 font-medium mb-1">No emissions data for this period</p>
            <p className="text-gray-600 text-sm">
              Click "Refresh Data" to fetch the latest metrics, or try a wider time range.
            </p>
          </div>
        )}

        {dashboard && summary && summary.total_co2 > 0 && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Card title="Category Breakdown">
              <CategoryPieChart data={dashboard.category_breakdown} />
            </Card>
            <Card title={trendLabel}>
              <MonthlyTrendChart data={dashboard.monthly_trend} />
            </Card>
            {dashboard.top_emission_days.length > 0 && (
              <Card title="Top Emission Days">
                <TopEmissionDaysChart data={dashboard.top_emission_days} />
              </Card>
            )}
            {dashboard.ai_model_breakdown.length > 0 && (
              <Card title="AI Model Breakdown">
                <AIModelChart data={dashboard.ai_model_breakdown} />
              </Card>
            )}
          </div>
        )}

        {dashboard?.recent_alerts && dashboard.recent_alerts.length > 0 && (
          <Card title="Recent Alerts">
            <div className="space-y-2">
              {dashboard.recent_alerts.slice(0, 5).map(alert => (
                <div
                  key={alert.id}
                  className="flex items-start gap-3 p-3 bg-gray-800 rounded-lg text-sm"
                >
                  <span className={clsx(
                    'w-2 h-2 mt-1.5 rounded-full flex-shrink-0',
                    alert.severity === 'critical' ? 'bg-red-500' :
                    alert.severity === 'warning' ? 'bg-amber-500' : 'bg-gray-500',
                  )} />
                  <p className="text-gray-300">{alert.message}</p>
                </div>
              ))}
            </div>
          </Card>
        )}
      </div>

      <ChatWidget projectId={projectId} />

      {editProject && (
        <EditProjectModal
          project={editProject}
          onClose={() => setEditProject(null)}
          onSaved={(updated) => {
            setEditProject(null)
            refetchProject()
            refetchDashboard()
            // If ai_provider was changed, trigger refresh to pull new data
            if (updated.ai_provider !== project?.ai_provider) {
              handleRefresh()
            }
          }}
        />
      )}
    </div>
  )
}
