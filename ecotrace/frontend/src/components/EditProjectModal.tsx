import { useState, useEffect } from 'react'
import { X, Eye, EyeOff, Save, Server, ChevronDown, ChevronUp, Info } from 'lucide-react'
import { clsx } from 'clsx'
import { updateProject, getServer, updateServer } from '@/lib/api'
import type { Project, Server as ServerType } from '@/lib/types'
import {
  AI_PROVIDERS,
  PROJECT_TYPES,
  CLOUD_PROVIDERS,
  REGIONS_BY_PROVIDER,
  INSTANCE_TYPES,
} from '@/lib/constants'

interface Props {
  project: Project
  onClose: () => void
  onSaved: (updated: Project) => void
}

function Field({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <label className="block text-sm font-medium text-gray-300">{label}</label>
      {children}
      {hint && <p className="text-xs text-gray-500 mt-1">{hint}</p>}
    </div>
  )
}

const INPUT = 'w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-brand-500'
const SELECT = 'w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-brand-500'

export default function EditProjectModal({ project, onClose, onSaved }: Props) {
  // Project fields
  const [name, setName] = useState(project.name)
  const [description, setDescription] = useState(project.description ?? '')
  const [projectType, setProjectType] = useState(project.project_type)
  const [aiProvider, setAiProvider] = useState(project.ai_provider ?? 'none')
  const [aiApiKey, setAiApiKey] = useState('')
  const [containerNames, setContainerNames] = useState(project.container_names ?? '')
  const [showKey, setShowKey] = useState(false)

  // Server fields
  const [server, setServer] = useState<ServerType | null>(null)
  const [serverOpen, setServerOpen] = useState(false)
  const [sshHost, setSshHost] = useState('')
  const [sshPort, setSshPort] = useState('22')
  const [sshUsername, setSshUsername] = useState('ubuntu')
  const [sshKey, setSshKey] = useState('')
  const [showSshKey, setShowSshKey] = useState(false)
  const [cloudProvider, setCloudProvider] = useState('AWS')
  const [cloudRegion, setCloudRegion] = useState('ap-south-1')
  const [instanceType, setInstanceType] = useState('t3.large')
  const [nickname, setNickname] = useState('')

  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  // Load linked server details
  useEffect(() => {
    if (project.server_id) {
      getServer(project.server_id).then(s => {
        setServer(s)
        setSshHost(s.ssh_host)
        setSshPort(String(s.ssh_port))
        setSshUsername(s.ssh_username)
        setCloudProvider(s.cloud_provider)
        setCloudRegion(s.cloud_region)
        setInstanceType(s.instance_type)
        setNickname(s.nickname)
      }).catch(() => {})
    }
  }, [project.server_id])

  const regions = REGIONS_BY_PROVIDER[cloudProvider] ?? []

  const handleSave = async () => {
    if (!name.trim()) { setError('Project name is required'); return }
    setSaving(true)
    setError('')
    try {
      // Update project
      const payload: Record<string, unknown> = {
        name: name.trim(),
        description: description.trim() || null,
        project_type: projectType,
        ai_provider: aiProvider,
        container_names: containerNames.trim() || null,
      }
      if (aiApiKey.trim()) payload.ai_api_key = aiApiKey.trim()
      const updated = await updateProject(project.id, payload)

      // Update server if linked
      if (server) {
        await updateServer(server.id, {
          nickname: nickname || server.nickname,
          ssh_host: sshHost,
          ssh_port: Number(sshPort),
          ssh_username: sshUsername,
          instance_type: instanceType,
          cloud_region: cloudRegion,
          cloud_provider: cloudProvider,
          ...(sshKey.trim() ? { ssh_private_key: sshKey.trim() } : {}),
        })
      }

      onSaved(updated)
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to save')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-gray-950 border border-gray-800 rounded-2xl w-full max-w-lg shadow-2xl flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between p-5 border-b border-gray-800 flex-shrink-0">
          <h2 className="text-lg font-semibold text-white">Edit Project</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-white transition-colors">
            <X size={20} />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 space-y-4 overflow-y-auto flex-1">
          {/* Project basics */}
          <Field label="Project Name">
            <input className={INPUT} value={name} onChange={e => setName(e.target.value)} placeholder="My Project" />
          </Field>

          <Field label="Description">
            <textarea
              className={clsx(INPUT, 'resize-none h-16')}
              value={description}
              onChange={e => setDescription(e.target.value)}
              placeholder="What does this project do?"
            />
          </Field>

          <div className="grid grid-cols-2 gap-3">
            <Field label="Project Type">
              <select className={SELECT} value={projectType} onChange={e => setProjectType(e.target.value)}>
                {PROJECT_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </Field>
            <Field label="Container Names" hint="Comma-separated">
              <input
                className={INPUT}
                value={containerNames}
                onChange={e => setContainerNames(e.target.value)}
                placeholder="api,worker,redis"
              />
            </Field>
          </div>

          {/* AI Provider section */}
          <div className="border border-gray-800 rounded-xl p-4 space-y-3">
            <p className="text-xs font-medium text-gray-400 uppercase tracking-wider">AI Usage Tracking</p>
            <Field label="AI Provider">
              <select className={SELECT} value={aiProvider} onChange={e => setAiProvider(e.target.value)}>
                {AI_PROVIDERS.map(p => <option key={p.value} value={p.value}>{p.label}</option>)}
              </select>
            </Field>

            {aiProvider !== 'none' && (
              <>
                <Field
                  label={aiProvider === 'openai' ? 'Admin API Key' : 'API Key'}
                  hint={
                    aiProvider === 'openai'
                      ? 'Requires an Admin key from platform.openai.com/settings/organization/admin-keys — regular sk-proj-... keys cannot access usage data.'
                      : 'Leave blank to keep existing key.'
                  }
                >
                  <div className="relative">
                    <input
                      type={showKey ? 'text' : 'password'}
                      className={clsx(INPUT, 'pr-10')}
                      value={aiApiKey}
                      onChange={e => setAiApiKey(e.target.value)}
                      placeholder={aiProvider === 'openai' ? 'sk-admin-... (Admin key required)' : 'Leave blank to keep existing'}
                      autoComplete="off"
                    />
                    <button type="button" onClick={() => setShowKey(v => !v)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300">
                      {showKey ? <EyeOff size={15} /> : <Eye size={15} />}
                    </button>
                  </div>
                </Field>

                {aiProvider === 'openai' && (
                  <div className="flex gap-2 bg-amber-900/20 border border-amber-800/40 rounded-lg p-3 text-xs text-amber-300">
                    <Info size={13} className="mt-0.5 flex-shrink-0" />
                    <span>
                      Regular project API keys (sk-proj-...) only work for inference, not usage reporting.
                      The usage API requires an <strong>Admin key</strong> which has organization-level access.
                    </span>
                  </div>
                )}
              </>
            )}
          </div>

          {/* Server section — collapsible */}
          {server && (
            <div className="border border-gray-800 rounded-xl overflow-hidden">
              <button
                type="button"
                onClick={() => setServerOpen(v => !v)}
                className="w-full flex items-center justify-between px-4 py-3 text-sm text-gray-300 hover:bg-gray-800/50 transition-colors"
              >
                <div className="flex items-center gap-2">
                  <Server size={15} className="text-blue-400" />
                  <span className="font-medium">Server: {server.nickname}</span>
                  <span className="text-gray-500 text-xs">{server.ssh_host}</span>
                </div>
                {serverOpen ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
              </button>

              {serverOpen && (
                <div className="px-4 pb-4 space-y-3 border-t border-gray-800">
                  <div className="pt-3" />
                  <Field label="Nickname">
                    <input className={INPUT} value={nickname} onChange={e => setNickname(e.target.value)} />
                  </Field>

                  <div className="grid grid-cols-2 gap-3">
                    <Field label="SSH Host">
                      <input className={INPUT} value={sshHost} onChange={e => setSshHost(e.target.value)} placeholder="1.2.3.4" />
                    </Field>
                    <div className="grid grid-cols-2 gap-2">
                      <Field label="Port">
                        <input className={INPUT} value={sshPort} onChange={e => setSshPort(e.target.value)} />
                      </Field>
                      <Field label="Username">
                        <input className={INPUT} value={sshUsername} onChange={e => setSshUsername(e.target.value)} />
                      </Field>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Cloud Provider">
                      <select className={SELECT} value={cloudProvider} onChange={e => { setCloudProvider(e.target.value); setCloudRegion('') }}>
                        {CLOUD_PROVIDERS.map(p => <option key={p} value={p}>{p}</option>)}
                      </select>
                    </Field>
                    <Field label="Region">
                      <select className={SELECT} value={cloudRegion} onChange={e => setCloudRegion(e.target.value)}>
                        {regions.map(r => <option key={r.value} value={r.value}>{r.label}</option>)}
                      </select>
                    </Field>
                  </div>

                  <Field label="Instance Type">
                    <select className={SELECT} value={instanceType} onChange={e => setInstanceType(e.target.value)}>
                      {INSTANCE_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
                    </select>
                  </Field>

                  <Field
                    label="SSH Private Key"
                    hint="Paste a new passphrase-free private key to replace the current one. Leave blank to keep existing."
                  >
                    <div className="relative">
                      <textarea
                        className={clsx(INPUT, 'resize-none h-24 font-mono text-xs pr-10')}
                        value={sshKey}
                        onChange={e => setSshKey(e.target.value)}
                        placeholder="-----BEGIN OPENSSH PRIVATE KEY-----&#10;(leave blank to keep existing key)"
                        style={{ display: showSshKey ? 'block' : 'none' }}
                      />
                      {!showSshKey && (
                        <div className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-500 h-10 flex items-center">
                          {sshKey ? '● Key entered (click eye to view)' : '(click eye to paste new key)'}
                        </div>
                      )}
                      <button type="button" onClick={() => setShowSshKey(v => !v)}
                        className="absolute right-3 top-2.5 text-gray-500 hover:text-gray-300">
                        {showSshKey ? <EyeOff size={15} /> : <Eye size={15} />}
                      </button>
                    </div>
                  </Field>
                </div>
              )}
            </div>
          )}

          {error && (
            <p className="text-sm text-red-400 bg-red-900/20 border border-red-800/50 rounded-lg px-3 py-2">{error}</p>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-5 border-t border-gray-800 flex-shrink-0">
          <button onClick={onClose} className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors">
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className={clsx(
              'flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-medium transition-colors',
              saving ? 'bg-gray-700 text-gray-400 cursor-not-allowed' : 'bg-brand-600 hover:bg-brand-500 text-white',
            )}
          >
            <Save size={15} />
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>
    </div>
  )
}
