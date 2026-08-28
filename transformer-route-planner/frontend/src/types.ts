export interface PortInfo {
  id: string
  name: string
  name_ko: string
  lat: number
  lon: number
  country: string
  state?: string | null
  gross_tons?: number | null
}

export interface RouteRequest {
  port: { lat: number; lon: number; name?: string }
  destination: { lat: number; lon: number; name?: string }
  cargo: {
    weight_kg: number
    width_m: number
    length_m: number
    height_m: number
  }
  mode: 'road' | 'rail' | 'both'
  max_iterations?: number
}

export interface Obstacle {
  type: string
  name: string
  lat: number
  lon: number
  reason: string
  limit_value?: number | null
  required_value?: number | null
  source: string
  passed: boolean
}

export interface RouteSegment {
  mode: string
  geometry: [number, number][]
  distance_m: number
  duration_s?: number | null
  role?: string | null
}

export interface RouteResult {
  feasible: boolean
  mode: string
  segments: RouteSegment[]
  obstacles_checked: Obstacle[]
  blocked_obstacles: Obstacle[]
  iterations: number
  total_distance_m: number
  message: string
  metadata?: Record<string, unknown>
}

export interface RouteResponse {
  road: RouteResult | null
  rail: RouteResult | null
  data_sources: string[]
  strategy?: string | null
}
