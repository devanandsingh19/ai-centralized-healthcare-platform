"""
Database models package.

Contains SQLAlchemy ORM models organized by schema:
- security/ — User, Role, Permission, UserRole, RolePermission, RefreshToken, UserProfile, AuditLog
- integration/ — Organization (Hospital), Department, ConnectorType, OrganizationSettings
"""

from app.models.integration import (
    ConnectorType,
    Department,
    Hospital,
    Organization,
    OrganizationSettings,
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
    "ConnectorType",
    "Department",
    "Hospital",
    "Organization",
    "OrganizationSettings",
    "PasswordHistory",
    "Permission",
    "RefreshToken",
    "Role",
    "RolePermission",
    "User",
    "UserProfile",
    "UserRole",
]
