from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import ports, routes

app = FastAPI(
    title="Transformer Route Planner",
    description="한국→북미 전력변압기 육상 운송 경로 조사 API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ports.router, prefix="/api")
app.include_router(routes.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}
