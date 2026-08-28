"""OSRM road routing client."""

from __future__ import annotations

import httpx

from app.config import settings


class OSRMClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or settings.osrm_base_url).rstrip("/")

    async def route(
        self,
        coords: list[tuple[float, float]],
        *,
        alternatives: bool = True,
        overview: str = "full",
    ) -> list[dict]:
        if len(coords) < 2:
            return []
        coord_str = ";".join(f"{lon},{lat}" for lon, lat in coords)
        params = {
            "overview": overview,
            "geometries": "geojson",
            "steps": "false",
            "alternatives": "true" if alternatives else "false",
        }
        url = f"{self.base_url}/route/v1/driving/{coord_str}"
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
            except httpx.HTTPError:
                return []
        if data.get("code") != "Ok":
            return []
        return data.get("routes", [])

    @staticmethod
    def route_geometry(route: dict) -> list[list[float]]:
        return route.get("geometry", {}).get("coordinates", [])
