"""
Role Based Access Control (RBAC) Module.

Provides:
- Permission & role checking utilities
- Async database queries for user roles & permissions
- FastAPI dependency classes (RequirePermission, RequireRole, RequireAnyRole)
- Function access control decorators
"""

from __future__ import annotations

import functools
import uuid
from collections.abc import Callable, Sequence
from typing import Any

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security import Permission, Role, RolePermission, User, UserRole
from app.security.auth import get_current_active_user


# ── Permission & Role Utilities ────────────────────────────────
def check_user_role(user: User, role_name: str) -> bool:
    """Check if the user has the specified role assigned."""
    if not user or not hasattr(user, "roles"):
        return False
    return any(role.name == role_name for role in user.roles if not role.is_deleted)


def check_user_any_role(user: User, role_names: Sequence[str]) -> bool:
    """Check if the user has at least one of the specified roles."""
    if not user or not hasattr(user, "roles"):
        return False
    user_role_names = {role.name for role in user.roles if not role.is_deleted}
    return bool(user_role_names.intersection(set(role_names)))


def check_user_permission(user: User, resource: str, action: str) -> bool:
    """
    Check if the user has permission for a specific resource and action.

    Super Admin automatically bypasses permission checks.
    """
    if not user:
        return False

    # Super admin bypass
    if check_user_role(user, "super_admin"):
        return True

    if not hasattr(user, "roles"):
        return False

    for role in user.roles:
        if role.is_deleted:
            continue
        if hasattr(role, "permissions"):
            for perm in role.permissions:
                if not perm.is_deleted and perm.resource == resource and perm.action == action:
                    return True
    return False


# ── Async Database Utility Queries ────────────────────────────
async def get_user_roles(session: AsyncSession, user_id: uuid.UUID) -> list[Role]:
    """Retrieve all active roles assigned to a user from database."""
    stmt = (
        select(Role)
        .join(UserRole, Role.id == UserRole.role_id)
        .where(
            UserRole.user_id == user_id,
            UserRole.is_deleted.is_(False),
            Role.is_deleted.is_(False),
        )
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_user_permissions(session: AsyncSession, user_id: uuid.UUID) -> list[Permission]:
    """Retrieve all distinct active permissions assigned to a user through their roles."""
    stmt = (
        select(Permission)
        .distinct()
        .join(RolePermission, Permission.id == RolePermission.permission_id)
        .join(Role, RolePermission.role_id == Role.id)
        .join(UserRole, Role.id == UserRole.role_id)
        .where(
            UserRole.user_id == user_id,
            UserRole.is_deleted.is_(False),
            Role.is_deleted.is_(False),
            RolePermission.is_deleted.is_(False),
            Permission.is_deleted.is_(False),
        )
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


# ── FastAPI Authorization Dependency Classes ───────────────────
class RequirePermission:
    """
    FastAPI dependency enforcement for granular permissions.

    Usage:
        @router.get("/patients", dependencies=[Depends(RequirePermission("patient", "read"))])
        async def list_patients():
            ...
    """

    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action

    def __call__(self, user: User = Depends(get_current_active_user)) -> bool:
        if not check_user_permission(user, self.resource, self.action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: Requires {self.resource}:{self.action}",
            )
        return True


class RequireRole:
    """
    FastAPI dependency enforcement for specific roles.

    Usage:
        @router.post("/hospitals", dependencies=[Depends(RequireRole("super_admin"))])
        async def create_hospital():
            ...
    """

    def __init__(self, role_name: str):
        self.role_name = role_name

    def __call__(self, user: User = Depends(get_current_active_user)) -> bool:
        if not check_user_role(user, self.role_name) and not check_user_role(user, "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Requires role '{self.role_name}'",
            )
        return True


class RequireAnyRole:
    """
    FastAPI dependency enforcement for multiple acceptable roles.

    Usage:
        @router.get("/records", dependencies=[Depends(RequireAnyRole(["doctor", "nurse"]))])
        async def view_records():
            ...
    """

    def __init__(self, role_names: list[str]):
        self.role_names = role_names

    def __call__(self, user: User = Depends(get_current_active_user)) -> bool:
        if not check_user_any_role(user, self.role_names) and not check_user_role(
            user, "super_admin"
        ):
            roles_str = ", ".join(self.role_names)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Requires one of roles [{roles_str}]",
            )
        return True


# ── Access Control Function Decorators ─────────────────────────
def require_permission(resource: str, action: str) -> Callable[..., Any]:
    """Decorator to enforce permission check on standalone functions."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(user: User, *args: Any, **kwargs: Any) -> Any:
            if not check_user_permission(user, resource, action):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: Requires {resource}:{action}",
                )
            return func(user, *args, **kwargs)

        return wrapper

    return decorator


def require_role(role_name: str) -> Callable[..., Any]:
    """Decorator to enforce role check on standalone functions."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(user: User, *args: Any, **kwargs: Any) -> Any:
            if not check_user_role(user, role_name) and not check_user_role(user, "super_admin"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied: Requires role '{role_name}'",
                )
            return func(user, *args, **kwargs)

        return wrapper

    return decorator
