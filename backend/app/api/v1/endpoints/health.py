"""
Health check endpoints for system liveness and readiness monitoring.

Provides:
- GET /health: Lightweight liveness probe for load balancers
- GET /health/details: Extended readiness probe inspecting PostgreSQL and Redis connectivity
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.config import get_settings
from app.database import check_database_connection, check_redis_connection

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    """Response model for the basic health check."""

    status: str
    app_name: str
    version: str
    environment: str
    timestamp: str


class HealthDetailResponse(HealthResponse):
    """Extended health check including dependency statuses."""

    checks: dict[str, str]


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Liveness probe",
    description="Returns 200 if the application process is running.",
)
async def health_check() -> HealthResponse:
    """Basic health check — confirms the application service is alive."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get(
    "/health/details",
    response_model=HealthDetailResponse,
    summary="Readiness probe",
    description="Returns 200 if all core dependencies are healthy, or 503 if critical dependencies are unreachable.",
    responses={
        200: {"description": "All core services operational or degraded"},
        503: {"description": "Database connection unreachable"},
    },
)
async def health_check_detailed(response: Response) -> HealthDetailResponse:
    """
    Detailed health check — reports status of PostgreSQL database and Redis in-memory cache.

    If critical dependencies (database) are unreachable, sets HTTP status 503 Service Unavailable.
    """
    settings = get_settings()

    db_healthy = await check_database_connection()
    redis_healthy = await check_redis_connection()

    checks: dict[str, str] = {
        "database": "healthy" if db_healthy else "unreachable",
        "redis": "healthy" if redis_healthy else "unreachable",
    }

    overall_status = (
        "healthy" if (db_healthy and redis_healthy) else ("degraded" if db_healthy else "unhealthy")
    )

    if not db_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthDetailResponse(
        status=overall_status,
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc).isoformat(),
        checks=checks,
    )


@router.get(
    "/health/cache",
    summary="Cache performance and statistics probe",
    description="Returns cache operational metrics, hit/miss rates, and active backend.",
)
async def cache_stats() -> dict:
    """Return cache metrics and operational status."""
    from app.core.cache import get_cache_service

    stats = await get_cache_service().get_stats()
    return {
        "status": "healthy",
        "cache": stats,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

