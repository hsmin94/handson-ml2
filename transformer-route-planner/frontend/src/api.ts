import type { PortInfo, RouteRequest, RouteResponse } from './types'

const API_BASE = ''

export async function fetchPorts(): Promise<PortInfo[]> {
  const res = await fetch(`${API_BASE}/api/ports`)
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
