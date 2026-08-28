from fastapi import APIRouter

from app.models.schemas import RouteRequest, RouteResponse
from app.services.hybrid_planner import HybridRoutePlanner

router = APIRouter(prefix="/routes", tags=["routes"])


@router.post("/plan", response_model=RouteResponse)
async def plan_route(request: RouteRequest) -> RouteResponse:
    planner = HybridRoutePlanner()
    return await planner.plan(request)
