"""
Integration DTO schemas package — Organization, Hospital, Department, ConnectorType, OrganizationSettings.
"""

from app.schemas.integration.connector_type import (
    ConnectorTypeBase,
    ConnectorTypeCreate,
    ConnectorTypePaginatedResponse,
    ConnectorTypeRead,
    ConnectorTypeUpdate,
)
from app.schemas.integration.department import (
    DepartmentBase,
    DepartmentCreate,
    DepartmentPaginatedResponse,
    DepartmentRead,
    DepartmentUpdate,
)
from app.schemas.integration.hospital import (
    HospitalBase,
    HospitalCreate,
    HospitalPaginatedResponse,
    HospitalRead,
    HospitalUpdate,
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
    "ConnectorTypeBase",
    "ConnectorTypeCreate",
    "ConnectorTypePaginatedResponse",
    "ConnectorTypeRead",
    "ConnectorTypeUpdate",
    "DepartmentBase",
    "DepartmentCreate",
    "DepartmentPaginatedResponse",
    "DepartmentRead",
    "DepartmentUpdate",
    "HospitalBase",
    "HospitalCreate",
    "HospitalPaginatedResponse",
    "HospitalRead",
    "HospitalUpdate",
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
