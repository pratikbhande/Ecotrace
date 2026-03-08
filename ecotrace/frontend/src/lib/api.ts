import axios from 'axios'
import type { Project, Server, Alert, DashboardData, ProjectOnboardPayload } from './types'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

// Projects
export const getProjects = () => api.get<Project[]>('/projects').then(r => r.data)
export const createProject = (data: { name: string; description?: string }) =>
  api.post<Project>('/projects', data).then(r => r.data)
export const onboardProject = (data: ProjectOnboardPayload) =>
  api.post<Project>('/projects/onboard', data).then(r => r.data)
export const getProject = (id: number) => api.get<Project>(`/projects/${id}`).then(r => r.data)
export const updateProject = (id: number, data: Partial<Project>) =>
  api.put<Project>(`/projects/${id}`, data).then(r => r.data)
export const deleteProject = (id: number) => api.delete(`/projects/${id}`)

// Dashboard
export const getDashboard = (projectId: number, days = 30) =>
  api.get<DashboardData>(`/projects/${projectId}/dashboard`, { params: { days } }).then(r => r.data)

export const refreshProject = (projectId: number) =>
  api.post<{ message: string; docker_records: number; ai_records: number; errors: string[] }>(
    `/projects/${projectId}/refresh`
  ).then(r => r.data)

export const pullAIUsage = (projectId: number, startDate: string, endDate: string) =>
  api.post('/usage/ai/pull', { project_id: projectId, start_date: startDate, end_date: endDate }).then(r => r.data)

// Servers
export const getServers = () => api.get<Server[]>('/servers').then(r => r.data)
export const getServer = (id: number) => api.get<Server>(`/servers/${id}`).then(r => r.data)
export const updateServer = (id: number, data: {
  nickname: string; ssh_host: string; ssh_port: number; ssh_username: string
  instance_type: string; cloud_region: string; cloud_provider: string; ssh_private_key?: string
}) => api.put<Server>(`/servers/${id}`, data).then(r => r.data)

// Alerts
export const getAlerts = (projectId?: number) =>
  api.get<Alert[]>('/alerts', { params: projectId ? { project_id: projectId } : {} }).then(r => r.data)
export const markAlertRead = (id: number) => api.put(`/alerts/${id}/read`)
export const markAllAlertsRead = () => api.put('/alerts/read-all')

// Developer CSV upload (multipart)
export const uploadDeveloperCSV = (projectId: number, file: File) => {
  const form = new FormData()
  form.append('file', file)
  return api.post(`/usage/developer/upload?project_id=${projectId}`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
