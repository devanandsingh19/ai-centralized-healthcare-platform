"""
Database models package.

Contains SQLAlchemy ORM models organized by schema:
- security/ — User, Role, Permission, UserRole, RolePermission, RefreshToken, UserProfile, AuditLog
- integration/ — Organization (Hospital), Department, ConnectorType, OrganizationSettings, Connector, SyncJob
- core/ — Patient, MasterPatientIndex, PatientIdentifier, PatientAlias, PatientMergeHistory, PatientAddress, PatientContactInfo, PatientGuardian, PatientDemographicMetadata, Encounter, Visit, VisitType, EncounterParticipant, EncounterStatus
"""

from app.models.core import (
    Encounter,
    EncounterParticipant,
    EncounterStatus,
    MasterPatientIndex,
    Patient,
    PatientAddress,
    PatientAlias,
    PatientContactInfo,
    PatientDemographicMetadata,
    PatientGuardian,
    PatientIdentifier,
    PatientMergeHistory,
    Visit,
    VisitType,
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
    "Encounter",
    "EncounterParticipant",
    "EncounterStatus",
    "Hospital",
    "MasterPatientIndex",
    "Organization",
    "OrganizationSettings",
    "PasswordHistory",
    "Patient",
    "PatientAddress",
    "PatientAlias",
    "PatientContactInfo",
    "PatientDemographicMetadata",
    "PatientGuardian",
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
    "Visit",
    "VisitType",
]
