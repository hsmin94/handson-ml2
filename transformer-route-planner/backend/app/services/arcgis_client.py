"""FHWA NTAD ArcGIS REST API clients for bridges and tunnels."""

from __future__ import annotations

import json

import httpx

from app.config import settings
from app.services.geo_utils import bbox_from_coords


class ArcGISClient:
    async def _query(
        self,
        feature_url: str,
        bbox: tuple[float, float, float, float],
        out_fields: str,
        result_record_count: int = 2000,
    ) -> list[dict]:
        min_lon, min_lat, max_lon, max_lat = bbox
        geometry = json.dumps(
            {
                "xmin": min_lon,
                "ymin": min_lat,
                "xmax": max_lon,
                "ymax": max_lat,
                "spatialReference": {"wkid": 4326},
            }
        )
        features: list[dict] = []
        offset = 0
        page_size = min(result_record_count, 2000)

        async with httpx.AsyncClient(timeout=90.0) as client:
            while True:
                params = {
                    "where": "1=1",
                    "geometry": geometry,
                    "geometryType": "esriGeometryEnvelope",
                    "inSR": "4326",
                    "spatialRel": "esriSpatialRelIntersects",
                    "outFields": out_fields,
                    "returnGeometry": "true",
                    "outSR": "4326",
                    "f": "json",
                    "resultRecordCount": page_size,
                    "resultOffset": offset,
                }
                try:
                    resp = await client.get(f"{feature_url}/query", params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except httpx.HTTPError:
                    break
                batch = data.get("features", [])
                if not batch:
                    break
                features.extend(batch)
                if len(batch) < page_size or len(features) >= result_record_count:
                    break
                offset += page_size
        return features

    async def query_bridges(self, route_coords: list[list[float]], buffer_m: float) -> list[dict]:
        bbox = bbox_from_coords(route_coords, buffer_m)
        fields = (
            "STRUCTURE_NUMBER_008,FACILITY_CARRIED_007,FEATURES_DESC_006A,"
            "MIN_VERT_CLR_010,VERT_CLR_OVER_MT_053,OPERATING_RATING_064,"
            "INVENTORY_RATING_066,OPR_RATING_METH_063,"
            "INV_RATING_METH_065,ROADWAY_WIDTH_MT_051,DECK_WIDTH_MT_052,"
            "LAT_016,LONG_017,LATDD,LONGDD,BRIDGE_CONDITION,LOWEST_RATING"
        )
        return await self._query(settings.nbi_feature_url, bbox, fields)

    async def query_tunnels(self, route_coords: list[list[float]], buffer_m: float) -> list[dict]:
        bbox = bbox_from_coords(route_coords, buffer_m)
        fields = (
            "tunnel_number_i1,tunnel_name_i2,facility_carried_i10,"
            "min_vert_clearance_over_tunnel_,roadway_width_curb_to_curb_g3,"
            "operating_load_rating_factor_l3,inventory_load_rating_factor_l2,"
            "posting_load_gross_l5,height_restriction_l10,"
            "portal_latitude_i13,portal_longitude_i14"
        )
        return await self._query(settings.nti_feature_url, bbox, fields)

    async def query_rail_lines(self, bbox: tuple[float, float, float, float]) -> list[dict]:
        fields = "FRFRANODE,TOFRANODE,NET,TRACKS,STRACNET,RROWNER1,MILES"
        return await self._query(settings.narn_lines_url, bbox, fields, result_record_count=5000)

    async def query_rail_nodes(self, bbox: tuple[float, float, float, float]) -> list[dict]:
        fields = "FRANODE,YARDNAME,STATE,COUNTRY,PASSNGR"
        return await self._query(settings.narn_nodes_url, bbox, fields, result_record_count=5000)
