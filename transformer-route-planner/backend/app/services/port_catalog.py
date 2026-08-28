"""북미 수출입 가능 항구 카탈로그 (USACE NTAD + 캐나다·멕시코 보조 데이터)."""

from __future__ import annotations

import re
import time
import unicodedata

import httpx

from app.data.supplemental_ports import CANADA_PORTS, MEXICO_PORTS
from app.models.schemas import PortInfo

US_PORTS_URL = (
    "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
    "DIPT_2020_Ports/FeatureServer/0"
)

# 주요 미국 항만 한국어 표기
US_NAME_KO: dict[str, str] = {
    "Los Angeles, CA": "로스앤젤레스항",
    "Long Beach, CA": "롱비치항",
    "Oakland, CA": "오클랜드항",
    "Seattle, WA": "시애틀항",
    "Tacoma, WA": "타코마항",
    "Houston, TX": "휴스턴항",
    "New York, NY": "뉴욕항",
    "Savannah, GA": "사바나항",
    "Charleston, SC": "찰스턴항",
    "Miami, FL": "마이애미항",
    "Jacksonville, FL": "잭슨빌항",
    "Baltimore, MD": "볼티모어항",
    "Philadelphia, PA": "필라델피아항",
    "Norfolk, VA": "노퍽항",
    "New Orleans, LA": "뉴올리언스항",
    "Corpus Christi, TX": "코퍼스크리스티항",
    "Beaumont, TX": "보몬트항",
    "Portland, OR": "포틀랜드항",
    "San Francisco, CA": "샌프란시스코항",
    "San Diego, CA": "샌디에이고항",
    "Boston, MA": "보스턴항",
    "Tampa, FL": "탬파항",
    "Mobile, AL": "모빌항",
    "Wilmington, NC": "윌밍턴항",
    "Vancouver, WA": "밴쿠버(WA)항",
}

_cache: list[PortInfo] | None = None
_cache_ts: float = 0.0
CACHE_TTL_S = 3600.0


def _slug(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug or "port"


def _port_key(lat: float, lon: float) -> tuple[int, int]:
    return (round(lat, 2), round(lon, 2))


async def _fetch_us_ports() -> list[PortInfo]:
    ports: list[PortInfo] = []
    offset = 0
    page_size = 2000

    async with httpx.AsyncClient(timeout=60.0) as client:
        while True:
            params = {
                "where": "SUM_Gross_Tons > 0 AND LATITUDE IS NOT NULL AND LONGITUDE IS NOT NULL",
                "outFields": "US_PORT_NAME,ST_CODE,LATITUDE,LONGITUDE,SUM_Gross_Tons,US_PORT_CODE",
                "returnGeometry": "false",
                "resultRecordCount": page_size,
                "resultOffset": offset,
                "orderByFields": "SUM_Gross_Tons DESC",
                "f": "json",
            }
            try:
                resp = await client.get(f"{US_PORTS_URL}/query", params=params)
                resp.raise_for_status()
                data = resp.json()
            except httpx.HTTPError:
                break

            features = data.get("features", [])
            if not features:
                break

            for feat in features:
                attrs = feat.get("attributes", {})
                name = (attrs.get("US_PORT_NAME") or "").strip()
                state = (attrs.get("ST_CODE") or "").strip()
                lat = attrs.get("LATITUDE")
                lon = attrs.get("LONGITUDE")
                tons = attrs.get("SUM_Gross_Tons") or 0
                code = str(attrs.get("US_PORT_CODE") or "")
                if not name or lat is None or lon is None:
                    continue

                name_ko = US_NAME_KO.get(f"{name}, {state}", f"{name} ({state})" if state else name)
                port_id = f"us-{_slug(code or name)}-{state.lower()}" if state else f"us-{_slug(code or name)}"

                ports.append(
                    PortInfo(
                        id=port_id,
                        name=name,
                        name_ko=name_ko,
                        lat=float(lat),
                        lon=float(lon),
                        country="US",
                        state=state or None,
                        gross_tons=float(tons),
                    )
                )

            if len(features) < page_size:
                break
            offset += page_size

    return ports


def _fallback_us_ports() -> list[PortInfo]:
    from app.data.ports import PORTS

    return [p.model_copy(update={"gross_tons": None}) for p in PORTS if p.country == "US"]


def _dedupe_ports(ports: list[PortInfo]) -> list[PortInfo]:
    by_key: dict[tuple[int, int], PortInfo] = {}
    for port in ports:
        key = _port_key(port.lat, port.lon)
        existing = by_key.get(key)
        if existing is None:
            by_key[key] = port
            continue
        existing_tons = existing.gross_tons or 0
        port_tons = port.gross_tons or 0
        if port_tons > existing_tons:
            by_key[key] = port
    return list(by_key.values())


async def load_ports(force_refresh: bool = False) -> list[PortInfo]:
    global _cache, _cache_ts
    now = time.time()
    if _cache is not None and not force_refresh and (now - _cache_ts) < CACHE_TTL_S:
        return _cache

    us_ports = await _fetch_us_ports()
    if not us_ports:
        us_ports = _fallback_us_ports()
    all_ports = _dedupe_ports(us_ports + CANADA_PORTS + MEXICO_PORTS)
    all_ports.sort(key=lambda p: (p.country, p.state or "", -(p.gross_tons or 0), p.name))

    _cache = all_ports
    _cache_ts = now
    return all_ports


async def search_ports(
    *,
    country: str | None = None,
    q: str | None = None,
) -> list[PortInfo]:
    ports = await load_ports()
    result = ports

    if country:
        result = [p for p in result if p.country.upper() == country.upper()]

    if q:
        query = q.strip().lower()
        result = [
            p
            for p in result
            if query in p.name.lower()
            or query in p.name_ko.lower()
            or (p.state and query in p.state.lower())
        ]

    return result
