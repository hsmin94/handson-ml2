"""Rail route planning using FRA North American Rail Network (NARN)."""

from __future__ import annotations

import networkx as nx

from app.models.schemas import CargoSpec, Location, RouteResult, RouteSegment
from app.services.arcgis_client import ArcGISClient
from app.services.geo_utils import bbox_from_coords, haversine_m


class RailRoutePlanner:
    """Build a local rail graph from NARN and find shortest path."""

    def __init__(self):
        self.arcgis = ArcGISClient()

    async def plan(
        self,
        origin: Location,
        destination: Location,
        cargo: CargoSpec,
        max_iterations: int = 3,
        *,
        include_access_legs: bool = True,
    ) -> RouteResult:
        direct_bbox = bbox_from_coords(
            [[origin.lon, origin.lat], [destination.lon, destination.lat]],
            buffer_m=25000,
        )

        lines = await self.arcgis.query_rail_lines(direct_bbox)
        nodes = await self.arcgis.query_rail_nodes(direct_bbox)

        if not lines:
            return RouteResult(
                feasible=False,
                mode="rail",
                segments=[],
                obstacles_checked=[],
                blocked_obstacles=[],
                iterations=0,
                total_distance_m=0,
                message="해당 구간 NARN 철도 데이터를 찾을 수 없습니다.",
            )

        node_coords: dict[str, tuple[float, float]] = {}
        for feat in nodes:
            attrs = feat.get("attributes", {})
            geom = feat.get("geometry", {})
            node_id = str(attrs.get("FRANODE") or attrs.get("OBJECTID", ""))
            if geom.get("x") is not None:
                node_coords[node_id] = (geom["y"], geom["x"])

        graph: nx.Graph = nx.Graph()
        line_geometries: dict[tuple[str, str], list[list[float]]] = {}

        for feat in lines:
            attrs = feat.get("attributes", {})
            from_node = str(attrs.get("FRFRANODE", ""))
            to_node = str(attrs.get("TOFRANODE", ""))
            if not from_node or not to_node:
                continue

            paths = feat.get("geometry", {}).get("paths", [])
            if not paths or not paths[0]:
                continue
            path = paths[0]
            coords = [[p[0], p[1]] for p in path]

            length_m = 0.0
            for i in range(len(coords) - 1):
                length_m += haversine_m(coords[i][1], coords[i][0], coords[i + 1][1], coords[i + 1][0])

            if from_node not in node_coords and coords:
                node_coords[from_node] = (coords[0][1], coords[0][0])
            if to_node not in node_coords and coords:
                node_coords[to_node] = (coords[-1][1], coords[-1][0])

            graph.add_edge(from_node, to_node, weight=max(length_m, 1.0), coords=coords)
            line_geometries[(from_node, to_node)] = coords
            line_geometries[(to_node, from_node)] = list(reversed(coords))

        if graph.number_of_edges() == 0:
            return RouteResult(
                feasible=False,
                mode="rail",
                segments=[],
                obstacles_checked=[],
                blocked_obstacles=[],
                iterations=0,
                total_distance_m=0,
                message="철도 네트워크 그래프를 구성할 수 없습니다.",
            )

        start_node = self._nearest_node(node_coords, origin.lat, origin.lon)
        end_node = self._nearest_node(node_coords, destination.lat, destination.lon)

        if not start_node or not end_node:
            return RouteResult(
                feasible=False,
                mode="rail",
                segments=[],
                obstacles_checked=[],
                blocked_obstacles=[],
                iterations=0,
                total_distance_m=0,
                message="출발/도착지 인근 철도 노드를 찾을 수 없습니다.",
            )

        try:
            path_nodes = nx.shortest_path(graph, start_node, end_node, weight="weight")
        except nx.NetworkXNoPath:
            return RouteResult(
                feasible=False,
                mode="rail",
                segments=[],
                obstacles_checked=[],
                blocked_obstacles=[],
                iterations=1,
                total_distance_m=0,
                message="NARN 네트워크상 철도 연결 경로가 없습니다. 환적/전용선 확인 필요.",
            )

        start_lat, start_lon = node_coords[start_node]
        end_lat, end_lon = node_coords[end_node]

        geometry: list[list[float]] = []
        total_distance = 0.0

        if include_access_legs:
            geometry.append([origin.lon, origin.lat])
            total_distance += haversine_m(origin.lat, origin.lon, start_lat, start_lon)

        for i in range(len(path_nodes) - 1):
            a, b = path_nodes[i], path_nodes[i + 1]
            seg_coords = line_geometries.get((a, b), [])
            if seg_coords:
                geometry.extend(seg_coords)
                total_distance += graph[a][b]["weight"]
            else:
                ca, cb = node_coords.get(a), node_coords.get(b)
                if ca and cb:
                    geometry.append([ca[1], ca[0]])
                    geometry.append([cb[1], cb[0]])

        if include_access_legs:
            geometry.append([destination.lon, destination.lat])
            total_distance += haversine_m(end_lat, end_lon, destination.lat, destination.lon)

        access_note = (
            " (항구·사이트 접근은 별도 도로 보조 구간)"
            if not include_access_legs
            else ""
        )

        return RouteResult(
            feasible=True,
            mode="rail",
            segments=[
                RouteSegment(
                    mode="rail",
                    geometry=geometry,
                    distance_m=total_distance,
                    role="primary",
                )
            ],
            obstacles_checked=[],
            blocked_obstacles=[],
            iterations=1,
            total_distance_m=total_distance,
            message=(
                f"NARN 철도 주운송 경로{access_note} "
                "(철도 교량/터널 세부 제한은 현장 실사 필요)"
            ),
            metadata={
                "rail_nodes": graph.number_of_nodes(),
                "rail_edges": graph.number_of_edges(),
                "rail_start": {"lat": start_lat, "lon": start_lon},
                "rail_end": {"lat": end_lat, "lon": end_lon},
                "port_to_rail_m": haversine_m(origin.lat, origin.lon, start_lat, start_lon),
                "rail_to_site_m": haversine_m(end_lat, end_lon, destination.lat, destination.lon),
                "cargo_note": (
                    f"화물 {cargo.weight_kg/1000:.1f}t, "
                    f"{cargo.length_m}x{cargo.width_m}x{cargo.height_m}m"
                ),
            },
        )

    @staticmethod
    def _nearest_node(
        node_coords: dict[str, tuple[float, float]], lat: float, lon: float
    ) -> str | None:
        best_id = None
        best_dist = float("inf")
        for node_id, (nlat, nlon) in node_coords.items():
            d = haversine_m(lat, lon, nlat, nlon)
            if d < best_dist:
                best_dist = d
                best_id = node_id
        if best_dist > 50000:
            return None
        return best_id
