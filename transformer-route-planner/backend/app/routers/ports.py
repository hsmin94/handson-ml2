from fastapi import APIRouter, Query

from app.models.schemas import PortInfo
from app.services.port_catalog import load_ports, search_ports

router = APIRouter(prefix="/ports", tags=["ports"])


@router.get("", response_model=list[PortInfo])
async def list_ports(
    country: str | None = Query(default=None, description="국가 필터 (US, CA, MX)"),
    q: str | None = Query(default=None, description="항구명 검색"),
) -> list[PortInfo]:
    if country or q:
        return await search_ports(country=country, q=q)
    return await load_ports()
