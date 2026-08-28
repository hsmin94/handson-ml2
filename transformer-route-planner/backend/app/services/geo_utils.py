"""Geospatial utility functions."""

from __future__ import annotations

import math
from typing import Iterable

from pyproj import Transformer

_TO_METRIC = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
_TO_WGS84 = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def bbox_from_coords(coords: Iterable[list[float]], buffer_m: float) -> tuple[float, float, float, float]:
    lons = [c[0] for c in coords]
    lats = [c[1] for c in coords]
    min_lon, max_lon = min(lons), max(lons)
    min_lat, max_lat = min(lats), max(lats)
    mid_lat = (min_lat + max_lat) / 2
    dlat = buffer_m / 111320.0
    dlon = buffer_m / (111320.0 * max(math.cos(math.radians(mid_lat)), 0.01))
    return min_lon - dlon, min_lat - dlat, max_lon + dlon, max_lat + dlat


def point_to_segment_distance_m(
    plat: float, plon: float, lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    x, y = _TO_METRIC.transform(plon, plat)
    x1, y1 = _TO_METRIC.transform(lon1, lat1)
    x2, y2 = _TO_METRIC.transform(lon2, lat2)
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(x - x1, y - y1)
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    px, py = x1 + t * dx, y1 + t * dy
    return math.hypot(x - px, y - py)


def min_distance_to_route_m(lat: float, lon: float, route: list[list[float]]) -> float:
    if len(route) < 2:
        return float("inf")
    best = float("inf")
    for i in range(len(route) - 1):
        d = point_to_segment_distance_m(lat, lon, route[i][1], route[i][0], route[i + 1][1], route[i + 1][0])
        best = min(best, d)
    return best


def sample_route_points(route: list[list[float]], spacing_m: float = 1000) -> list[list[float]]:
    if len(route) < 2:
        return route[:]
    samples = [route[0]]
    acc = 0.0
    for i in range(len(route) - 1):
        lon1, lat1 = route[i]
        lon2, lat2 = route[i + 1]
        seg_len = haversine_m(lat1, lon1, lat2, lon2)
        if seg_len <= 0:
            continue
        while acc + spacing_m <= seg_len:
            acc += spacing_m
            t = acc / seg_len
            samples.append([lon1 + t * (lon2 - lon1), lat1 + t * (lat2 - lat1)])
        acc = max(0.0, acc - seg_len)
    if samples[-1] != route[-1]:
        samples.append(route[-1])
    return samples


def offset_point(lat: float, lon: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
    r = 6371000.0
    br = math.radians(bearing_deg)
    lat1, lon1 = math.radians(lat), math.radians(lon)
    lat2 = math.asin(
        math.sin(lat1) * math.cos(distance_m / r)
        + math.cos(lat1) * math.sin(distance_m / r) * math.cos(br)
    )
    lon2 = lon1 + math.atan2(
        math.sin(br) * math.sin(distance_m / r) * math.cos(lat1),
        math.cos(distance_m / r) - math.sin(lat1) * math.sin(lat2),
    )
    return math.degrees(lat2), math.degrees(lon2)


def parse_rating_tons(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        v = float(value)
        return v if v > 0 else None
    s = str(value).strip()
    if not s or s in {"N", "0", "0.0"}:
        return None
    try:
        v = float(s)
        return v if v > 0 else None
    except ValueError:
        return None
