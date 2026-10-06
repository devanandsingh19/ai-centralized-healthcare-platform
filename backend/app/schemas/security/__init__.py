"""
Security DTO schemas package — User, Role, Permission, UserRole, RolePermission, UserProfile, Auth.
"""

from app.schemas.security.audit import (
    AuditLogPaginatedResponse,
    AuditLogRead,
)
from app.schemas.security.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    PasswordStrengthCheckRequest,
    PasswordStrengthResponse,
    RefreshTokenRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    SessionRead,
    TokenResponse,
    UserMeResponse,
    UserRegisterRequest,
    VerifyEmailRequest,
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
    "AuditLogPaginatedResponse",
    "AuditLogRead",
    "ChangePasswordRequest",
    "ForgotPasswordRequest",
    "LoginRequest",
    "LogoutRequest",
    "PasswordStrengthCheckRequest",
    "PasswordStrengthResponse",
    "PermissionBase",
    "PermissionCreate",
    "PermissionRead",
    "PermissionUpdate",
    "ProfilePictureUploadResponse",
    "RefreshTokenRequest",
    "ResendVerificationRequest",
    "ResetPasswordRequest",
    "RoleBase",
    "RoleCreate",
    "RolePermissionBase",
    "RolePermissionCreate",
    "RolePermissionRead",
    "RoleRead",
    "RoleUpdate",
    "SessionRead",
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
    "UserRegisterRequest",
    "UserRoleAssignRequest",
    "UserRoleBase",
    "UserRoleCreate",
    "UserRoleRead",
    "UserRoleRemoveRequest",
    "UserUpdate",
    "VerifyEmailRequest",
]
