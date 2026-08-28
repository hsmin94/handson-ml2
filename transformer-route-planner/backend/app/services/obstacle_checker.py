"""Bridge, tunnel, and OSM obstacle validation."""

from __future__ import annotations

from app.config import settings
from app.models.schemas import CargoSpec, Obstacle, ObstacleType
from app.services.geo_utils import min_distance_to_route_m, parse_rating_tons


class ObstacleChecker:
    def __init__(self, snap_m: float | None = None):
        self.snap_m = snap_m or settings.obstacle_snap_m

    def check_bridges(
        self,
        route: list[list[float]],
        bridges: list[dict],
        cargo: CargoSpec,
    ) -> list[Obstacle]:
        obstacles: list[Obstacle] = []
        weight_tons = cargo.weight_kg / 1000.0

        for feat in bridges:
            attrs = feat.get("attributes", {})
            geom = feat.get("geometry", {})
            lat = attrs.get("LATDD") or attrs.get("LAT_016")
            lon = attrs.get("LONGDD") or attrs.get("LONG_017")
            if lat is None or lon is None:
                if geom.get("y") is not None:
                    lat, lon = geom["y"], geom["x"]
                else:
                    continue

            if min_distance_to_route_m(lat, lon, route) > self.snap_m:
                continue

            name = attrs.get("FACILITY_CARRIED_007") or attrs.get("FEATURES_DESC_006A") or "Bridge"
            struct_id = attrs.get("STRUCTURE_NUMBER_008", "")
            display = f"{name} ({struct_id})".strip()

            opr = parse_rating_tons(attrs.get("OPERATING_RATING_064"))
            inv = parse_rating_tons(attrs.get("INVENTORY_RATING_066"))
            rating_tons = opr or inv

            vert_clr = attrs.get("VERT_CLR_OVER_MT_053") or attrs.get("MIN_VERT_CLR_010")
            vert_m = None
            if vert_clr is not None:
                try:
                    v = float(vert_clr)
                    # 비현실적/미기재 값 무시 (0.3m~10m 범위만 검증)
                    if 0.3 <= v <= 10.0:
                        vert_m = v
                except (TypeError, ValueError):
                    pass

            passed = True
            reason_parts = []

            if rating_tons is not None and weight_tons > rating_tons:
                passed = False
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.BRIDGE_WEIGHT,
                        name=display,
                        lat=lat,
                        lon=lon,
                        reason=f"교량 운행하중({rating_tons:.1f}t) < 화물({weight_tons:.1f}t)",
                        limit_value=rating_tons,
                        required_value=weight_tons,
                        source="FHWA NBI (NTAD)",
                        passed=False,
                    )
                )
                continue

            if vert_m is not None and cargo.height_m > vert_m:
                passed = False
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.BRIDGE_HEIGHT,
                        name=display,
                        lat=lat,
                        lon=lon,
                        reason=f"교량 높이제한({vert_m:.2f}m) < 화물({cargo.height_m:.2f}m)",
                        limit_value=vert_m,
                        required_value=cargo.height_m,
                        source="FHWA NBI (NTAD)",
                        passed=False,
                    )
                )
                continue

            if passed:
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.BRIDGE_WEIGHT,
                        name=display,
                        lat=lat,
                        lon=lon,
                        reason="교량 통과 가능",
                        limit_value=rating_tons,
                        required_value=weight_tons,
                        source="FHWA NBI (NTAD)",
                        passed=True,
                    )
                )

        return obstacles

    def check_tunnels(
        self,
        route: list[list[float]],
        tunnels: list[dict],
        cargo: CargoSpec,
    ) -> list[Obstacle]:
        obstacles: list[Obstacle] = []
        weight_tons = cargo.weight_kg / 1000.0

        for feat in tunnels:
            attrs = feat.get("attributes", {})
            lat = attrs.get("portal_latitude_i13")
            lon = attrs.get("portal_longitude_i14")
            if lat is None or lon is None:
                geom = feat.get("geometry", {})
                if geom.get("y") is not None:
                    lat, lon = geom["y"], geom["x"]
                else:
                    continue

            if min_distance_to_route_m(lat, lon, route) > self.snap_m * 2:
                continue

            name = attrs.get("tunnel_name_i2") or attrs.get("facility_carried_i10") or "Tunnel"
            vert_m = attrs.get("min_vert_clearance_over_tunnel_")
            width_ft = attrs.get("roadway_width_curb_to_curb_g3")
            width_m = float(width_ft) * 0.3048 if width_ft else None

            opr_factor = attrs.get("operating_load_rating_factor_l3")
            posting_gross = attrs.get("posting_load_gross_l5")

            blocked = False

            if vert_m is not None and vert_m > 0 and cargo.height_m > vert_m:
                blocked = True
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.TUNNEL_HEIGHT,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason=f"터널 높이({vert_m:.2f}m) < 화물({cargo.height_m:.2f}m)",
                        limit_value=vert_m,
                        required_value=cargo.height_m,
                        source="FHWA NTI (NTAD)",
                        passed=False,
                    )
                )

            if width_m is not None and width_m > 0 and cargo.width_m > width_m:
                blocked = True
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.TUNNEL_WIDTH,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason=f"터널 폭({width_m:.2f}m) < 화물({cargo.width_m:.2f}m)",
                        limit_value=width_m,
                        required_value=cargo.width_m,
                        source="FHWA NTI (NTAD)",
                        passed=False,
                    )
                )

            if posting_gross and int(posting_gross) > 0 and weight_tons > int(posting_gross):
                blocked = True
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.TUNNEL_WEIGHT,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason=f"터널 하중제한({posting_gross}t) < 화물({weight_tons:.1f}t)",
                        limit_value=float(posting_gross),
                        required_value=weight_tons,
                        source="FHWA NTI (NTAD)",
                        passed=False,
                    )
                )

            if opr_factor and opr_factor > 0:
                capacity_tons = opr_factor * settings.hs20_tons
                if weight_tons > capacity_tons:
                    blocked = True
                    obstacles.append(
                        Obstacle(
                            type=ObstacleType.TUNNEL_WEIGHT,
                            name=name,
                            lat=lat,
                            lon=lon,
                            reason=f"터널 운행하중({capacity_tons:.1f}t) < 화물({weight_tons:.1f}t)",
                            limit_value=capacity_tons,
                            required_value=weight_tons,
                            source="FHWA NTI (NTAD)",
                            passed=False,
                        )
                    )

            if not blocked:
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.TUNNEL_HEIGHT,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason="터널 통과 가능",
                        limit_value=vert_m,
                        required_value=cargo.height_m,
                        source="FHWA NTI (NTAD)",
                        passed=True,
                    )
                )

        return obstacles

    def check_osm(
        self,
        route: list[list[float]],
        osm_items: list[dict],
        cargo: CargoSpec,
    ) -> list[Obstacle]:
        obstacles: list[Obstacle] = []
        for item in osm_items:
            lat, lon = item["lat"], item["lon"]
            if min_distance_to_route_m(lat, lon, route) > self.snap_m:
                continue

            name = item.get("name", "OSM restriction")
            blocked = False

            if item.get("maxweight_kg") and cargo.weight_kg > item["maxweight_kg"]:
                blocked = True
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.OSM_RESTRICTION,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason=f"OSM 중량제한({item['maxweight_kg']/1000:.1f}t)",
                        limit_value=item["maxweight_kg"] / 1000,
                        required_value=cargo.weight_kg / 1000,
                        source="OpenStreetMap",
                        passed=False,
                    )
                )

            if item.get("maxheight_m") and cargo.height_m > item["maxheight_m"]:
                blocked = True
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.OSM_RESTRICTION,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason=f"OSM 높이제한({item['maxheight_m']:.2f}m)",
                        limit_value=item["maxheight_m"],
                        required_value=cargo.height_m,
                        source="OpenStreetMap",
                        passed=False,
                    )
                )

            if item.get("maxwidth_m") and cargo.width_m > item["maxwidth_m"]:
                blocked = True
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.OSM_RESTRICTION,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason=f"OSM 폭제한({item['maxwidth_m']:.2f}m)",
                        limit_value=item["maxwidth_m"],
                        required_value=cargo.width_m,
                        source="OpenStreetMap",
                        passed=False,
                    )
                )

            if not blocked and (item.get("bridge") or item.get("tunnel")):
                obstacles.append(
                    Obstacle(
                        type=ObstacleType.OSM_RESTRICTION,
                        name=name,
                        lat=lat,
                        lon=lon,
                        reason="OSM 제한 없음 (태그 미기재)",
                        source="OpenStreetMap",
                        passed=True,
                    )
                )

        return obstacles

    def blocked_only(self, obstacles: list[Obstacle]) -> list[Obstacle]:
        return [o for o in obstacles if not o.passed]
