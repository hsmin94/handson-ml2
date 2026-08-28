import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import RouteMap from './components/RouteMap'
import { COUNTRY_LABELS, fetchPorts, planRoute } from './api'
import type { PortInfo, RouteResponse } from './types'
import './App.css'

function formatDistance(m: number): string {
  if (m >= 1000) return `${(m / 1000).toFixed(1)} km`
  return `${Math.round(m)} m`
}

const STRATEGY_LABELS: Record<string, string> = {
  rail_primary_road_auxiliary: '철도 주운송 + 도로 보조',
  rail_primary_partial_drayage: '철도 주운송 (도로 보조 일부 제한)',
  road_fallback_no_rail: '철도 불가 — 도로 전구간 대체',
  road_only: '도로 전구간',
  rail_only: '철도 전구간',
}

export default function App() {
  const [ports, setPorts] = useState<PortInfo[]>([])
  const [selectedPortId, setSelectedPortId] = useState('')
  const [portSearch, setPortSearch] = useState('')
  const [countryFilter, setCountryFilter] = useState('')
  const [destLat, setDestLat] = useState('34.0522')
  const [destLon, setDestLon] = useState('-118.2437')
  const [weightKg, setWeightKg] = useState('180000')
  const [widthM, setWidthM] = useState('3.5')
  const [lengthM, setLengthM] = useState('5.0')
  const [heightM, setHeightM] = useState('4.5')
  const [mode, setMode] = useState<'both' | 'road' | 'rail'>('both')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<RouteResponse | null>(null)

  useEffect(() => {
    fetchPorts()
      .then((data) => {
        setPorts(data)
        const la = data.find((p) => p.name_ko.includes('로스앤젤레스') || p.name.includes('Los Angeles'))
        if (la) setSelectedPortId(la.id)
        else if (data[0]) setSelectedPortId(data[0].id)
      })
      .catch((e) => setError(String(e)))
  }, [])

  const filteredPorts = useMemo(() => {
    const q = portSearch.trim().toLowerCase()
    return ports.filter((p) => {
      if (countryFilter && p.country !== countryFilter) return false
      if (!q) return true
      return (
        p.name.toLowerCase().includes(q) ||
        p.name_ko.toLowerCase().includes(q) ||
        (p.state && p.state.toLowerCase().includes(q))
      )
    })
  }, [ports, portSearch, countryFilter])

  const groupedPorts = useMemo(() => {
    const groups: Record<string, PortInfo[]> = { US: [], CA: [], MX: [] }
    for (const p of filteredPorts) {
      groups[p.country]?.push(p)
    }
    return groups
  }, [filteredPorts])

  const selectedPort = ports.find((p) => p.id === selectedPortId) ?? filteredPorts[0]

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!selectedPort) return
    setLoading(true)
    setError(null)
    try {
      const response = await planRoute({
        port: { lat: selectedPort.lat, lon: selectedPort.lon, name: selectedPort.name_ko },
        destination: { lat: parseFloat(destLat), lon: parseFloat(destLon) },
        cargo: {
          weight_kg: parseFloat(weightKg),
          width_m: parseFloat(widthM),
          length_m: parseFloat(lengthM),
          height_m: parseFloat(heightM),
        },
        mode,
        max_iterations: 8,
      })
      setResult(response)
    } catch (err) {
      setError(String(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>전력변압기 운송 경로 조사</h1>
          <p className="subtitle">
            한국 출발 선박 도착 항구 → 북미 설치 사이트 | USACE·NTAD 항구 + NBI/NTI + NARN
          </p>
        </div>
        <div className="legend">
          <span className="legend-item rail">철도 주운송</span>
          <span className="legend-item road">도로 보조</span>
          <span className="legend-item blocked">통과 불가</span>
        </div>
      </header>

      <div className="layout">
        <aside className="sidebar">
          <form onSubmit={handleSubmit} className="form">
            <section>
              <h2>화물 사양</h2>
              <label>
                중량 (kg)
                <input type="number" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} min={1} required />
              </label>
              <div className="row">
                <label>
                  가로 (m)
                  <input type="number" step="0.1" value={widthM} onChange={(e) => setWidthM(e.target.value)} required />
                </label>
                <label>
                  세로 (m)
                  <input type="number" step="0.1" value={lengthM} onChange={(e) => setLengthM(e.target.value)} required />
                </label>
                <label>
                  높이 (m)
                  <input type="number" step="0.1" value={heightM} onChange={(e) => setHeightM(e.target.value)} required />
                </label>
              </div>
            </section>

            <section>
              <h2>운송 구간</h2>
              <label>
                항구 검색
                <input
                  type="search"
                  value={portSearch}
                  onChange={(e) => setPortSearch(e.target.value)}
                  placeholder="항구명, 주/도 검색"
                />
              </label>
              <label>
                국가
                <select value={countryFilter} onChange={(e) => setCountryFilter(e.target.value)}>
                  <option value="">전체 (미국·캐나다·멕시코)</option>
                  <option value="US">미국 ({ports.filter((p) => p.country === 'US').length})</option>
                  <option value="CA">캐나다 ({ports.filter((p) => p.country === 'CA').length})</option>
                  <option value="MX">멕시코 ({ports.filter((p) => p.country === 'MX').length})</option>
                </select>
              </label>
              <label>
                도착 항구 ({filteredPorts.length}개)
                <select value={selectedPortId} onChange={(e) => setSelectedPortId(e.target.value)} required size={8}>
                  {(['US', 'CA', 'MX'] as const).map((country) =>
                    groupedPorts[country]?.length ? (
                      <optgroup key={country} label={COUNTRY_LABELS[country]}>
                        {groupedPorts[country].map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.name_ko} — {p.name}{p.state ? `, ${p.state}` : ''}
                          </option>
                        ))}
                      </optgroup>
                    ) : null,
                  )}
                </select>
              </label>
              <div className="row">
                <label>
                  사이트 위도
                  <input type="number" step="any" value={destLat} onChange={(e) => setDestLat(e.target.value)} required />
                </label>
                <label>
                  사이트 경도
                  <input type="number" step="any" value={destLon} onChange={(e) => setDestLon(e.target.value)} required />
                </label>
              </div>
            </section>

            <section>
              <h2>조사 모드</h2>
              <div className="mode-group">
                {(['both', 'road', 'rail'] as const).map((m) => (
                  <label key={m} className="mode-option">
                    <input type="radio" name="mode" value={m} checked={mode === m} onChange={() => setMode(m)} />
                    {m === 'both'
                      ? '철도+도로 (철도 주운송, 도로는 항구·사이트 연결만)'
                      : m === 'road'
                        ? '도로만'
                        : '철도만'}
                  </label>
                ))}
              </div>
            </section>

            <button type="submit" disabled={loading || !selectedPort}>
              {loading ? '경로 조사 중…' : '운송 경로 조사'}
            </button>
          </form>

          {error && <div className="alert error">{error}</div>}

          {result && (
            <div className="results">
              {result.strategy && (
                <p className="strategy-badge">
                  전략: {STRATEGY_LABELS[result.strategy] ?? result.strategy}
                </p>
              )}
              {result.rail && (
                <ResultCard title={mode === 'both' ? '철도 주운송' : '철도 경로'} result={result.rail} />
              )}
              {result.road && (
                <ResultCard
                  title={mode === 'both' ? '도로 보조 (항구↔철도, 철도↔사이트)' : '도로 경로'}
                  result={result.road}
                />
              )}
              <details className="sources">
                <summary>데이터 출처</summary>
                <ul>
                  {result.data_sources.map((s) => (
                    <li key={s}>{s}</li>
                  ))}
                </ul>
              </details>
            </div>
          )}
        </aside>

        <main className="map-panel">
          {selectedPort && (
            <RouteMap
              road={result?.road}
              rail={result?.rail}
              port={[selectedPort.lon, selectedPort.lat]}
              destination={[parseFloat(destLon), parseFloat(destLat)]}
            />
          )}
        </main>
      </div>
    </div>
  )
}

function ResultCard({ title, result }: { title: string; result: NonNullable<RouteResponse['road']> }) {
  const failed = result.blocked_obstacles
  const passedCount = result.obstacles_checked.filter((o) => o.passed).length

  return (
    <div className={`result-card ${result.feasible ? 'ok' : 'fail'}`}>
      <h3>{title}</h3>
      <p className="status">{result.message}</p>
      <ul className="stats">
        <li>거리: {formatDistance(result.total_distance_m)}</li>
        <li>반복: {result.iterations}회</li>
        {result.obstacles_checked.length > 0 && (
          <li>검증: {passedCount} 통과 / {failed.length} 차단</li>
        )}
      </ul>
      {failed.length > 0 && (
        <ul className="blocked-list">
          {failed.slice(0, 5).map((o, i) => (
            <li key={i}>{o.name}: {o.reason}</li>
          ))}
          {failed.length > 5 && <li>…외 {failed.length - 5}건</li>}
        </ul>
      )}
    </div>
  )
}
