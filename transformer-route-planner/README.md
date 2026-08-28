# 전력변압기 운송 경로 조사 (Transformer Route Planner)

한국에서 출발한 선박이 도착하는 **북미 항구**에서 **설치 사이트**까지, 전력변압기(중량·치수)를 운송할 수 있는 **도로/철도 경로**를 조사하고 지도에 표시하는 웹 애플리케이션입니다.

## 주요 기능

- 화물 사양 입력: 중량(kg), 가로/세로/높이(m)
- 북미 도착 항구 선택 (LA, Long Beach, Oakland, Seattle, Vancouver 등)
- 설치 사이트 좌표(위도/경도) 입력
- **도로 경로**: OSRM + 교량/터널 제약 검증 + 우회 반복 탐색
- **철도 경로**: FRA North American Rail Network(NARN) 기반 최단 경로
- 지도 시각화: 도로(파랑), 철도(초록 점선), 통과 불가 지점(빨강)

## 오픈 데이터 출처

| 데이터 | 제공처 | 용도 |
|--------|--------|------|
| OpenStreetMap | OSM Foundation | 도로 네트워크, maxweight/maxheight 태그 |
| OSRM | Project OSRM | 도로 경로 탐색 |
| National Bridge Inventory (NBI) | FHWA / NTAD | 교량 운행하중·수직 clearance |
| National Tunnel Inventory (NTI) | FHWA / NTAD | 터널 높이·폭·하중 |
| North American Rail Network (NARN) | FRA / NTAD | 철도 네트워크 |

## 실행 방법

### Backend (FastAPI)

```bash
cd transformer-route-planner/backend
pip install -r requirements.txt
PYTHONPATH=. uvicorn app.main:app --reload --port 8000
```

### Frontend (React + Vite + Leaflet)

```bash
cd transformer-route-planner/frontend
npm install
npm run dev
```

브라우저에서 http://localhost:5173 접속

## API

### `GET /api/ports`
북미 주요 도착 항구 목록

### `POST /api/routes/plan`

```json
{
  "port": { "lat": 33.74, "lon": -118.272 },
  "destination": { "lat": 34.05, "lon": -118.24 },
  "cargo": {
    "weight_kg": 180000,
    "width_m": 3.5,
    "length_m": 5.0,
    "height_m": 4.5
  },
  "mode": "both",
  "max_iterations": 8
}
```

## 경로 탐색 알고리즘 (도로)

1. OSRM으로 항구→사이트 기본 경로(대안 경로 포함) 계산
2. 경로 주변 버퍼 내 **NBI 교량** 조회 → 운행하중·높이 검증
3. **NTI 터널** 조회 → 높이·폭·하중 검증
4. **OSM** 보조 제한 태그 확인
5. 차단 요소 발견 시 우회 경유점 추가 후 1~8회 반복
6. 통과 가능 경로 확정 또는 참고 경로 + 차단 목록 반환

## 제한 사항

- 초과 중량(heavy haul) 운송은 주·연방 **특별 허가(permit)** 경로가 필요할 수 있으며, NBI 등급은 표준 하중 기준입니다.
- 철도 구간의 세부 교량/터널 clearance는 공개 데이터가 제한적이므로 **현장 실사**가 필요합니다.
- OSM/Overpass 데이터는 지역별 완성도 차이가 있습니다.

## 라이선스

애플리케이션 코드: MIT. 지도 타일 및 각 오픈 데이터는 해당 제공처 라이선스를 따릅니다.
