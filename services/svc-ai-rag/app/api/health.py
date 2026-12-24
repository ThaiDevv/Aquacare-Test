"""Health probe endpoints matching Java OOP-4 (/health/live and /health/ready)."""

from __future__ import annotations

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def health_live() -> JSONResponse:
    """Liveness probe: returns 200 UP while the process is running, independent of DB state."""
    return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "UP"})


@router.get("/health/ready")
async def health_ready(request: Request) -> JSONResponse:
    """Readiness probe: returns 200 UP only when DB connectivity succeeds, else 503 DOWN."""
    db_manager = request.app.state.db_manager
    if await db_manager.check_ready():
        return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "UP"})
    return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"status": "DOWN"})
