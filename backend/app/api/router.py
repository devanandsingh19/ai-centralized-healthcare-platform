"""
Root API router.

Aggregates all versioned API routers and mounts them
under a common prefix.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.connectors import router as connectors_router
from app.api.v1.endpoints.departments import router as departments_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.hospitals import router as hospitals_router
from app.api.v1.endpoints.mpi import router as mpi_router
from app.api.v1.endpoints.organizations import router as organizations_router
from app.api.v1.endpoints.patients import router as patients_router
from app.api.v1.endpoints.profile import router as profile_router
from app.api.v1.endpoints.sync import router as sync_router
from app.api.v1.endpoints.timeline import router as timeline_router
from app.api.v1.endpoints.users import router as users_router

# ── Root router ──────────────────────────────────────────────
api_router = APIRouter()

# ── Health (accessible at /health & /health/details) ─────────
api_router.include_router(health_router)

# ── v1 Authentication endpoints (/api/v1/auth) ───────────────
api_router.include_router(auth_router, prefix="/api/v1")

# ── v1 User Management endpoints (/api/v1/users) ─────────────
api_router.include_router(users_router, prefix="/api/v1")

# ── v1 User Profile endpoints (/api/v1/profile) ──────────────
api_router.include_router(profile_router, prefix="/api/v1")

# ── v1 Organization Management endpoints (/api/v1/organizations) ─
api_router.include_router(organizations_router, prefix="/api/v1")

# ── v1 Department Management endpoints (/api/v1/departments) ─────
api_router.include_router(departments_router, prefix="/api/v1")

# ── v1 Hospital Management endpoints (/api/v1/hospitals) ─────────
api_router.include_router(hospitals_router, prefix="/api/v1")

# ── v1 Patient Management endpoints (/api/v1/patients) ─────────
api_router.include_router(patients_router, prefix="/api/v1")

# ── v1 Master Patient Index / Matching endpoints (/api/v1/mpi) ───
api_router.include_router(mpi_router, prefix="/api/v1")

# ── v1 Patient Timeline endpoints (/api/v1/patients/{id}/timeline) ─
api_router.include_router(timeline_router, prefix="/api/v1")

# ── v1 Connector Management endpoints (/api/v1/connectors) ───────
api_router.include_router(connectors_router, prefix="/api/v1")

# ── v1 Synchronization Operations endpoints (/api/v1/sync) ───────
api_router.include_router(sync_router, prefix="/api/v1")
