export interface Project {
  id: number
  name: string
  slug: string
  description?: string
  project_type: string
  server_id?: number
  container_names?: string
  ai_provider?: string
  monthly_co2: number
  trend_pct: number
  unread_alerts: number
  created_at: string
}

export interface Server {
  id: number
  nickname: string
  ssh_host: string
  ssh_port: number
  ssh_username: string
  instance_type: string
  cloud_region: string
  cloud_provider: string
  created_at: string
  last_polled_at?: string
}

export interface Alert {
  id: number
  project_id: number
  alert_type: string
  message: string
  severity: 'info' | 'warning' | 'critical'
  is_read: boolean
  triggered_at: string
  created_at?: string
}

export interface MonthlySummary {
  total_co2: number
  infrastructure_co2: number
  ai_co2: number
  developer_co2: number
  trend_pct: number
  trees_needed: number
  car_km_equivalent: number
}

export interface CategoryBreakdown {
  category: string
  co2: number
  percentage: number
}

export interface MonthlyTrend {
  month: string
  infrastructure: number
  ai: number
  developer: number
  total: number
}

export interface TopEmissionDay {
  date: string
  co2: number
}

export interface AIModelBreakdown {
  model: string
  co2: number
  input_tokens: number
  output_tokens: number
}

export interface DashboardData {
  monthly_summary: MonthlySummary
  category_breakdown: CategoryBreakdown[]
  monthly_trend: MonthlyTrend[]
  top_emission_days: TopEmissionDay[]
  ai_model_breakdown: AIModelBreakdown[]
  recent_alerts: Alert[]
}

// ── Onboarding ────────────────────────────────────────────────────────────────

export interface OnboardServerConfig {
  nickname: string
  ssh_host: string
  ssh_port: number
  ssh_username: string
  ssh_private_key?: string
  instance_type: string
  cloud_region: string
  cloud_provider: string
  container_names?: string
}

export interface ProjectOnboardPayload {
  name: string
  description?: string
  project_type: string
  server?: OnboardServerConfig
  ai_provider?: string
  ai_api_key?: string
  pull_last_30_days?: boolean
}
