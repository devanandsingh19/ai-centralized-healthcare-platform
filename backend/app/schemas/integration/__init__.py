"""
Integration DTO schemas package — Organization, Hospital, Department, ConnectorType, OrganizationSettings.
"""

from app.schemas.integration.connector import (
    ConnectorBase,
    ConnectorConfigRead,
    ConnectorConfigUpdate,
    ConnectorCreate,
    ConnectorHealthRead,
    ConnectorPaginatedResponse,
    ConnectorRead,
    ConnectorUpdate,
    TestConnectionResult,
)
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
from app.schemas.integration.sync import (
    SyncHistoryPaginatedResponse,
    SyncJobRead,
    SyncJobTriggerRequest,
    SyncStatusResponse,
)

__all__ = [
    "ConnectorBase",
    "ConnectorConfigRead",
    "ConnectorConfigUpdate",
    "ConnectorCreate",
    "ConnectorHealthRead",
    "ConnectorPaginatedResponse",
    "ConnectorRead",
    "ConnectorTypeBase",
    "ConnectorTypeCreate",
    "ConnectorTypePaginatedResponse",
    "ConnectorTypeRead",
    "ConnectorTypeUpdate",
    "ConnectorUpdate",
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
    "SyncHistoryPaginatedResponse",
    "SyncJobRead",
    "SyncJobTriggerRequest",
    "SyncStatusResponse",
    "TestConnectionResult",
]
