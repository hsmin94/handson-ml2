"""철도 중심 + 도로 보조(항구·사이트 연결) 하이브리드 경로 계획."""

from __future__ import annotations

from app.models.schemas import CargoSpec, Location, RouteRequest, RouteResponse, RouteResult, RouteSegment, TransportMode
from app.services.rail_planner import RailRoutePlanner
from app.services.route_planner import RoadRoutePlanner

DATA_SOURCES = [
    "OpenStreetMap (도로 네트워크, Overpass API)",
    "OSRM (도로 경로 탐색)",
    "FHWA National Bridge Inventory - NTAD (교량 하중/높이)",
    "FHWA National Tunnel Inventory - NTAD (터널 치수/하중)",
    "FRA North American Rail Network - NTAD (철도 네트워크)",
    "USACE DIPT Ports - NTAD (미국 상업 항구)",
]


def _tag_segments(segments: list[RouteSegment], role: str) -> list[RouteSegment]:
    tagged: list[RouteSegment] = []
    for seg in segments:
        tagged.append(
            RouteSegment(
                mode=seg.mode,
                geometry=seg.geometry,
                distance_m=seg.distance_m,
                duration_s=seg.duration_s,
                role=role,
            )
        )
    return tagged


def _merge_drayage_roads(port_leg: RouteResult, site_leg: RouteResult) -> RouteResult:
    segments = _tag_segments(port_leg.segments, "drayage_port") + _tag_segments(
        site_leg.segments, "drayage_site"
    )
    feasible = port_leg.feasible and site_leg.feasible
    total_distance = port_leg.total_distance_m + site_leg.total_distance_m
    blocked = port_leg.blocked_obstacles + site_leg.blocked_obstacles
    checked = port_leg.obstacles_checked + site_leg.obstacles_checked

    if feasible:
        message = (
            f"도로 보조 구간 확정: 항구→철도 {port_leg.total_distance_m/1000:.1f}km, "
            f"철도→사이트 {site_leg.total_distance_m/1000:.1f}km"
        )
    else:
        message = "도로 보조 구간 중 통과 불가 구조물이 있습니다."

    return RouteResult(
        feasible=feasible,
        mode="road",
        segments=segments,
        obstacles_checked=checked,
        blocked_obstacles=blocked,
        iterations=max(port_leg.iterations, site_leg.iterations),
        total_distance_m=total_distance,
        message=message,
        metadata={
            "strategy": "rail_primary_road_auxiliary",
            "port_drayage_m": port_leg.total_distance_m,
            "site_drayage_m": site_leg.total_distance_m,
        },
    )


class HybridRoutePlanner:
    def __init__(self):
        self.rail_planner = RailRoutePlanner()
        self.road_planner = RoadRoutePlanner()

    async def plan(self, request: RouteRequest) -> RouteResponse:
        if request.mode == TransportMode.ROAD:
            road = await self.road_planner.plan(
                request.port,
                request.destination,
                request.cargo,
                max_iterations=request.max_iterations,
            )
            if road.segments:
                road.segments = _tag_segments(road.segments, "primary")
            return RouteResponse(road=road, rail=None, data_sources=DATA_SOURCES, strategy="road_only")

        if request.mode == TransportMode.RAIL:
            rail = await self.rail_planner.plan(
                request.port,
                request.destination,
                request.cargo,
                include_access_legs=True,
            )
            return RouteResponse(road=None, rail=rail, data_sources=DATA_SOURCES, strategy="rail_only")

        # BOTH: 철도 주운송 + 최소 도로 보조
        rail = await self.rail_planner.plan(
            request.port,
            request.destination,
            request.cargo,
            include_access_legs=False,
        )

        if not rail.feasible:
            road_fallback = await self.road_planner.plan(
                request.port,
                request.destination,
                request.cargo,
                max_iterations=request.max_iterations,
            )
            if road_fallback.segments:
                road_fallback.segments = _tag_segments(road_fallback.segments, "primary")
            road_fallback.message = (
                "철도 연결 불가 — 전 구간 도로 경로로 대체 조사했습니다. "
                + road_fallback.message
            )
            return RouteResponse(
                road=road_fallback,
                rail=rail,
                data_sources=DATA_SOURCES,
                strategy="road_fallback_no_rail",
            )

        rail_start = rail.metadata.get("rail_start", {})
        rail_end = rail.metadata.get("rail_end", {})
        start_loc = Location(
            lat=float(rail_start["lat"]),
            lon=float(rail_start["lon"]),
            name="철도 상차지",
        )
        end_loc = Location(
            lat=float(rail_end["lat"]),
            lon=float(rail_end["lon"]),
            name="철도 하차지",
        )

        port_drayage = await self.road_planner.plan(
            request.port,
            start_loc,
            request.cargo,
            max_iterations=min(request.max_iterations, 5),
        )
        site_drayage = await self.road_planner.plan(
            end_loc,
            request.destination,
            request.cargo,
            max_iterations=min(request.max_iterations, 5),
        )

        road = _merge_drayage_roads(port_drayage, site_drayage)
        rail.segments = _tag_segments(rail.segments, "primary")

        overall_feasible = rail.feasible and road.feasible
        strategy = "rail_primary_road_auxiliary"

        return RouteResponse(
            road=road,
            rail=rail,
            data_sources=DATA_SOURCES,
            strategy=strategy if overall_feasible else "rail_primary_partial_drayage",
        )
