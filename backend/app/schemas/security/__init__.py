"""
Security DTO schemas package — User, Role, Permission, UserRole, RolePermission, UserProfile, Auth.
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
    AdminResetPasswordRequest,
    UserBase,
    UserCreate,
    UserPaginatedResponse,
    UserRead,
    UserRoleAssignRequest,
    UserRoleRemoveRequest,
    UserUpdate,
)
from app.schemas.security.user_profile import (
    ProfilePictureUploadResponse,
    UserPreferencesRead,
    UserPreferencesUpdate,
    UserProfileBase,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
)
from app.schemas.security.user_role import (
    UserRoleBase,
    UserRoleCreate,
    UserRoleRead,
)

__all__ = [
    "AdminResetPasswordRequest",
    "LoginRequest",
    "LogoutRequest",
    "PermissionBase",
    "PermissionCreate",
    "PermissionRead",
    "PermissionUpdate",
    "ProfilePictureUploadResponse",
    "RefreshTokenRequest",
    "RoleBase",
    "RoleCreate",
    "RolePermissionBase",
    "RolePermissionCreate",
    "RolePermissionRead",
    "RoleRead",
    "RoleUpdate",
    "TokenResponse",
    "UserBase",
    "UserCreate",
    "UserMeResponse",
    "UserPaginatedResponse",
    "UserPreferencesRead",
    "UserPreferencesUpdate",
    "UserProfileBase",
    "UserProfileCreate",
    "UserProfileRead",
    "UserProfileUpdate",
    "UserRead",
    "UserRoleAssignRequest",
    "UserRoleBase",
    "UserRoleCreate",
    "UserRoleRead",
    "UserRoleRemoveRequest",
    "UserUpdate",
]
