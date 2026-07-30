"""
Authentication API Endpoints.

Provides:
- POST /api/v1/auth/login   (Authenticate user and issue JWT token pair)
- POST /api/v1/auth/refresh (Rotate refresh token and issue new access token)
- POST /api/v1/auth/logout  (Revoke refresh token and terminate session)
- GET  /api/v1/auth/me      (Return current authenticated user profile & permissions)
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import get_db
from app.models.security import RefreshToken, User, UserRole
from app.schemas.security import (
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserMeResponse,
)
from app.security import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    hash_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="User Login",
    description="Authenticate user with email and password, issuing access and refresh tokens.",
)
async def login(
    body: LoginRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """Authenticate user credentials and return JWT token pair."""
    settings = get_settings()
    stmt = (
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(
            User.email == body.email.lower().strip(),
            User.is_deleted.is_(False),
        )
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        if user:
            user.failed_login_attempts += 1
            await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is currently {user.status}. Please contact administrator.",
        )

    now = datetime.now(timezone.utc)
    user.failed_login_attempts = 0
    user.last_login_at = now

    # Issue JWT tokens
    access_token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    raw_refresh_token, token_hash, expires_at = create_refresh_token(subject=user.id)

    # Store refresh token record
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None

    db_refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
        user_agent=user_agent[:500] if user_agent else None,
        ip_address=ip_address,
    )
    db.add(db_refresh_token)

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh_token,
        token_type="bearer",  # noqa: S106
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Token",
    description="Exchange a valid refresh token for a new access token and rotated refresh token.",
)
async def refresh_token(
    body: RefreshTokenRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """Validate refresh token and issue new token pair (token rotation)."""
    settings = get_settings()
    incoming_hash = hash_token(body.refresh_token)

    stmt = select(RefreshToken).where(
        RefreshToken.token_hash == incoming_hash,
        RefreshToken.is_deleted.is_(False),
    )
    result = await db.execute(stmt)
    token_record = result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    if not token_record or token_record.is_revoked or token_record.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Revoke old refresh token (token rotation security policy)
    token_record.is_revoked = True

    # Check user status
    user_stmt = select(User).where(User.id == token_record.user_id, User.is_deleted.is_(False))
    user_res = await db.execute(user_stmt)
    user = user_res.scalar_one_or_none()

    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or no longer exists",
        )

    # Create new tokens
    new_access_token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    new_raw_refresh, new_token_hash, new_expires_at = create_refresh_token(subject=user.id)

    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None

    new_db_token = RefreshToken(
        user_id=user.id,
        token_hash=new_token_hash,
        expires_at=new_expires_at,
        user_agent=user_agent[:500] if user_agent else None,
        ip_address=ip_address,
    )
    db.add(new_db_token)

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_raw_refresh,
        token_type="bearer",  # noqa: S106
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="User Logout",
    description="Revoke current refresh token and terminate active session.",
)
async def logout(
    body: LogoutRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Revoke refresh token to invalidate active session."""
    if body.refresh_token:
        incoming_hash = hash_token(body.refresh_token)
        stmt = select(RefreshToken).where(RefreshToken.token_hash == incoming_hash)
        result = await db.execute(stmt)
        token_record = result.scalar_one_or_none()
        if token_record:
            token_record.is_revoked = True

    return {"message": "Successfully logged out"}


@router.get(
    "/me",
    response_model=UserMeResponse,
    summary="Current User Profile",
    description="Return detailed profile information, roles, and granted permissions for authenticated user.",
)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserMeResponse:
    """Return authenticated user profile with assigned roles and permissions."""
    permission_strings: set[str] = set()

    for user_role in current_user.user_roles:
        role = user_role.role
        if role and not role.is_deleted:
            for rp in role.role_permissions:
                perm = rp.permission
                if perm and not perm.is_deleted:
                    permission_strings.add(f"{perm.resource}:{perm.action}")

    user_response = UserMeResponse.model_validate(current_user)
    user_response.permissions = sorted(list(permission_strings))

    return user_response
