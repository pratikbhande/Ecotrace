import { CheckCheck, Bell } from 'lucide-react'
import { useApi } from '@/hooks/useApi'
import { getAlerts, markAlertRead, markAllAlertsRead } from '@/lib/api'
import Header from '@/components/Header'
import { clsx } from 'clsx'

const severityColors: Record<string, string> = {
  critical: 'bg-red-500/10 text-red-400 border-red-500/20',
  warning: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
  info: 'bg-gray-500/10 text-gray-400 border-gray-500/20',
}

export default function AlertsPage() {
  const { data: alerts, loading, error, refetch } = useApi(getAlerts)

  const unreadCount = alerts?.filter(a => !a.is_read).length ?? 0

  const handleMarkRead = async (id: number) => {
    await markAlertRead(id)
    refetch()
  }

  const handleMarkAll = async () => {
    await markAllAlertsRead()
    refetch()
  }

  return (
    <div className="flex flex-col h-full">
      <Header title="Alerts" alertCount={unreadCount} />
      <div className="p-6">
        <div className="flex items-center justify-between mb-6">
          <p className="text-gray-400 text-sm">
            {unreadCount} unread · {alerts?.length ?? 0} total
          </p>
          {unreadCount > 0 && (
            <button
              onClick={handleMarkAll}
              className="flex items-center gap-2 text-sm text-brand-400 hover:text-brand-300 transition-colors"
            >
              <CheckCheck size={16} /> Mark all read
            </button>
          )}
        </div>

        {loading && <p className="text-gray-400">Loading alerts...</p>}
        {error && <p className="text-red-400">{error}</p>}

        <div className="space-y-2">
          {alerts?.map(alert => (
            <div
              key={alert.id}
              className={clsx(
                'flex items-start gap-4 p-4 rounded-xl border transition-opacity',
                alert.is_read ? 'opacity-50 bg-gray-900/50 border-gray-800' : 'bg-gray-900 border-gray-700',
              )}
              data-testid="alert-row"
            >
              <div className="mt-0.5">
                <Bell size={16} className={
                  alert.severity === 'critical' ? 'text-red-400' :
                  alert.severity === 'warning' ? 'text-amber-400' : 'text-gray-400'
                } />
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className={clsx(
                    'text-xs font-medium px-2 py-0.5 rounded-full border',
                    severityColors[alert.severity] ?? severityColors.info,
                  )}>
                    {alert.severity}
                  </span>
                  <span className="text-xs text-gray-600">
                    {new Date(alert.triggered_at ?? alert.created_at ?? '').toLocaleString()}
                  </span>
                </div>
                <p className="text-sm text-gray-300">{alert.message}</p>
              </div>
              {!alert.is_read && (
                <button
                  onClick={() => handleMarkRead(alert.id)}
                  className="text-xs text-gray-500 hover:text-brand-400 whitespace-nowrap transition-colors"
                >
                  Mark read
                </button>
              )}
            </div>
          ))}
          {alerts?.length === 0 && !loading && (
            <p className="text-gray-500 text-center py-12">No alerts. All clear!</p>
          )}
        </div>
      </div>
    </div>
  )
}
