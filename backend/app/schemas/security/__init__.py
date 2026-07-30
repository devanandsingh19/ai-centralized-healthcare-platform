"""
Security DTO schemas package — User, Role, Permission, UserRole, RolePermission, Auth.
"""

from app.schemas.security.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserMeResponse,
)
from app.schemas.security.permission import (
    PermissionBase,
    PermissionCreate,
    PermissionRead,
    PermissionUpdate,
)
from app.schemas.security.role import (
    RoleBase,
    RoleCreate,
    RoleRead,
    RoleUpdate,
)
from app.schemas.security.role_permission import (
    RolePermissionBase,
    RolePermissionCreate,
    RolePermissionRead,
)
from app.schemas.security.user import (
    UserBase,
    UserCreate,
    UserRead,
    UserUpdate,
)
from app.schemas.security.user_role import (
    UserRoleBase,
    UserRoleCreate,
    UserRoleRead,
)

__all__ = [
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserRead",
    "RoleBase",
    "RoleCreate",
    "RoleUpdate",
    "RoleRead",
    "PermissionBase",
    "PermissionCreate",
    "PermissionUpdate",
    "PermissionRead",
    "UserRoleBase",
    "UserRoleCreate",
    "UserRoleRead",
    "RolePermissionBase",
    "RolePermissionCreate",
    "RolePermissionRead",
    "LoginRequest",
    "TokenResponse",
    "RefreshTokenRequest",
    "LogoutRequest",
    "UserMeResponse",
]
