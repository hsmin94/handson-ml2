"""Iterative road route planning with bridge/tunnel constraints."""

from __future__ import annotations

from app.config import settings
from app.models.schemas import CargoSpec, Location, Obstacle, RouteResult, RouteSegment
from app.services.arcgis_client import ArcGISClient
from app.services.geo_utils import offset_point
from app.services.obstacle_checker import ObstacleChecker
from app.services.osrm_client import OSRMClient
from app.services.overpass_client import OverpassClient


class RoadRoutePlanner:
    def __init__(self):
        self.osrm = OSRMClient()
        self.arcgis = ArcGISClient()
        self.overpass = OverpassClient()
        self.checker = ObstacleChecker()

    async def plan(
        self,
        origin: Location,
        destination: Location,
        cargo: CargoSpec,
        max_iterations: int = 8,
    ) -> RouteResult:
        avoid_points: list[tuple[float, float]] = []
        all_checked: list[Obstacle] = []
        last_blocked: list[Obstacle] = []
        last_geometry: list[list[float]] = []
        last_distance = 0.0

        for iteration in range(1, max_iterations + 1):
            coords = self._build_coords(origin, destination, avoid_points)
            routes = await self.osrm.route(coords, alternatives=True)
            if not routes:
                return RouteResult(
                    feasible=False,
                    mode="road",
                    segments=[],
                    obstacles_checked=all_checked,
                    blocked_obstacles=last_blocked,
                    iterations=iteration,
                    total_distance_m=0,
                    message="OSRM 도로 경로를 찾을 수 없습니다.",
                )

            routes.sort(key=lambda r: r.get("distance", float("inf")))

            for route in routes:
                geometry = OSRMClient.route_geometry(route)
                if len(geometry) < 2:
                    continue

                bridges = await self.arcgis.query_bridges(geometry, settings.route_buffer_m)
                tunnels = await self.arcgis.query_tunnels(geometry, settings.route_buffer_m)
                osm_items = await self.overpass.query_restrictions(geometry, settings.route_buffer_m)

                bridge_obs = self.checker.check_bridges(geometry, bridges, cargo)
                tunnel_obs = self.checker.check_tunnels(geometry, tunnels, cargo)
                osm_obs = self.checker.check_osm(geometry, osm_items, cargo)
                checked = bridge_obs + tunnel_obs + osm_obs
                all_checked.extend(checked)

                blocked = self.checker.blocked_only(checked)
                if not blocked:
                    return RouteResult(
                        feasible=True,
                        mode="road",
                        segments=[
                            RouteSegment(
                                mode="road",
                                geometry=geometry,
                                distance_m=route.get("distance", 0),
                                duration_s=route.get("duration"),
                                role="primary",
                            )
                        ],
                        obstacles_checked=all_checked,
                        blocked_obstacles=[],
                        iterations=iteration,
                        total_distance_m=route.get("distance", 0),
                        message=f"도로 경로 확정 (반복 {iteration}회, 교량/터널 검증 완료)",
                        metadata={
                            "bridges_checked": len(bridges),
                            "tunnels_checked": len(tunnels),
                            "osm_features": len(osm_items),
                        },
                    )

                last_blocked = blocked
                last_geometry = geometry
                last_distance = route.get("distance", 0)
                # 우회 지점은 현재 경로상 차단 1~3건만 반영 (과도한 경유점 방지)
                for obs in blocked[:3]:
                    detour_lat, detour_lon = offset_point(obs.lat, obs.lon, 90.0, 3000.0)
                    avoid_points.append((detour_lon, detour_lat))
                break  # 다음 iteration에서 우회 경유점 반영

        segments = []
        if last_geometry:
            segments = [
                RouteSegment(
                    mode="road",
                    geometry=last_geometry,
                    distance_m=last_distance,
                    role="primary",
                )
            ]

        return RouteResult(
            feasible=False,
            mode="road",
            segments=segments,
            obstacles_checked=all_checked,
            blocked_obstacles=last_blocked,
            iterations=max_iterations,
            total_distance_m=last_distance,
            message="최대 반복 횟수 내 통과 가능한 도로 경로를 찾지 못했습니다. 참고용 최근 경로를 표시합니다.",
        )

    @staticmethod
    def _build_coords(
        origin: Location,
        destination: Location,
        avoid_points: list[tuple[float, float]],
    ) -> list[tuple[float, float]]:
        coords: list[tuple[float, float]] = [(origin.lon, origin.lat)]
        coords.extend(avoid_points)
        coords.append((destination.lon, destination.lat))
        return coords
