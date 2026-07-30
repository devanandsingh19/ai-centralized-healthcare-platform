"""
Security package — Authentication, Password Hashing, JWT, and RBAC.
"""

from app.security.auth import get_current_active_user, get_current_user, reusable_oauth2
from app.security.defaults import DEFAULT_PERMISSIONS, DEFAULT_ROLES, ROLE_PERMISSIONS_MAP
from app.security.jwt import create_access_token, create_refresh_token, decode_jwt_token, hash_token
from app.security.password import hash_password, verify_password
from app.security.rbac import (
    RequireAnyRole,
    RequirePermission,
    RequireRole,
    check_user_any_role,
    check_user_permission,
    check_user_role,
    get_user_permissions,
    get_user_roles,
    require_permission,
    require_role,
)
from app.security.seed import seed_rbac_defaults

__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_refresh_token",
    "decode_jwt_token",
    "hash_token",
    "reusable_oauth2",
    "get_current_user",
    "get_current_active_user",
    "DEFAULT_ROLES",
    "DEFAULT_PERMISSIONS",
    "ROLE_PERMISSIONS_MAP",
    "check_user_role",
    "check_user_any_role",
    "check_user_permission",
    "get_user_roles",
    "get_user_permissions",
    "RequirePermission",
    "RequireRole",
    "RequireAnyRole",
    "require_permission",
    "require_role",
    "seed_rbac_defaults",
]
