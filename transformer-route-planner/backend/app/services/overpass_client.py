"""OpenStreetMap Overpass API for supplementary restrictions."""

from __future__ import annotations

import re

import httpx

from app.config import settings
from app.services.geo_utils import bbox_from_coords


def _parse_meters(value: str | None) -> float | None:
    if not value:
        return None
    s = value.strip().lower().replace(",", ".")
    m = re.match(r"^([\d.]+)\s*(m|meter|meters|ft|feet)?$", s)
    if not m:
        try:
            return float(s)
        except ValueError:
            return None
    num = float(m.group(1))
    unit = m.group(2) or "m"
    if unit in {"ft", "feet"}:
        return num * 0.3048
    return num


def _parse_weight_kg(value: str | None) -> float | None:
    if not value:
        return None
    s = value.strip().lower().replace(",", ".")
    m = re.match(r"^([\d.]+)\s*(t|ton|tons|kg|lb|lbs)?$", s)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2) or "t"
    if unit in {"t", "ton", "tons"}:
        return num * 1000
    if unit in {"lb", "lbs"}:
        return num * 0.453592
    return num


class OverpassClient:
    async def query_restrictions(self, route_coords: list[list[float]], buffer_m: float) -> list[dict]:
        min_lon, min_lat, max_lon, max_lat = bbox_from_coords(route_coords, buffer_m)
        query = f"""
        [out:json][timeout:25];
        (
          way["bridge"]({min_lat},{min_lon},{max_lat},{max_lon});
          way["tunnel"]({min_lat},{min_lon},{max_lat},{max_lon});
          way["maxweight"]({min_lat},{min_lon},{max_lat},{max_lon});
          way["maxheight"]({min_lat},{min_lon},{max_lat},{max_lon});
          way["maxwidth"]({min_lat},{min_lon},{max_lat},{max_lon});
        );
        out center tags;
        """
        async with httpx.AsyncClient(timeout=40.0) as client:
            try:
                resp = await client.post(settings.overpass_url, data={"data": query})
            except httpx.HTTPError:
                return []
            if resp.status_code != 200:
                return []
            data = resp.json()
        results = []
        for el in data.get("elements", []):
            center = el.get("center") or {}
            lat, lon = center.get("lat"), center.get("lon")
            if lat is None or lon is None:
                continue
            tags = el.get("tags", {})
            results.append(
                {
                    "lat": lat,
                    "lon": lon,
                    "name": tags.get("name", tags.get("bridge:name", tags.get("tunnel:name", "OSM way"))),
                    "maxweight_kg": _parse_weight_kg(tags.get("maxweight")),
                    "maxheight_m": _parse_meters(tags.get("maxheight")),
                    "maxwidth_m": _parse_meters(tags.get("maxwidth")),
                    "bridge": tags.get("bridge"),
                    "tunnel": tags.get("tunnel"),
                    "highway": tags.get("highway"),
                }
            )
        return results
