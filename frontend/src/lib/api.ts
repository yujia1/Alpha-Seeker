import { toast } from 'vue3-toastify'

// Resolve API base for both Docker (api:8000) and local dev (localhost:8000)
const ENV_BASE = (import.meta.env.VITE_API_URL as string | undefined)
let API_BASE = ENV_BASE || `${window.location.protocol}//${window.location.hostname}:8000`
try {
  const u = new URL(API_BASE)
  // If env points to docker DNS 'api' but we're running outside the docker network, map to current host
  if (u.hostname === 'api' && window.location.hostname !== 'api') {
    u.hostname = window.location.hostname
    if (!u.port) u.port = '8000'
    API_BASE = u.toString()
  }
} catch {
  // keep default
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `HTTP ${res.status}`)
  }
  return (await res.json()) as T
}

export async function apiGet<T>(path: string, params?: Record<string, any>): Promise<T> {
  const url = new URL(path, API_BASE)
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null) url.searchParams.set(k, String(v))
    })
  }
  try {
    const res = await fetch(url.toString(), { method: 'GET' })
    return await handleResponse<T>(res)
  } catch (err: any) {
    toast.error(err.message || 'Request failed')
    throw err
  }
}

export async function apiPost<T>(path: string, body?: any): Promise<T> {
  const url = new URL(path, API_BASE)
  try {
    const res = await fetch(url.toString(), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    })
    return await handleResponse<T>(res)
  } catch (err: any) {
    toast.error(err.message || 'Request failed')
    throw err
  }
}


