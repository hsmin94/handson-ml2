import { useEffect } from 'react'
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

function FitBounds({ points }: { points: [number, number][] }) {
  const map = useMap()
  useEffect(() => {
    if (points.length >= 2) {
      map.fitBounds(points.map(([lon, lat]) => [lat, lon] as [number, number]), { padding: [40, 40] })
    }
  }, [map, points])
  return null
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
  const allPoints: [number, number][] = [
    [port[1], port[0]],
    [destination[1], destination[0]],
  ]

  for (const result of [road, rail]) {
    result?.segments.forEach((seg) => {
      seg.geometry.forEach(([lon, lat]) => allPoints.push([lat, lon]))
    })
  }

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
