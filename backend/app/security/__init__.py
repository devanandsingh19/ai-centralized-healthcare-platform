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
    "DEFAULT_PERMISSIONS",
    "DEFAULT_ROLES",
    "ROLE_PERMISSIONS_MAP",
    "RequireAnyRole",
    "RequirePermission",
    "RequireRole",
    "check_user_any_role",
    "check_user_permission",
    "check_user_role",
    "create_access_token",
    "create_refresh_token",
    "decode_jwt_token",
    "get_current_active_user",
    "get_current_user",
    "get_user_permissions",
    "get_user_roles",
    "hash_password",
    "hash_token",
    "require_permission",
    "require_role",
    "reusable_oauth2",
    "seed_rbac_defaults",
    "verify_password",
]
