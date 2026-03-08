import { useState, useRef } from 'react'
import { X, ChevronRight, ChevronLeft, Check, Server, Cpu, Code2, FileSpreadsheet, Eye, EyeOff } from 'lucide-react'
import { clsx } from 'clsx'
import { onboardProject, uploadDeveloperCSV } from '@/lib/api'
import type { ProjectOnboardPayload, OnboardServerConfig } from '@/lib/types'
import {
  CLOUD_PROVIDERS,
  REGIONS_BY_PROVIDER,
  INSTANCE_TYPES,
  AI_PROVIDERS,
  PROJECT_TYPES,
} from '@/lib/constants'

interface Props {
  onClose: () => void
  onCreated: () => void
}

const STEPS = [
  { id: 1, label: 'Project Info', icon: Code2 },
  { id: 2, label: 'Server Setup', icon: Server },
  { id: 3, label: 'AI Provider', icon: Cpu },
  { id: 4, label: 'Developer Data', icon: FileSpreadsheet },
]

// ── Form state ────────────────────────────────────────────────────────────────
interface Step1 {
  name: string
  description: string
  project_type: string
}

interface Step2 {
  enabled: boolean
  cloud_provider: string
  cloud_region: string
  instance_type: string
  ssh_host: string
  ssh_port: string
  ssh_username: string
  ssh_private_key: string
  container_names: string
}

interface Step3 {
  ai_provider: string
  ai_api_key: string
  pull_last_30_days: boolean
}

interface Step4 {
  csv_file: File | null
}

// ── Reusable input ─────────────────────────────────────────────────────────────
function Field({
  label,
  required,
  hint,
  children,
}: {
  label: string
  required?: boolean
  hint?: string
  children: React.ReactNode
}) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-300 mb-1">
        {label}
        {required && <span className="text-red-400 ml-0.5">*</span>}
      </label>
      {children}
      {hint && <p className="mt-1 text-xs text-gray-500">{hint}</p>}
    </div>
  )
}

function Input({
  value,
  onChange,
  placeholder,
  type = 'text',
  disabled,
}: {
  value: string
  onChange: (v: string) => void
  placeholder?: string
  type?: string
  disabled?: boolean
}) {
  return (
    <input
      type={type}
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      disabled={disabled}
      className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm
        focus:outline-none focus:border-brand-500 disabled:opacity-40 placeholder-gray-600"
    />
  )
}

function Select({
  value,
  onChange,
  options,
  disabled,
}: {
  value: string
  onChange: (v: string) => void
  options: { label: string; value: string }[]
  disabled?: boolean
}) {
  return (
    <select
      value={value}
      onChange={e => onChange(e.target.value)}
      disabled={disabled}
      className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm
        focus:outline-none focus:border-brand-500 disabled:opacity-40"
    >
      {options.map(o => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  )
}

// ── Main component ─────────────────────────────────────────────────────────────
export default function ProjectOnboardingModal({ onClose, onCreated }: Props) {
  const [step, setStep] = useState(1)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showApiKey, setShowApiKey] = useState(false)
  const csvInputRef = useRef<HTMLInputElement>(null)
  const [createdProjectId, setCreatedProjectId] = useState<number | null>(null)

  const [s1, setS1] = useState<Step1>({ name: '', description: '', project_type: 'fullstack' })
  const [s2, setS2] = useState<Step2>({
    enabled: false,
    cloud_provider: 'AWS',
    cloud_region: 'ap-south-1',
    instance_type: 't3.medium',
    ssh_host: '',
    ssh_port: '22',
    ssh_username: 'ubuntu',
    ssh_private_key: '',
    container_names: '',
  })
  const [s3, setS3] = useState<Step3>({
    ai_provider: 'none',
    ai_api_key: '',
    pull_last_30_days: false,
  })
  const [s4, setS4] = useState<Step4>({ csv_file: null })

  const regionOptions = REGIONS_BY_PROVIDER[s2.cloud_provider] ?? REGIONS_BY_PROVIDER['AWS']

  const canNext = () => {
    if (step === 1) return s1.name.trim().length > 0
    if (step === 2) {
      if (!s2.enabled) return true
      return s2.ssh_host.trim().length > 0
    }
    return true
  }

  const handleCreateProject = async (): Promise<number> => {
    const serverConfig: OnboardServerConfig | undefined = s2.enabled
      ? {
          nickname: `${s2.cloud_provider} ${s2.cloud_region}`,
          ssh_host: s2.ssh_host,
          ssh_port: parseInt(s2.ssh_port) || 22,
          ssh_username: s2.ssh_username || 'ubuntu',
          ssh_private_key: s2.ssh_private_key || undefined,
          instance_type: s2.instance_type,
          cloud_region: s2.cloud_region,
          cloud_provider: s2.cloud_provider,
          container_names: s2.container_names || undefined,
        }
      : undefined

    const payload: ProjectOnboardPayload = {
      name: s1.name.trim(),
      description: s1.description.trim() || undefined,
      project_type: s1.project_type,
      server: serverConfig,
      ai_provider: s3.ai_provider,
      ai_api_key: s3.ai_api_key.trim() || undefined,
      pull_last_30_days: s3.pull_last_30_days,
    }

    const project = await onboardProject(payload)
    return project.id
  }

  const handleNext = async () => {
    setError(null)
    if (step < 4) {
      setStep(s => s + 1)
      return
    }

    // Step 4 = final submit
    setSubmitting(true)
    try {
      const projectId = await handleCreateProject()
      setCreatedProjectId(projectId)

      // Upload CSV if provided
      if (s4.csv_file) {
        try {
          await uploadDeveloperCSV(projectId, s4.csv_file)
        } catch {
          // Non-blocking: project created, CSV failed
        }
      }

      onCreated()
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        (err instanceof Error ? err.message : 'Something went wrong')
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 border border-gray-700 rounded-2xl w-full max-w-2xl shadow-2xl flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-800">
          <h2 className="text-lg font-semibold text-white">Add New Project</h2>
          <button onClick={onClose} className="p-1.5 text-gray-500 hover:text-white rounded-lg hover:bg-gray-800 transition-colors">
            <X size={18} />
          </button>
        </div>

        {/* Step indicators */}
        <div className="flex items-center gap-1 px-6 py-4 border-b border-gray-800">
          {STEPS.map((s, i) => {
            const Icon = s.icon
            const done = step > s.id
            const active = step === s.id
            return (
              <div key={s.id} className="flex items-center flex-1">
                <div className={clsx(
                  'flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium transition-all',
                  active ? 'bg-brand-900/50 text-brand-400' :
                  done ? 'text-brand-600' : 'text-gray-600',
                )}>
                  <div className={clsx(
                    'w-6 h-6 rounded-full flex items-center justify-center text-xs flex-shrink-0',
                    active ? 'bg-brand-600 text-white' :
                    done ? 'bg-brand-800 text-brand-400' : 'bg-gray-800 text-gray-500',
                  )}>
                    {done ? <Check size={12} /> : <Icon size={12} />}
                  </div>
                  <span className="hidden sm:block">{s.label}</span>
                </div>
                {i < STEPS.length - 1 && (
                  <div className={clsx('flex-1 h-px mx-1', done ? 'bg-brand-800' : 'bg-gray-800')} />
                )}
              </div>
            )
          })}
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-6 py-5 space-y-4">
          {/* ── Step 1: Project Info ── */}
          {step === 1 && (
            <>
              <p className="text-sm text-gray-400">Tell us about your project so we can start tracking its carbon footprint.</p>
              <Field label="Project Name" required>
                <Input value={s1.name} onChange={v => setS1(p => ({ ...p, name: v }))} placeholder="My Awesome App" />
              </Field>
              <Field label="Description" hint="What does this project do?">
                <textarea
                  value={s1.description}
                  onChange={e => setS1(p => ({ ...p, description: e.target.value }))}
                  placeholder="AI-powered customer support platform..."
                  rows={3}
                  className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm
                    focus:outline-none focus:border-brand-500 resize-none placeholder-gray-600"
                />
              </Field>
              <Field label="Project Type">
                <Select
                  value={s1.project_type}
                  onChange={v => setS1(p => ({ ...p, project_type: v }))}
                  options={PROJECT_TYPES}
                />
              </Field>
            </>
          )}

          {/* ── Step 2: Server Setup ── */}
          {step === 2 && (
            <>
              <p className="text-sm text-gray-400">Connect your server to automatically collect infrastructure metrics and calculate real CO₂ from your Docker containers.</p>

              <div
                onClick={() => setS2(p => ({ ...p, enabled: !p.enabled }))}
                className={clsx(
                  'flex items-center gap-3 p-4 rounded-xl border-2 cursor-pointer transition-all',
                  s2.enabled ? 'border-brand-600 bg-brand-900/20' : 'border-gray-700 hover:border-gray-600',
                )}
              >
                <div className={clsx(
                  'w-5 h-5 rounded border-2 flex items-center justify-center flex-shrink-0 transition-all',
                  s2.enabled ? 'bg-brand-600 border-brand-600' : 'border-gray-600',
                )}>
                  {s2.enabled && <Check size={12} className="text-white" />}
                </div>
                <div>
                  <p className="text-white font-medium text-sm">Enable infrastructure monitoring</p>
                  <p className="text-gray-500 text-xs">Connect via SSH to collect Docker stats every 6 hours</p>
                </div>
              </div>

              {s2.enabled && (
                <div className="space-y-4 pt-1">
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Cloud Provider">
                      <Select
                        value={s2.cloud_provider}
                        onChange={v => setS2(p => ({ ...p, cloud_provider: v, cloud_region: REGIONS_BY_PROVIDER[v]?.[0]?.value ?? '' }))}
                        options={CLOUD_PROVIDERS.map(c => ({ label: c, value: c }))}
                      />
                    </Field>
                    <Field label="Region">
                      <Select
                        value={s2.cloud_region}
                        onChange={v => setS2(p => ({ ...p, cloud_region: v }))}
                        options={regionOptions}
                      />
                    </Field>
                  </div>

                  <Field label="Instance Type" hint="Used to calculate exact power draw (TDP)">
                    <Select
                      value={s2.instance_type}
                      onChange={v => setS2(p => ({ ...p, instance_type: v }))}
                      options={INSTANCE_TYPES}
                    />
                  </Field>

                  <div className="grid grid-cols-3 gap-3">
                    <div className="col-span-2">
                      <Field label="SSH Host" required>
                        <Input
                          value={s2.ssh_host}
                          onChange={v => setS2(p => ({ ...p, ssh_host: v }))}
                          placeholder="ec2-xx.compute.amazonaws.com"
                        />
                      </Field>
                    </div>
                    <Field label="Port">
                      <Input value={s2.ssh_port} onChange={v => setS2(p => ({ ...p, ssh_port: v }))} placeholder="22" />
                    </Field>
                  </div>

                  <Field label="SSH Username">
                    <Input value={s2.ssh_username} onChange={v => setS2(p => ({ ...p, ssh_username: v }))} placeholder="ubuntu" />
                  </Field>

                  <Field label="Container Names" hint="Comma-separated list. Leave empty to monitor all containers.">
                    <Input
                      value={s2.container_names}
                      onChange={v => setS2(p => ({ ...p, container_names: v }))}
                      placeholder="api, frontend, redis"
                    />
                  </Field>

                  <Field label="SSH Private Key" hint="Paste your PEM key here. Stored encrypted.">
                    <textarea
                      value={s2.ssh_private_key}
                      onChange={e => setS2(p => ({ ...p, ssh_private_key: e.target.value }))}
                      placeholder="-----BEGIN RSA PRIVATE KEY-----&#10;..."
                      rows={4}
                      className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs
                        font-mono focus:outline-none focus:border-brand-500 resize-none placeholder-gray-600"
                    />
                  </Field>
                </div>
              )}

              {!s2.enabled && (
                <p className="text-xs text-gray-600 text-center py-4">
                  You can add server details later from the Servers page.
                </p>
              )}
            </>
          )}

          {/* ── Step 3: AI Provider ── */}
          {step === 3 && (
            <>
              <p className="text-sm text-gray-400">Connect your AI provider to track token usage and calculate real AI-related CO₂ emissions.</p>

              <Field label="AI Provider">
                <Select
                  value={s3.ai_provider}
                  onChange={v => setS3(p => ({ ...p, ai_provider: v, ai_api_key: '' }))}
                  options={AI_PROVIDERS}
                />
              </Field>

              {s3.ai_provider !== 'none' && (
                <>
                  <Field
                    label={
                      s3.ai_provider === 'openai' ? 'OpenAI API Key' :
                      s3.ai_provider === 'anthropic' ? 'Anthropic API Key' :
                      'Gemini API Key'
                    }
                    hint="Optional — used to pull real usage data. Stored encrypted."
                  >
                    <div className="relative">
                      <Input
                        value={s3.ai_api_key}
                        onChange={v => setS3(p => ({ ...p, ai_api_key: v }))}
                        type={showApiKey ? 'text' : 'password'}
                        placeholder={
                          s3.ai_provider === 'openai' ? 'sk-...' :
                          s3.ai_provider === 'anthropic' ? 'sk-ant-...' : 'AIza...'
                        }
                      />
                      <button
                        type="button"
                        onClick={() => setShowApiKey(v => !v)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
                      >
                        {showApiKey ? <EyeOff size={15} /> : <Eye size={15} />}
                      </button>
                    </div>
                  </Field>

                  {s3.ai_api_key.trim() && (
                    <div
                      onClick={() => setS3(p => ({ ...p, pull_last_30_days: !p.pull_last_30_days }))}
                      className={clsx(
                        'flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-all',
                        s3.pull_last_30_days ? 'border-brand-600 bg-brand-900/20' : 'border-gray-700 hover:border-gray-600',
                      )}
                    >
                      <div className={clsx(
                        'w-5 h-5 rounded border-2 flex items-center justify-center flex-shrink-0 transition-all',
                        s3.pull_last_30_days ? 'bg-brand-600 border-brand-600' : 'border-gray-600',
                      )}>
                        {s3.pull_last_30_days && <Check size={12} className="text-white" />}
                      </div>
                      <div>
                        <p className="text-white text-sm">Backfill last 30 days of usage</p>
                        <p className="text-gray-500 text-xs">Pull historical token data immediately after project creation</p>
                      </div>
                    </div>
                  )}
                </>
              )}

              {s3.ai_provider === 'none' && (
                <p className="text-xs text-gray-600 text-center py-4">
                  You can configure AI provider later from project settings.
                </p>
              )}
            </>
          )}

          {/* ── Step 4: Developer Data ── */}
          {step === 4 && (
            <>
              <p className="text-sm text-gray-400">
                Upload a CSV with your team's hours to calculate developer device CO₂. This step is optional — you can upload data anytime later.
              </p>

              <div
                onClick={() => csvInputRef.current?.click()}
                className={clsx(
                  'border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors',
                  s4.csv_file ? 'border-brand-600 bg-brand-900/10' : 'border-gray-700 hover:border-gray-600',
                )}
              >
                <FileSpreadsheet size={28} className={clsx('mx-auto mb-3', s4.csv_file ? 'text-brand-400' : 'text-gray-600')} />
                {s4.csv_file ? (
                  <>
                    <p className="text-brand-400 font-medium text-sm">{s4.csv_file.name}</p>
                    <p className="text-gray-500 text-xs mt-1">{(s4.csv_file.size / 1024).toFixed(1)} KB · Click to change</p>
                  </>
                ) : (
                  <>
                    <p className="text-gray-400 text-sm font-medium">Click to upload CSV</p>
                    <p className="text-gray-600 text-xs mt-1">or drag and drop</p>
                  </>
                )}
                <input
                  ref={csvInputRef}
                  type="file"
                  accept=".csv"
                  className="hidden"
                  onChange={e => setS4({ csv_file: e.target.files?.[0] ?? null })}
                />
              </div>

              <div className="bg-gray-800/60 rounded-xl p-4 text-xs text-gray-400 space-y-1">
                <p className="font-medium text-gray-300 mb-2">Expected CSV columns:</p>
                <div className="grid grid-cols-2 gap-x-4 gap-y-1">
                  {[
                    ['name', 'Employee full name'],
                    ['role', 'Job title (optional)'],
                    ['location', 'Country (for grid intensity)'],
                    ['device_type', 'MacBook Pro / Windows Laptop...'],
                    ['hours', 'Hours worked this month'],
                    ['month_year', 'e.g. 2026-03 (optional)'],
                  ].map(([col, desc]) => (
                    <div key={col}>
                      <code className="text-brand-400">{col}</code>
                      <span className="text-gray-500"> — {desc}</span>
                    </div>
                  ))}
                </div>
              </div>

              {!s4.csv_file && (
                <p className="text-xs text-gray-600 text-center">Skip this step — you can upload CSV later from the project dashboard.</p>
              )}
            </>
          )}

          {error && (
            <div className="bg-red-500/10 border border-red-500/30 rounded-lg px-4 py-3 text-sm text-red-400">
              {error}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-4 border-t border-gray-800">
          <button
            onClick={() => step === 1 ? onClose() : setStep(s => s - 1)}
            className="flex items-center gap-1.5 px-4 py-2 text-sm text-gray-400 hover:text-white rounded-lg hover:bg-gray-800 transition-colors"
          >
            <ChevronLeft size={16} />
            {step === 1 ? 'Cancel' : 'Back'}
          </button>

          <div className="flex items-center gap-3">
            {step < 4 && (
              <button
                onClick={() => setStep(4)}
                className="text-xs text-gray-600 hover:text-gray-400 transition-colors"
              >
                Skip to finish
              </button>
            )}
            <button
              onClick={handleNext}
              disabled={!canNext() || submitting}
              className="flex items-center gap-1.5 px-5 py-2 bg-brand-600 hover:bg-brand-500
                disabled:opacity-40 text-white text-sm font-medium rounded-lg transition-colors"
            >
              {submitting ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Creating...
                </>
              ) : step === 4 ? (
                <>
                  <Check size={16} /> Create Project
                </>
              ) : (
                <>
                  Next <ChevronRight size={16} />
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
