import type { PortInfo, RouteRequest, RouteResponse } from './types'

const API_BASE = ''

export async function fetchPorts(params?: { country?: string; q?: string }): Promise<PortInfo[]> {
  const search = new URLSearchParams()
  if (params?.country) search.set('country', params.country)
  if (params?.q) search.set('q', params.q)
  const qs = search.toString()
  const res = await fetch(`${API_BASE}/api/ports${qs ? `?${qs}` : ''}`)
  if (!res.ok) throw new Error('항구 목록을 불러올 수 없습니다')
  return res.json()
}

export async function planRoute(request: RouteRequest): Promise<RouteResponse> {
  const res = await fetch(`${API_BASE}/api/routes/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || '경로 조사 실패')
  }
  return res.json()
}

export const COUNTRY_LABELS: Record<string, string> = {
  US: '미국',
  CA: '캐나다',
  MX: '멕시코',
}
