"""
Root API router.

Aggregates all versioned API routers and mounts them
under a common prefix.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.users import router as users_router

# ── Root router ──────────────────────────────────────────────
api_router = APIRouter()

# ── Health (accessible at /health & /health/details) ─────────
api_router.include_router(health_router)

# ── v1 Authentication endpoints (/api/v1/auth) ───────────────
api_router.include_router(auth_router, prefix="/api/v1")

# ── v1 User Management endpoints (/api/v1/users) ─────────────
api_router.include_router(users_router, prefix="/api/v1")
