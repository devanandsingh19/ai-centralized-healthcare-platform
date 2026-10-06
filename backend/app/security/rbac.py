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
    if not user:
        return False
    if hasattr(user, "roles") and user.roles:
        if any(role.name == role_name for role in user.roles if not getattr(role, "is_deleted", False)):
            return True
    if hasattr(user, "user_roles") and user.user_roles:
        return any(
            ur.role.name == role_name
            for ur in user.user_roles
            if not getattr(ur, "is_deleted", False) and ur.role and not getattr(ur.role, "is_deleted", False)
        )
    return False


def check_user_any_role(user: User, role_names: Sequence[str]) -> bool:
    """Check if the user has at least one of the specified roles."""
    if not user:
        return False
    target_roles = set(role_names)
    if hasattr(user, "roles") and user.roles:
        user_role_names = {role.name for role in user.roles if not getattr(role, "is_deleted", False)}
        if bool(user_role_names.intersection(target_roles)):
            return True
    if hasattr(user, "user_roles") and user.user_roles:
        user_role_names = {
            ur.role.name
            for ur in user.user_roles
            if not getattr(ur, "is_deleted", False) and ur.role and not getattr(ur.role, "is_deleted", False)
        }
        if bool(user_role_names.intersection(target_roles)):
            return True
    return False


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

    # 1. Check direct roles collection
    if hasattr(user, "roles") and user.roles:
        for role in user.roles:
            if getattr(role, "is_deleted", False):
                continue
            if hasattr(role, "permissions") and role.permissions:
                for perm in role.permissions:
                    if not getattr(perm, "is_deleted", False) and perm.resource == resource and perm.action == action:
                        return True
            if hasattr(role, "role_permissions") and role.role_permissions:
                for rp in role.role_permissions:
                    if (
                        not getattr(rp, "is_deleted", False)
                        and rp.permission
                        and not getattr(rp.permission, "is_deleted", False)
                        and rp.permission.resource == resource
                        and rp.permission.action == action
                    ):
                        return True

    # 2. Check user_roles association collection
    if hasattr(user, "user_roles") and user.user_roles:
        for ur in user.user_roles:
            if getattr(ur, "is_deleted", False) or not ur.role or getattr(ur.role, "is_deleted", False):
                continue
            role = ur.role
            if hasattr(role, "permissions") and role.permissions:
                for perm in role.permissions:
                    if not getattr(perm, "is_deleted", False) and perm.resource == resource and perm.action == action:
                        return True
            if hasattr(role, "role_permissions") and role.role_permissions:
                for rp in role.role_permissions:
                    if (
                        not getattr(rp, "is_deleted", False)
                        and rp.permission
                        and not getattr(rp.permission, "is_deleted", False)
                        and rp.permission.resource == resource
                        and rp.permission.action == action
                    ):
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


class RequireAdminRole:
    """FastAPI dependency: Requires platform administrator (super_admin or hospital_admin)."""

    def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        if not check_user_any_role(user, ["super_admin", "hospital_admin"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Requires administrator privileges (super_admin or hospital_admin)",
            )
        return user


class RequireDoctorRole:
    """FastAPI dependency: Requires doctor clinical role (or super_admin)."""

    def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        if not check_user_role(user, "doctor") and not check_user_role(user, "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Requires physician/doctor role",
            )
        return user


class RequireLabRole:
    """FastAPI dependency: Requires laboratory technician role (or super_admin)."""

    def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        if not check_user_role(user, "lab_technician") and not check_user_role(user, "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Requires laboratory technician role",
            )
        return user


class RequirePharmacyRole:
    """FastAPI dependency: Requires pharmacist clinical role (or super_admin)."""

    def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        if not check_user_role(user, "pharmacist") and not check_user_role(user, "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Requires pharmacist role",
            )
        return user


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
