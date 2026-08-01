"""Pydantic DTO schemas for Hospital management (domain alias for Organization)."""

from __future__ import annotations

from app.schemas.integration.organization import (
    OrganizationBase,
    OrganizationCreate,
    OrganizationPaginatedResponse,
    OrganizationRead,
    OrganizationUpdate,
)

# Aliases for domain naming consistency
HospitalBase = OrganizationBase
HospitalCreate = OrganizationCreate
HospitalUpdate = OrganizationUpdate
HospitalRead = OrganizationRead
HospitalPaginatedResponse = OrganizationPaginatedResponse

__all__ = [
    "HospitalBase",
    "HospitalCreate",
    "HospitalPaginatedResponse",
    "HospitalRead",
    "HospitalUpdate",
]
