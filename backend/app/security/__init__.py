"""
Security module — RBAC checking, authorization dependencies, decorators, defaults, and seed utilities.
"""

from app.security.defaults import DEFAULT_PERMISSIONS, DEFAULT_ROLES, ROLE_PERMISSIONS_MAP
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
