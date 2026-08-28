import { useCallback, useEffect, useMemo } from 'react'
import { MapContainer, TileLayer, Polyline, Marker, Popup, CircleMarker, useMap } from 'react-leaflet'
import L from 'leaflet'
import type { Obstacle, RouteResult } from '../types'

import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'

delete (L.Icon.Default.prototype as unknown as { _getIconUrl?: unknown })._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
})

const roadPrimaryColor = '#2563eb'
const roadDrayageColor = '#60a5fa'
const railColor = '#16a34a'
const blockedColor = '#dc2626'
const FIT_PADDING: [number, number] = [48, 48]
const FIT_MAX_ZOOM = 14

type LonLat = [number, number]

function collectRoutePoints(
  port: LonLat,
  destination: LonLat,
  road?: RouteResult | null,
  rail?: RouteResult | null,
): LonLat[] {
  const points: LonLat[] = [
    port,
    destination,
  ]

  for (const result of [road, rail]) {
    result?.segments.forEach((seg) => {
      seg.geometry.forEach(([lon, lat]) => points.push([lon, lat]))
    })
  }

  const railStart = rail?.metadata?.rail_start as { lat: number; lon: number } | undefined
  const railEnd = rail?.metadata?.rail_end as { lat: number; lon: number } | undefined
  if (railStart) points.push([railStart.lon, railStart.lat])
  if (railEnd) points.push([railEnd.lon, railEnd.lat])

  for (const result of [road, rail]) {
    result?.blocked_obstacles.forEach((obs) => points.push([obs.lon, obs.lat]))
  }

  return points
}

function toLatLngBounds(points: LonLat[]): L.LatLngBounds | null {
  if (points.length === 0) return null
  return L.latLngBounds(points.map(([lon, lat]) => [lat, lon] as [number, number]))
}

function fitMapToRoute(map: L.Map, points: LonLat[]) {
  if (points.length === 0) return

  if (points.length === 1) {
    const [lon, lat] = points[0]
    map.setView([lat, lon], 10)
    return
  }

  const bounds = toLatLngBounds(points)
  if (!bounds) return
  map.fitBounds(bounds, { padding: FIT_PADDING, maxZoom: FIT_MAX_ZOOM })
}

function FitBounds({ points }: { points: LonLat[] }) {
  const map = useMap()
  useEffect(() => {
    fitMapToRoute(map, points)
  }, [map, points])
  return null
}

function FitRouteButton({ points }: { points: LonLat[] }) {
  const map = useMap()
  const canFit = points.length > 0

  const handleFit = useCallback(() => {
    fitMapToRoute(map, points)
  }, [map, points])

  return (
    <div className="leaflet-top leaflet-right map-fit-control">
      <div className="leaflet-control">
        <button
          type="button"
          className="map-fit-btn"
          onClick={handleFit}
          disabled={!canFit}
          title="운송 경로가 포함된 영역으로 지도를 맞춥니다"
          aria-label="운송 경로 영역 맞춤"
        >
          <span className="map-fit-btn-icon" aria-hidden="true">⊞</span>
          경로 영역 맞춤
        </button>
      </div>
    </div>
  )
}

function roadStyle(role?: string | null) {
  const isDrayage = role === 'drayage_port' || role === 'drayage_site'
  return {
    color: isDrayage ? roadDrayageColor : roadPrimaryColor,
    weight: isDrayage ? 3 : 5,
    opacity: isDrayage ? 0.7 : 0.9,
    dashArray: isDrayage ? '6 8' : undefined,
  }
}

interface RouteMapProps {
  road?: RouteResult | null
  rail?: RouteResult | null
  port: [number, number]
  destination: [number, number]
}

export default function RouteMap({ road, rail, port, destination }: RouteMapProps) {
  const allPoints = useMemo(
    () => collectRoutePoints(port, destination, road, rail),
    [port, destination, road, rail],
  )

  const blocked: Obstacle[] = [
    ...(road?.blocked_obstacles ?? []),
    ...(rail?.blocked_obstacles ?? []),
  ]

  const railStart = rail?.metadata?.rail_start as { lat: number; lon: number } | undefined
  const railEnd = rail?.metadata?.rail_end as { lat: number; lon: number } | undefined

  return (
    <MapContainer center={[39.5, -98.35]} zoom={4} className="route-map" scrollWheelZoom>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <FitBounds points={allPoints} />
      <FitRouteButton points={allPoints} />

      <Marker position={[port[1], port[0]]}>
        <Popup>도착 항구</Popup>
      </Marker>
      <Marker position={[destination[1], destination[0]]}>
        <Popup>설치 사이트</Popup>
      </Marker>

      {railStart && (
        <CircleMarker center={[railStart.lat, railStart.lon]} radius={7} pathOptions={{ color: railColor, fillColor: railColor, fillOpacity: 0.8 }}>
          <Popup>철도 상차지</Popup>
        </CircleMarker>
      )}
      {railEnd && (
        <CircleMarker center={[railEnd.lat, railEnd.lon]} radius={7} pathOptions={{ color: railColor, fillColor: railColor, fillOpacity: 0.8 }}>
          <Popup>철도 하차지</Popup>
        </CircleMarker>
      )}

      {road?.segments.map((seg, i) => (
        <Polyline
          key={`road-${i}`}
          positions={seg.geometry.map(([lon, lat]) => [lat, lon] as [number, number])}
          pathOptions={roadStyle(seg.role)}
        />
      ))}

      {rail?.segments.map((seg, i) => (
        <Polyline
          key={`rail-${i}`}
          positions={seg.geometry.map(([lon, lat]) => [lat, lon] as [number, number])}
          pathOptions={{ color: railColor, weight: 6, opacity: 0.9 }}
        />
      ))}

      {blocked.map((obs, i) => (
        <Marker
          key={`blocked-${i}`}
          position={[obs.lat, obs.lon]}
          icon={L.divIcon({
            className: 'blocked-marker',
            html: `<div style="background:${blockedColor};color:white;border-radius:50%;width:22px;height:22px;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:bold;border:2px solid white;box-shadow:0 1px 4px rgba(0,0,0,.4)">!</div>`,
            iconSize: [22, 22],
            iconAnchor: [11, 11],
          })}
        >
          <Popup>
            <strong>{obs.name}</strong>
            <br />
            {obs.reason}
            <br />
            <small>{obs.source}</small>
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  )
}
