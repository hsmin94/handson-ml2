from fastapi import APIRouter

from app.models.schemas import RouteRequest, RouteResponse, TransportMode
from app.services.rail_planner import RailRoutePlanner
from app.services.route_planner import RoadRoutePlanner

router = APIRouter(prefix="/routes", tags=["routes"])

DATA_SOURCES = [
    "OpenStreetMap (도로 네트워크, Overpass API)",
    "OSRM (도로 경로 탐색)",
    "FHWA National Bridge Inventory - NTAD (교량 하중/높이)",
    "FHWA National Tunnel Inventory - NTAD (터널 치수/하중)",
    "FRA North American Rail Network - NTAD (철도 네트워크)",
]


@router.post("/plan", response_model=RouteResponse)
async def plan_route(request: RouteRequest) -> RouteResponse:
    road_result = None
    rail_result = None

    if request.mode in (TransportMode.ROAD, TransportMode.BOTH):
        road_planner = RoadRoutePlanner()
        road_result = await road_planner.plan(
            request.port,
            request.destination,
            request.cargo,
            max_iterations=request.max_iterations,
        )

    if request.mode in (TransportMode.RAIL, TransportMode.BOTH):
        rail_planner = RailRoutePlanner()
        rail_result = await rail_planner.plan(
            request.port,
            request.destination,
            request.cargo,
            max_iterations=request.max_iterations,
        )

    return RouteResponse(road=road_result, rail=rail_result, data_sources=DATA_SOURCES)
