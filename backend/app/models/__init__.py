"""
Database models package.

Contains SQLAlchemy ORM models organized by schema:
- security/ — User, Role, Permission, UserRole, RolePermission, RefreshToken, UserProfile, AuditLog
- integration/ — Organization (Hospital), Department, ConnectorType, OrganizationSettings, Connector, SyncJob
- core/ — Patient, MasterPatientIndex, PatientIdentifier, PatientAlias, PatientMergeHistory
"""

from app.models.core import (
    MasterPatientIndex,
    Patient,
    PatientAlias,
    PatientIdentifier,
    PatientMergeHistory,
)
from app.models.integration import (
    Connector,
    ConnectorType,
    Department,
    Hospital,
    Organization,
    OrganizationSettings,
    SyncJob,
)
from app.models.security import (
    AuditLog,
    PasswordHistory,
    Permission,
    RefreshToken,
    Role,
    RolePermission,
    User,
    UserProfile,
    UserRole,
)

__all__ = [
    "AuditLog",
    "Connector",
    "ConnectorType",
    "Department",
    "Hospital",
    "MasterPatientIndex",
    "Organization",
    "OrganizationSettings",
    "PasswordHistory",
    "Patient",
    "PatientAlias",
    "PatientIdentifier",
    "PatientMergeHistory",
    "Permission",
    "RefreshToken",
    "Role",
    "RolePermission",
    "SyncJob",
    "User",
    "UserProfile",
    "UserRole",
]
