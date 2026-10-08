"""
User Management API Endpoints.

Provides complete administrative and user management CRUD operations:
- POST   /api/v1/users                       (Create User)
- GET    /api/v1/users                       (List Users with pagination, filtering & sorting)
- GET    /api/v1/users/search                (Search Users by query)
- GET    /api/v1/users/{user_id}             (Get User by ID)
- PUT    /api/v1/users/{user_id}             (Update User profile)
- DELETE /api/v1/users/{user_id}             (Soft Delete User)
- POST   /api/v1/users/{user_id}/roles       (Assign Roles)
- DELETE /api/v1/users/{user_id}/roles       (Remove Roles)
- POST   /api/v1/users/{user_id}/reset-password (Admin Password Reset)
- POST   /api/v1/users/{user_id}/enable      (Enable User Account)
- POST   /api/v1/users/{user_id}/disable     (Disable User Account)
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.security import Role, User, UserRole
from app.schemas.security import (
    AdminResetPasswordRequest,
    UserCreate,
    UserPaginatedResponse,
    UserRead,
    UserRoleAssignRequest,
    UserRoleRemoveRequest,
    UserUpdate,
)
from app.security import (
    RequirePermission,
    get_current_active_user,
    hash_password,
)
from app.security.rbac import (
    is_hospital_admin,
    is_super_admin,
)
from app.services.audit import log_audit_event

logger = logging.getLogger("app.api.v1.users")

router = APIRouter(prefix="/users", tags=["User Management"])


def _verify_hospital_user_access(actor: User, target_user: User) -> None:
    """Enforce that hospital_admin can only view and manage users within their assigned hospital."""
    raw_actor = getattr(actor, "_user", actor)
    if is_super_admin(raw_actor):
        return
    if is_hospital_admin(raw_actor):
        if raw_actor.hospital_id and target_user.hospital_id != raw_actor.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Cannot access or modify user account belonging to another hospital facility.",
            )
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access denied: Administrative privileges required.",
    )


def _to_user_read(u: User) -> UserRead:
    """Safely map User ORM model to UserRead DTO with eagerly loaded roles."""
    roles = []
    try:
        for ur in (u.user_roles or []):
            if ur.role and not getattr(ur.role, "is_deleted", False):
                role_obj = ur.role
                roles.append(RoleRead(
                    id=role_obj.id,
                    name=role_obj.name,
                    display_name=role_obj.display_name,
                    description=role_obj.description,
                    is_system_role=role_obj.is_system_role,
                    hospital_id=role_obj.hospital_id,
                    hierarchy_level=role_obj.hierarchy_level,
                    created_at=role_obj.created_at,
                    updated_at=role_obj.updated_at,
                    created_by=role_obj.created_by,
                    updated_by=role_obj.updated_by,
                    is_deleted=role_obj.is_deleted,
                    permissions=[],
                ))
    except Exception:
        pass
    return UserRead(
        id=u.id,
        email=u.email,
        first_name=u.first_name,
        last_name=u.last_name,
        phone=u.phone,
        avatar_url=u.avatar_url,
        status=u.status,
        hospital_id=u.hospital_id,
        is_mfa_enabled=u.is_mfa_enabled,
        email_verified_at=u.email_verified_at,
        failed_login_attempts=u.failed_login_attempts,
        locked_until=u.locked_until,
        last_login_at=u.last_login_at,
        password_changed_at=u.password_changed_at,
        created_at=u.created_at,
        updated_at=u.updated_at,
        created_by=u.created_by,
        updated_by=u.updated_by,
        is_deleted=u.is_deleted,
        roles=roles,
    )


async def _get_user_or_404(db: AsyncSession, user_id: uuid.UUID) -> User:
    """Helper function to load active user with eager roles or raise 404."""
    stmt = (
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(User.id == user_id, User.is_deleted.is_(False))
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{user_id}' not found",
        )
    return user


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create User",
    description="Create a new user account with assigned roles.",
    responses={
        400: {"description": "Invalid input payload"},
        409: {"description": "User with specified email already exists"},
    },
)
async def create_user(
    body: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "create"))],
) -> UserRead:
    """Create a new user account."""
    raw_actor = getattr(current_user, "_user", current_user)
    if is_hospital_admin(raw_actor):
        if body.hospital_id and raw_actor.hospital_id and body.hospital_id != raw_actor.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Hospital administrators can only create users within their assigned facility.",
            )
        body.hospital_id = raw_actor.hospital_id

    email_clean = body.email.lower().strip()
    stmt = select(User).where(User.email == email_clean, User.is_deleted.is_(False))
    existing_user = (await db.execute(stmt)).scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with email '{body.email}' already exists",
        )

    pwd_hash = hash_password(body.password)

    new_user = User(
        email=email_clean,
        password_hash=pwd_hash,
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        phone=body.phone,
        avatar_url=body.avatar_url,
        status=body.status,
        hospital_id=body.hospital_id,
        patient_id=body.patient_id,
        is_mfa_enabled=body.is_mfa_enabled,
    )
    db.add(new_user)
    await db.flush()

    if body.role_ids:
        for r_id in body.role_ids:
            role_stmt = select(Role).where(Role.id == r_id, Role.is_deleted.is_(False))
            role_obj = (await db.execute(role_stmt)).scalar_one_or_none()
            if role_obj:
                # Hospital admin cannot assign super_admin role
                if is_hospital_admin(raw_actor) and role_obj.name == "super_admin":
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied: Hospital administrators cannot grant super_admin privileges.",
                    )
                user_role = UserRole(user_id=new_user.id, role_id=role_obj.id)
                db.add(user_role)

    await log_audit_event(
        db,
        action="user.create",
        resource_type="user",
        resource_id=new_user.id,
        module="security",
        new_values={
            "email": new_user.email,
            "first_name": new_user.first_name,
            "last_name": new_user.last_name,
            "status": new_user.status,
            "hospital_id": str(new_user.hospital_id) if new_user.hospital_id else None,
        },
    )
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        logger.error("Integrity error during user creation for email '%s': %s", email_clean, exc)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with email '{body.email}' already exists",
        ) from exc

    logger.info("Created new user '%s' (ID: %s)", new_user.email, new_user.id)
    return _to_user_read(await _get_user_or_404(db, new_user.id))


@router.get(
    "",
    response_model=UserPaginatedResponse,
    summary="List Users",
    description="Retrieve paginated list of users with filtering and sorting.",
)
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "read"))],
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    user_status: Optional[str] = Query(None, alias="status", description="Filter by status"),
    hospital_id: Optional[uuid.UUID] = Query(None, description="Filter by hospital ID"),
    role: Optional[str] = Query(None, description="Filter by role name"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    order: str = Query("desc", description="Sort order (asc or desc)"),
) -> UserPaginatedResponse:
    """List users with pagination, filtering, and sorting."""
    raw_actor = getattr(current_user, "_user", current_user)
    stmt = select(User).where(User.is_deleted.is_(False))

    if is_hospital_admin(raw_actor) and raw_actor.hospital_id:
        stmt = stmt.where(User.hospital_id == raw_actor.hospital_id)
    elif hospital_id:
        stmt = stmt.where(User.hospital_id == hospital_id)

    if user_status:
        stmt = stmt.where(User.status == user_status)
    if role:
        stmt = (
            stmt.join(UserRole, User.id == UserRole.user_id)
            .join(Role, UserRole.role_id == Role.id)
            .where(Role.name == role, Role.is_deleted.is_(False))
        )

    count_stmt = select(func.count(distinct(User.id))).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(User, sort_by, User.created_at)
    if order.lower() == "asc":
        stmt = stmt.order_by(sort_col.asc())
    else:
        stmt = stmt.order_by(sort_col.desc())

    offset = (page - 1) * limit
    stmt = (
        stmt.offset(offset)
        .limit(limit)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
    )

    users = (await db.execute(stmt)).scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return UserPaginatedResponse(
        items=[_to_user_read(u) for u in users],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/search",
    response_model=UserPaginatedResponse,
    summary="Search Users",
    description="Search users by name or email query.",
)
async def search_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "read"))],
    q: str = Query(..., min_length=1, description="Search query term"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> UserPaginatedResponse:
    """Search users by name or email query."""
    raw_actor = getattr(current_user, "_user", current_user)
    search_term = f"%{q.strip()}%"
    stmt = select(User).where(
        User.is_deleted.is_(False),
        (
            User.first_name.ilike(search_term)
            | User.last_name.ilike(search_term)
            | User.email.ilike(search_term)
        ),
    )
    if is_hospital_admin(raw_actor) and raw_actor.hospital_id:
        stmt = stmt.where(User.hospital_id == raw_actor.hospital_id)

    count_stmt = select(func.count(distinct(User.id))).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    offset = (page - 1) * limit
    stmt = (
        stmt.order_by(User.created_at.desc())
        .offset(offset)
        .limit(limit)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
    )

    users = (await db.execute(stmt)).scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return UserPaginatedResponse(
        items=[_to_user_read(u) for u in users],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="Get User",
    description="Get detailed user profile by UUID.",
)
async def get_user(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "read"))],
) -> UserRead:
    """Get single user profile by ID with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)
    return _to_user_read(user)


@router.put(
    "/{user_id}",
    response_model=UserRead,
    summary="Update User",
    description="Update user profile attributes.",
)
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "update"))],
) -> UserRead:
    """Update user account details with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)
    raw_actor = getattr(current_user, "_user", current_user)
    if is_hospital_admin(raw_actor) and body.hospital_id and body.hospital_id != raw_actor.hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Cannot reassign user outside your facility.",
        )

    if body.email and body.email.lower().strip() != user.email:
        stmt = select(User).where(
            User.email == body.email.lower().strip(),
            User.id != user_id,
            User.is_deleted.is_(False),
        )
        conflict = (await db.execute(stmt)).scalar_one_or_none()
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email '{body.email}' is already in use by another user",
            )
        user.email = body.email.lower().strip()

    if body.password:
        user.password_hash = hash_password(body.password)
        user.password_changed_at = datetime.now(timezone.utc)

    if body.first_name is not None:
        user.first_name = body.first_name
    if body.last_name is not None:
        user.last_name = body.last_name
    if body.phone is not None:
        user.phone = body.phone
    if body.avatar_url is not None:
        user.avatar_url = body.avatar_url
    if body.status is not None:
        user.status = body.status
    if body.hospital_id is not None:
        user.hospital_id = body.hospital_id
    if body.is_mfa_enabled is not None:
        user.is_mfa_enabled = body.is_mfa_enabled

    user.updated_at = datetime.now(timezone.utc)
    await log_audit_event(
        db,
        action="user.update",
        resource_type="user",
        resource_id=user_id,
        module="security",
        new_values={"email": user.email, "status": user.status},
    )
    await db.commit()
    return _to_user_read(await _get_user_or_404(db, user_id))


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete User",
    description="Soft-delete user account.",
)
async def delete_user(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "delete"))],
) -> Response:
    """Soft-delete user record with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)
    user.is_deleted = True
    user.deleted_at = datetime.now(timezone.utc)
    await log_audit_event(
        db,
        action="user.delete",
        resource_type="user",
        resource_id=user_id,
        module="security",
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{user_id}/roles",
    response_model=UserRead,
    summary="Assign Roles",
    description="Assign additional roles to a user.",
)
async def assign_roles(
    user_id: uuid.UUID,
    body: UserRoleAssignRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "manage"))],
) -> UserRead:
    """Assign role(s) to a user with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)
    raw_actor = getattr(current_user, "_user", current_user)

    for role_id in body.role_ids:
        role_stmt = select(Role).where(Role.id == role_id, Role.is_deleted.is_(False))
        role_obj = (await db.execute(role_stmt)).scalar_one_or_none()
        if not role_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Role with ID '{role_id}' not found",
            )
        if is_hospital_admin(raw_actor) and role_obj.name == "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Hospital administrators cannot assign super_admin role.",
            )

        ur_stmt = select(UserRole).where(
            UserRole.user_id == user_id,
            UserRole.role_id == role_id,
            UserRole.is_deleted.is_(False),
        )
        existing_ur = (await db.execute(ur_stmt)).scalar_one_or_none()
        if not existing_ur:
            db.add(UserRole(user_id=user.id, role_id=role_id))

    await log_audit_event(
        db,
        action="role.assign",
        resource_type="user",
        resource_id=user_id,
        module="security",
        metadata={"role_ids": [str(r) for r in body.role_ids]},
    )
    await db.commit()
    return _to_user_read(await _get_user_or_404(db, user_id))


@router.delete(
    "/{user_id}/roles",
    response_model=UserRead,
    summary="Remove Roles",
    description="Revoke assigned role(s) from a user.",
)
async def remove_roles(
    user_id: uuid.UUID,
    body: UserRoleRemoveRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "manage"))],
) -> UserRead:
    """Revoke role(s) from a user with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)

    for role_id in body.role_ids:
        ur_stmt = select(UserRole).where(
            UserRole.user_id == user_id,
            UserRole.role_id == role_id,
            UserRole.is_deleted.is_(False),
        )
        existing_ur = (await db.execute(ur_stmt)).scalar_one_or_none()
        if existing_ur:
            existing_ur.is_deleted = True
            existing_ur.deleted_at = datetime.now(timezone.utc)

    await log_audit_event(
        db,
        action="role.remove",
        resource_type="user",
        resource_id=user_id,
        module="security",
        metadata={"role_ids": [str(r) for r in body.role_ids]},
    )
    await db.commit()
    return _to_user_read(await _get_user_or_404(db, user_id))


@router.post(
    "/{user_id}/reset-password",
    summary="Reset Password (Admin)",
    description="Administratively reset user password.",
)
async def admin_reset_password(
    user_id: uuid.UUID,
    body: AdminResetPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "manage"))],
) -> dict[str, str]:
    """Reset user password by admin with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)
    user.password_hash = hash_password(body.new_password)
    user.password_changed_at = datetime.now(timezone.utc)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.updated_at = datetime.now(timezone.utc)

    await log_audit_event(
        db,
        action="password.admin_reset",
        resource_type="user",
        resource_id=user_id,
        module="security",
        severity="warning",
    )
    await db.commit()

    return {
        "message": "Password reset successfully",
        "user_id": str(user_id),
    }


@router.post(
    "/{user_id}/enable",
    response_model=UserRead,
    summary="Enable User",
    description="Activate user account and unlock login access.",
)
async def enable_user(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "manage"))],
) -> UserRead:
    """Enable and activate user account with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)
    user.status = "active"
    user.failed_login_attempts = 0
    user.locked_until = None
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return _to_user_read(await _get_user_or_404(db, user_id))


@router.post(
    "/{user_id}/disable",
    response_model=UserRead,
    summary="Disable User",
    description="Suspend user account and block access.",
)
async def disable_user(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "manage"))],
) -> UserRead:
    """Disable and suspend user account with hospital isolation."""
    user = await _get_user_or_404(db, user_id)
    _verify_hospital_user_access(current_user, user)
    user.status = "suspended"
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return _to_user_read(await _get_user_or_404(db, user_id))


@router.post(
    "/{user_id}/restore",
    response_model=UserRead,
    summary="Restore User",
    description="Restore a soft-deleted user account.",
)
async def restore_user(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("user", "manage"))],
) -> UserRead:
    """Restore soft-deleted user record with hospital isolation."""
    stmt = (
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(User.id == user_id)
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{user_id}' not found",
        )
    _verify_hospital_user_access(current_user, user)

    user.is_deleted = False
    user.deleted_at = None
    user.updated_at = datetime.now(timezone.utc)

    await log_audit_event(
        db,
        action="user.restore",
        resource_type="user",
        resource_id=user_id,
        module="security",
    )
    await db.commit()
    return _to_user_read(user)
