"""
Health check endpoint.

Provides /health for liveness probes and /health/details for readiness probes.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings
from app.database import check_database_connection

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
    description="Returns 200 if the application is running.",
)
async def health_check() -> HealthResponse:
    """Basic health check — confirms the service is alive."""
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
    description="Returns 200 with dependency statuses.",
)
async def health_check_detailed() -> HealthDetailResponse:
    """
    Detailed health check — reports status of all core dependencies.
    """
    settings = get_settings()
    db_healthy = await check_database_connection()

    checks: dict[str, str] = {
        "database": "healthy" if db_healthy else "unreachable",
        "redis": "not_configured",
        "elasticsearch": "not_configured",
    }

    return HealthDetailResponse(
        status="healthy" if db_healthy else "degraded",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc).isoformat(),
        checks=checks,
    )
