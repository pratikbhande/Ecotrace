import { Server } from 'lucide-react'
import { useApi } from '@/hooks/useApi'
import { getServers } from '@/lib/api'
import Header from '@/components/Header'

export default function ServersPage() {
  const { data: servers, loading, error } = useApi(getServers)

  return (
    <div className="flex flex-col h-full">
      <Header title="Servers" />
      <div className="p-6">
        <div className="flex items-center justify-between mb-6">
          <p className="text-gray-400 text-sm">{servers?.length ?? 0} servers registered</p>
          <p className="text-xs text-gray-600">Add servers during project onboarding</p>
        </div>

        {loading && <p className="text-gray-400">Loading servers...</p>}
        {error && <p className="text-red-400">{error}</p>}

        <div className="space-y-3">
          {servers?.map(server => (
            <div key={server.id} className="bg-gray-900 border border-gray-800 rounded-xl p-4 flex items-center gap-4">
              <div className="p-2.5 bg-gray-800 rounded-lg">
                <Server size={18} className="text-brand-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-white">{server.nickname}</p>
                <p className="text-xs text-gray-500">{server.ssh_host} · {server.cloud_provider} · {server.cloud_region}</p>
              </div>
              <div className="text-right">
                <span className="text-xs text-gray-400 bg-gray-800 px-2 py-1 rounded">{server.instance_type}</span>
                {server.last_polled_at && (
                  <p className="text-xs text-gray-600 mt-1">
                    Last polled {new Date(server.last_polled_at).toLocaleDateString()}
                  </p>
                )}
              </div>
            </div>
          ))}
          {servers?.length === 0 && !loading && (
            <div className="text-center py-16">
              <Server size={36} className="text-gray-700 mx-auto mb-3" />
              <p className="text-gray-500 font-medium">No servers yet</p>
              <p className="text-gray-600 text-sm mt-1">Add a server when creating a new project via the onboarding wizard.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
