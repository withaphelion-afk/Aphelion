import { apiFetch } from './auth'

export type StudioStatus = 'proposed' | 'approved' | 'rejected' | 'rendering' | 'review' | 'accepted' | 'failed'

export interface StudioPost {
  id: number
  platform: string
  status: string
  url: string | null
  views: number
  likes: number
  comments: number
}

export interface StudioTopic {
  id: number
  topic: string
  hook: string
  angle: string
  source: string
  score: number | null
  status: StudioStatus
  feedback: string
  attempts: number
  error: string | null
  title: string | null
  caption: string | null
  has_video: boolean
  posts: StudioPost[]
  created_at: string | null
  updated_at: string | null
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await apiFetch(path, init)
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body?.error || `Request failed (${res.status})`)
  return body as T
}

const post = <T>(path: string, body?: unknown) =>
  call<T>(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) })

export const listTopics = () => call<{ topics: StudioTopic[] }>('/api/studio/topics').then((r) => r.topics)
export const addTopic = (topic: string) => post('/api/studio/topics', { topic })
export const approveTopic = (id: number, feedback = '') => post<StudioTopic>(`/api/studio/topics/${id}/approve`, { feedback })
export const rejectTopic = (id: number) => post<StudioTopic>(`/api/studio/topics/${id}/reject`)
export const redoTopic = (id: number, feedback: string) => post<StudioTopic>(`/api/studio/topics/${id}/redo`, { feedback })
export const acceptTopic = (id: number, platforms: string[], caption: string) =>
  post<StudioTopic>(`/api/studio/topics/${id}/accept`, { platforms, caption })
export const refreshMetrics = () => post<{ updated: number }>('/api/studio/metrics/refresh')

/** The video endpoint needs the bearer token, which <video src> cannot send — fetch it as a blob. */
export async function videoUrl(id: number): Promise<string> {
  const res = await apiFetch(`/api/studio/topics/${id}/video`)
  if (!res.ok) throw new Error('Could not load video')
  return URL.createObjectURL(await res.blob())
}
