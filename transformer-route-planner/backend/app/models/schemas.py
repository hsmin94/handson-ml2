from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TransportMode(str, Enum):
    ROAD = "road"
    RAIL = "rail"
    BOTH = "both"


class Location(BaseModel):
    lat: float = Field(..., ge=-90, le=90, description="위도")
    lon: float = Field(..., ge=-180, le=180, description="경도")
    name: str | None = None


class CargoSpec(BaseModel):
    weight_kg: float = Field(..., gt=0, description="총 중량 (kg)")
    width_m: float = Field(..., gt=0, description="가로 (m)")
    length_m: float = Field(..., gt=0, description="세로/길이 (m)")
    height_m: float = Field(..., gt=0, description="높이 (m)")


class RouteRequest(BaseModel):
    port: Location = Field(..., description="한국 출발 선박 도착 항구")
    destination: Location = Field(..., description="최종 설치 사이트")
    cargo: CargoSpec
    mode: TransportMode = TransportMode.BOTH
    max_iterations: int = Field(default=8, ge=1, le=20)


class ObstacleType(str, Enum):
    BRIDGE_WEIGHT = "bridge_weight"
    BRIDGE_HEIGHT = "bridge_height"
    TUNNEL_HEIGHT = "tunnel_height"
    TUNNEL_WIDTH = "tunnel_width"
    TUNNEL_WEIGHT = "tunnel_weight"
    OSM_RESTRICTION = "osm_restriction"


class Obstacle(BaseModel):
    type: ObstacleType
    name: str
    lat: float
    lon: float
    reason: str
    limit_value: float | None = None
    required_value: float | None = None
    source: str
    passed: bool = False


class RouteSegment(BaseModel):
    mode: str
    geometry: list[list[float]]  # [[lon, lat], ...]
    distance_m: float
    duration_s: float | None = None
    role: str | None = None  # primary | drayage_port | drayage_site | auxiliary


class RouteResult(BaseModel):
    feasible: bool
    mode: str
    segments: list[RouteSegment]
    obstacles_checked: list[Obstacle]
    blocked_obstacles: list[Obstacle]
    iterations: int
    total_distance_m: float
    message: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class RouteResponse(BaseModel):
    road: RouteResult | None = None
    rail: RouteResult | None = None
    data_sources: list[str]
    strategy: str | None = None


class PortInfo(BaseModel):
    id: str
    name: str
    name_ko: str
    lat: float
    lon: float
    country: str
    state: str | None = None
    gross_tons: float | None = None
