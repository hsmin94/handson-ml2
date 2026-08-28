from fastapi import APIRouter

from app.data.ports import PORTS
from app.models.schemas import PortInfo

router = APIRouter(prefix="/ports", tags=["ports"])


@router.get("", response_model=list[PortInfo])
async def list_ports() -> list[PortInfo]:
    return PORTS
