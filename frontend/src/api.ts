import type {
  BoxProfile,
  Catalogs,
  EnrichedBox,
  ProxyConfig,
  ProxyTestResult,
  SystemStatus,
} from './types'

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  })
  if (!res.ok) {
    let msg = `HTTP ${res.status}`
    try {
      const body = await res.json()
      if (body?.detail) msg = String(body.detail)
    } catch {
      // ignore
    }
    throw new Error(msg)
  }
  return res.json() as Promise<T>
}

export const api = {
  getSystemStatus: () => req<SystemStatus>('/api/system/status'),
  installKernel: () =>
    req<{ installing: boolean; message: string; error: string }>('/api/system/install-kernel', {
      method: 'POST',
    }),
  getCatalogs: () => req<Catalogs>('/api/catalogs'),
  listBoxes: () => req<EnrichedBox[]>('/api/boxes'),
  createBox: (payload: { name: string; preset_id: string; ephemeral?: boolean }) =>
    req<EnrichedBox>('/api/boxes', { method: 'POST', body: JSON.stringify(payload) }),
  updateBox: (boxId: string, box: Partial<BoxProfile>) =>
    req<EnrichedBox>(`/api/boxes/${boxId}`, { method: 'PUT', body: JSON.stringify(box) }),
  deleteBox: (boxId: string) =>
    req<{ deleted: boolean }>(`/api/boxes/${boxId}`, { method: 'DELETE' }),
  cloneBox: (boxId: string) =>
    req<EnrichedBox>(`/api/boxes/${boxId}/clone`, { method: 'POST' }),
  regenerateSeed: (boxId: string) =>
    req<EnrichedBox>(`/api/boxes/${boxId}/regenerate-seed`, { method: 'POST' }),
  wipeBox: (boxId: string) =>
    req<EnrichedBox>(`/api/boxes/${boxId}/wipe`, { method: 'POST' }),
  launchBox: (boxId: string, minimizeLauncher = false) =>
    req<EnrichedBox>(
      `/api/boxes/${boxId}/launch${minimizeLauncher ? '?minimize_launcher=true' : ''}`,
      { method: 'POST' },
    ),
  stopBox: (boxId: string) =>
    req<EnrichedBox>(`/api/boxes/${boxId}/stop`, { method: 'POST' }),
  burnRelaunch: (boxId: string) =>
    req<EnrichedBox>(`/api/boxes/${boxId}/burn-relaunch`, { method: 'POST' }),
  seedPresets: () =>
    req<{ added_count: number; boxes: EnrichedBox[] }>('/api/boxes/seed-presets', {
      method: 'POST',
    }),
  autoDetectProxy: (proxy?: {
    scheme: string
    host: string
    port: number
    username?: string
    password?: string
  }) =>
    req<{
      detected_local_proxies: Array<{ label: string; scheme: string; host: string; port: number }>
      selected_proxy: { scheme: string; host: string; port: number } | null
      probe: ProxyTestResult
    }>('/api/proxy/auto-detect', {
      method: 'POST',
      body: proxy ? JSON.stringify(proxy) : undefined,
    }),
  autoGenerateBox: (payload: {
    scheme: string
    host: string
    port: number
    username?: string
    password?: string
    target_os: string
    prefer_english: boolean
    ephemeral: boolean
    name?: string
    launch_immediately: boolean
  }) =>
    req<EnrichedBox>('/api/boxes/auto-generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getCompiledConfig: (boxId: string) =>
    req<Record<string, unknown>>(`/api/boxes/${boxId}/compiled-config`),
  testProxy: (proxy: ProxyConfig, boxId?: string) =>
    req<ProxyTestResult>(`/api/proxy/test${boxId ? `?box_id=${encodeURIComponent(boxId)}` : ''}`, {
      method: 'POST',
      body: JSON.stringify({
        scheme: proxy.scheme,
        host: proxy.host,
        port: Number(proxy.port),
        username: proxy.username,
        password: proxy.password,
      }),
    }),
}
