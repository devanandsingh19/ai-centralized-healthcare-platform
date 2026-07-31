"""
Integration DTO schemas package — Organization, Department, OrganizationSettings.
"""

from app.schemas.integration.department import (
    DepartmentBase,
    DepartmentCreate,
    DepartmentPaginatedResponse,
    DepartmentRead,
    DepartmentUpdate,
)
from app.schemas.integration.organization import (
    OrganizationBase,
    OrganizationCreate,
    OrganizationPaginatedResponse,
    OrganizationRead,
    OrganizationUpdate,
)
from app.schemas.integration.organization_settings import (
    OrganizationSettingsBase,
    OrganizationSettingsCreate,
    OrganizationSettingsRead,
    OrganizationSettingsUpdate,
)

__all__ = [
    "DepartmentBase",
    "DepartmentCreate",
    "DepartmentPaginatedResponse",
    "DepartmentRead",
    "DepartmentUpdate",
    "OrganizationBase",
    "OrganizationCreate",
    "OrganizationPaginatedResponse",
    "OrganizationRead",
    "OrganizationSettingsBase",
    "OrganizationSettingsCreate",
    "OrganizationSettingsRead",
    "OrganizationSettingsUpdate",
    "OrganizationUpdate",
]
