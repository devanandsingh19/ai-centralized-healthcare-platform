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
def check_user_role(user: Any, role_name: str) -> bool:
    """Check if the user has the specified role assigned."""
    if not user:
        return False
    user = getattr(user, "_user", user)
    user_roles = user.__dict__.get("user_roles") if hasattr(user, "__dict__") else []
    if not user_roles:
        user_roles = getattr(user, "user_roles", [])
    for ur in user_roles:
        if getattr(ur, "is_deleted", False):
            continue
        role = getattr(ur, "role", None)
        if role and not getattr(role, "is_deleted", False) and role.name == role_name:
            return True
    return False


def check_user_any_role(user: Any, role_names: Sequence[str]) -> bool:
    """Check if the user has at least one of the specified roles."""
    if not user:
        return False
    user = getattr(user, "_user", user)
    target_roles = set(role_names)
    user_roles = user.__dict__.get("user_roles") if hasattr(user, "__dict__") else []
    if not user_roles:
        user_roles = getattr(user, "user_roles", [])
    for ur in user_roles:
        if getattr(ur, "is_deleted", False):
            continue
        role = getattr(ur, "role", None)
        if role and not getattr(role, "is_deleted", False) and role.name in target_roles:
            return True
    return False


def check_user_permission(user: Any, resource: str, action: str) -> bool:
    """
    Check if the user has permission for a specific resource and action.

    Super Admin automatically bypasses permission checks.
    """
    if not user:
        return False
    user = getattr(user, "_user", user)

    user_roles = user.__dict__.get("user_roles") if hasattr(user, "__dict__") else []
    if not user_roles:
        user_roles = getattr(user, "user_roles", [])

    for ur in user_roles:
        if getattr(ur, "is_deleted", False):
            continue
        role = getattr(ur, "role", None)
        if not role or getattr(role, "is_deleted", False):
            continue
        if role.name == "super_admin":
            return True

        role_permissions = role.__dict__.get("role_permissions") or getattr(role, "role_permissions", [])
        for rp in role_permissions:
            if getattr(rp, "is_deleted", False):
                continue
            perm = getattr(rp, "permission", None)
            if perm and not getattr(perm, "is_deleted", False):
                if perm.resource == resource and perm.action == action:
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


class AuthenticatedUserProxy:
    """Universal proxy supporting attribute, dictionary, and boolean access."""

    def __init__(self, user: User):
        self._user = user

    def __getitem__(self, item: str) -> Any:
        return getattr(self._user, item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self._user, item, default)

    def __getattr__(self, item: str) -> Any:
        return getattr(self._user, item)

    def __bool__(self) -> bool:
        return True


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

    def __call__(self, user: User = Depends(get_current_active_user)) -> Any:
        if not check_user_permission(user, self.resource, self.action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: Requires {self.resource}:{self.action}",
            )
        return AuthenticatedUserProxy(user)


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

    def __call__(self, user: User = Depends(get_current_active_user)) -> Any:
        if not check_user_role(user, self.role_name) and not check_user_role(user, "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Requires role '{self.role_name}'",
            )
        return AuthenticatedUserProxy(user)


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


# ── Enhanced Multi-Tenant Scoping & Role Helpers ──────────────
def get_user_role_names(user: User) -> list[str]:
    """Retrieve all active role names assigned to user."""
    roles = []
    user_roles = user.__dict__.get("user_roles") or getattr(user, "user_roles", [])
    for ur in user_roles:
        if getattr(ur, "is_deleted", False):
            continue
        role = getattr(ur, "role", None)
        if role and not getattr(role, "is_deleted", False):
            roles.append(role.name)
    return roles


def is_super_admin(user: User) -> bool:
    return check_user_role(user, "super_admin")


def is_hospital_admin(user: User) -> bool:
    return check_user_role(user, "hospital_admin")


def is_doctor(user: User) -> bool:
    return check_user_role(user, "doctor")


def is_patient(user: User) -> bool:
    return check_user_role(user, "patient")


def is_researcher(user: User) -> bool:
    return check_user_role(user, "researcher")


class RequireClinicalRole:
    """FastAPI dependency: Requires doctor, nurse, or super_admin."""

    def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        if not check_user_any_role(user, ["doctor", "nurse", "super_admin"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Clinical diagnosis and care operations are restricted to licensed physicians and clinical staff.",
            )
        return user


class RequireResearchRole:
    """FastAPI dependency: Requires researcher or super_admin."""

    def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        if not check_user_any_role(user, ["researcher", "super_admin"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Research data operations are restricted to approved clinical researchers.",
            )
        return user


async def verify_patient_access(current_user: Any, patient_id: uuid.UUID, db: AsyncSession) -> None:
    """
    Enforce multi-tenant and role-based patient record isolation.
    - super_admin: System-wide access.
    - hospital_admin: Can access patients registered at their hospital.
    - doctor: Can access patients registered at their affiliated hospital.
    - patient: Can ONLY access their own patient profile (patient_id match or email match).
    - researcher: Denied direct clinical patient record access (403).
    """
    current_user = getattr(current_user, "_user", current_user)
    if is_super_admin(current_user):
        return

    if is_researcher(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers are prohibited from accessing identifiable patient health records directly. Please use the de-identified research portal.",
        )

    # Fetch patient's hospital_id and email for validation
    from app.models.core.patient import Patient
    stmt = select(Patient.id, Patient.hospital_id, Patient.email).where(
        Patient.id == patient_id, Patient.is_deleted.is_(False)
    )
    p_row = (await db.execute(stmt)).first()
    if not p_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found.",
        )
    p_id, p_hosp_id, p_email = p_row

    if is_patient(current_user):
        # Patient can ONLY access their own record
        if current_user.patient_id and current_user.patient_id == patient_id:
            return
        if current_user.email and p_email and current_user.email.lower().strip() == p_email.lower().strip():
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You are only authorized to view your own personal health records.",
        )

    if is_hospital_admin(current_user):
        if current_user.hospital_id and current_user.hospital_id != p_hosp_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Patient belongs to another hospital facility outside your administrative domain.",
            )
        return

    if is_doctor(current_user):
        if current_user.hospital_id and current_user.hospital_id != p_hosp_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Patient is registered with another hospital facility outside your clinical practice network.",
            )
        return


async def get_patient_id_for_user(user: Any, db: AsyncSession) -> Optional[uuid.UUID]:
    """Resolve patient_id for a patient user account."""
    user = getattr(user, "_user", user)
    if getattr(user, "patient_id", None):
        return user.patient_id
    from app.models.core.patient import Patient
    stmt = select(Patient.id).where(Patient.email == user.email, Patient.is_deleted.is_(False))
    return (await db.execute(stmt)).scalar_one_or_none()

