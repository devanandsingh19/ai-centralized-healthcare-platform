"""
Integration DTO schemas package — Organization, Department, OrganizationSettings.
"""

from app.schemas.integration.department import (
    DepartmentBase,
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
)
from app.schemas.integration.organization import (
    OrganizationBase,
    OrganizationCreate,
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
    "DepartmentRead",
    "DepartmentUpdate",
    "OrganizationBase",
    "OrganizationCreate",
    "OrganizationRead",
    "OrganizationSettingsBase",
    "OrganizationSettingsCreate",
    "OrganizationSettingsRead",
    "OrganizationSettingsUpdate",
    "OrganizationUpdate",
]
