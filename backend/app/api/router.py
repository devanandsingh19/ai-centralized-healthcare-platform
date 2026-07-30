"""
Root API router.

Aggregates all versioned API routers and mounts them
under a common prefix.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router

# ── Root router ──────────────────────────────────────────────
api_router = APIRouter()

# ── Health (no version prefix — accessible at /health) ───────
api_router.include_router(health_router)

# ── v1 endpoints (future sprints) ────────────────────────────
# api_router.include_router(auth_router,         prefix="/api/v1/auth",         tags=["Authentication"])
# api_router.include_router(patients_router,     prefix="/api/v1/patients",     tags=["Patients"])
# api_router.include_router(doctors_router,      prefix="/api/v1/doctors",      tags=["Doctors"])
# api_router.include_router(hospitals_router,    prefix="/api/v1/hospitals",    tags=["Hospitals"])
# api_router.include_router(connectors_router,   prefix="/api/v1/connectors",   tags=["Integration"])
# api_router.include_router(ai_router,           prefix="/api/v1/ai",           tags=["AI"])
# api_router.include_router(documents_router,    prefix="/api/v1/documents",    tags=["Documents"])
# api_router.include_router(research_router,     prefix="/api/v1/research",     tags=["Research"])
# api_router.include_router(admin_router,        prefix="/api/v1/admin",        tags=["Administration"])
