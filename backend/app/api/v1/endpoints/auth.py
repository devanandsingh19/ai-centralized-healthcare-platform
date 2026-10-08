"""
Authentication & Account Management API Endpoints.

Provides:
- POST /api/v1/auth/login               (Authenticate user and issue JWT token pair with lockout policy)
- POST /api/v1/auth/refresh             (Rotate refresh token and issue new access token)
- POST /api/v1/auth/logout              (Revoke refresh token and terminate session)
- GET  /api/v1/auth/me                  (Return current authenticated user profile & permissions)
- POST /api/v1/auth/forgot-password     (Initiate password reset via secure token & email service)
- POST /api/v1/auth/reset-password      (Reset password with action token, strength & history check)
- POST /api/v1/auth/change-password     (Authenticated password change with strength & history check)
- POST /api/v1/auth/verify-email        (Verify account email address with action token)
- POST /api/v1/auth/resend-verification (Resend email verification token link)
- POST /api/v1/auth/password-strength   (Utility endpoint to evaluate password strength)
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import get_db
from app.models.security import PasswordHistory, RefreshToken, Role, User, UserRole
from app.schemas.security import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    PasswordStrengthCheckRequest,
    PasswordStrengthResponse,
    PermissionRead,
    RefreshTokenRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    RoleRead,
    SessionRead,
    TokenResponse,
    UserMeResponse,
    UserRegisterRequest,
    VerifyEmailRequest,
)
from app.security import (
    check_password_history,
    create_access_token,
    create_action_token,
    create_refresh_token,
    decode_action_token,
    get_current_active_user,
    get_current_user,
    hash_password,
    hash_token,
    revoke_access_token,
    validate_password_strength,
    verify_password,
)
from app.services.audit import log_audit_event
from app.services.email import ConsoleEmailProvider

logger = logging.getLogger("app.api.v1.auth")

router = APIRouter(prefix="/auth", tags=["Authentication & Account Management"])
email_provider = ConsoleEmailProvider()

MAX_FAILED_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="User Login",
    description="Authenticate user credentials with account lockout enforcement.",
    responses={
        401: {"description": "Invalid credentials"},
        403: {"description": "Account is inactive, suspended, or pending"},
        423: {"description": "Account is locked due to consecutive failed login attempts"},
    },
)
async def login(
    body: LoginRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """Authenticate user credentials and issue JWT token pair."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    email_clean = body.email.lower().strip()
    search_emails = [email_clean]
    if "@" not in email_clean:
        search_emails.extend([
            f"{email_clean}@centralhealth.local",
            f"{email_clean}@healthcare.org",
            f"{email_clean}@central-health.org",
        ])

    stmt = (
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(
            User.email.in_(search_emails),
            User.is_deleted.is_(False),
        )
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user and user.locked_until:
        locked_until_aware = user.locked_until.replace(tzinfo=timezone.utc) if user.locked_until.tzinfo is None else user.locked_until
        if locked_until_aware > now:
            remaining_secs = int((locked_until_aware - now).total_seconds())
            remaining_mins = max(1, math_ceil_mins(remaining_secs))
            logger.warning("Locked account login attempt for email '%s'", email_clean)
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account is temporarily locked due to multiple failed login attempts. Please try again in {remaining_mins} minutes.",
            )

    if not user or not verify_password(body.password, user.password_hash):
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
                user.locked_until = now + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
                logger.warning("Account '%s' locked after %d failed attempts", email_clean, user.failed_login_attempts)
            await db.commit()

        logger.warning("Failed authentication attempt for email '%s'", email_clean)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.status != "active":
        logger.warning("Inactive account login attempt for user '%s' (status='%s')", user.email, user.status)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is currently {user.status}. Please contact administrator.",
        )

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now

    access_token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    raw_refresh_token, token_hash, expires_at = create_refresh_token(subject=user.id)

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
    await db.commit()

    logger.info("Successful login for user '%s' (ID: %s)", user.email, user.id)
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
    description="Exchange a valid refresh token for a new access token.",
)
async def refresh_token(
    body: RefreshTokenRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """Validate refresh token and issue new token pair."""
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
        if token_record and token_record.is_revoked:
            try:
                await log_audit_event(
                    db,
                    action="auth.refresh_token_reuse_detected",
                    resource_type="user",
                    user_id=token_record.user_id,
                    severity="warning",
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"),
                    details={"reason": "Revoked refresh token presented; possible token replay attack detected"},
                )
                await db.commit()
            except Exception as audit_exc:
                logger.debug("Failed to log refresh token reuse event: %s", audit_exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_record.is_revoked = True

    user_stmt = select(User).where(User.id == token_record.user_id, User.is_deleted.is_(False))
    user_res = await db.execute(user_stmt)
    user = user_res.scalar_one_or_none()

    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or no longer exists",
        )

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
    await db.commit()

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
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Revoke refresh token and access token to invalidate active session."""
    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.startswith("Bearer "):
        raw_access_token = auth_header[7:].strip()
        await revoke_access_token(raw_access_token)

    if body.refresh_token:
        incoming_hash = hash_token(body.refresh_token)
        stmt = select(RefreshToken).where(RefreshToken.token_hash == incoming_hash)
        result = await db.execute(stmt)
        token_record = result.scalar_one_or_none()
        if token_record:
            token_record.is_revoked = True
            await db.commit()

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
    roles_list: list[RoleRead] = []
    permission_strings: set[str] = set()

    for user_role in current_user.user_roles:
        role = user_role.role
        if role and not role.is_deleted:
            perms: list[PermissionRead] = []
            for rp in role.role_permissions:
                perm = rp.permission
                if perm and not perm.is_deleted:
                    permission_strings.add(f"{perm.resource}:{perm.action}")
                    perms.append(PermissionRead.model_validate(perm))
            roles_list.append(RoleRead(
                id=role.id,
                name=role.name,
                display_name=role.display_name,
                description=role.description,
                is_system_role=role.is_system_role,
                hospital_id=role.hospital_id,
                hierarchy_level=role.hierarchy_level,
                created_at=role.created_at,
                updated_at=role.updated_at,
                created_by=role.created_by,
                updated_by=role.updated_by,
                is_deleted=role.is_deleted,
                permissions=perms,
            ))

    return UserMeResponse(
        id=current_user.id,
        email=str(current_user.email),
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        phone=current_user.phone,
        avatar_url=current_user.avatar_url,
        status=current_user.status,
        hospital_id=current_user.hospital_id,
        patient_id=current_user.patient_id,
        is_mfa_enabled=current_user.is_mfa_enabled,
        email_verified_at=current_user.email_verified_at,
        last_login_at=current_user.last_login_at,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
        roles=roles_list,
        permissions=sorted(list(permission_strings)),
    )


# ── Account Management Endpoints ─────────────────────────────────────


@router.post(
    "/forgot-password",
    summary="Forgot Password",
    description="Request a secure password reset link sent via email service provider.",
)
async def forgot_password(
    body: ForgotPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Generate password reset action token and dispatch via email provider."""
    email_clean = body.email.lower().strip()
    stmt = select(User).where(User.email == email_clean, User.is_deleted.is_(False))
    user = (await db.execute(stmt)).scalar_one_or_none()

    if user:
        reset_token = create_action_token(
            subject=user.id,
            token_type="password_reset",  # noqa: S106
            extra_claims={"email": user.email},
            expires_delta=timedelta(minutes=30),
        )
        reset_link = f"/reset-password?token={reset_token}"
        message_body = (
            f"Hello {user.first_name},\n\n"
            f"You requested a password reset. Click the link below to set a new password:\n{reset_link}\n\n"
            "This link is valid for 30 minutes. If you did not request this, please ignore this message."
        )
        await email_provider.send_email(
            to_email=user.email,
            subject="Password Reset Instructions - Healthcare Platform",
            body=message_body,
        )

    return {
        "message": "If the email address is registered, password reset instructions have been sent."
    }


@router.post(
    "/reset-password",
    summary="Reset Password",
    description="Reset user password using action token with strength and history validation.",
)
async def reset_password(
    body: ResetPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Validate action token, check password strength and history, and update password."""
    payload = decode_action_token(body.token, expected_type="password_reset")
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token payload",
        )

    user_id = uuid.UUID(user_id_str)
    stmt = select(User).where(User.id == user_id, User.is_deleted.is_(False))
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found",
        )

    # 1. Password Strength Validation
    is_valid, _score, errors = validate_password_strength(body.new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password does not satisfy complexity rules: {'; '.join(errors)}",
        )

    # 2. Password History Check (prevent reuse)
    reused = await check_password_history(db, user_id, body.new_password, limit=5)
    if reused:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot reuse your current password or any of your recent 5 passwords",
        )

    # 3. Store old password in history
    db.add(PasswordHistory(user_id=user.id, password_hash=user.password_hash))

    # 4. Update user password
    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(body.new_password)
    user.password_changed_at = now
    user.failed_login_attempts = 0
    user.locked_until = None
    user.updated_at = now

    await log_audit_event(
        db,
        action="password.reset",
        resource_type="user",
        resource_id=user.id,
        module="security",
        severity="warning",
    )
    await db.commit()
    return {"message": "Password reset successfully. You can now login with your new password."}


@router.post(
    "/change-password",
    summary="Change Password",
    description="Change password for authenticated user with strength and history validation.",
)
async def change_password(
    body: ChangePasswordRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Change current user's password."""
    # 1. Verify current password
    if not verify_password(body.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password",
        )

    # 2. Validate new password strength
    is_valid, _score, errors = validate_password_strength(body.new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password does not satisfy complexity rules: {'; '.join(errors)}",
        )

    # 3. Check password history
    reused = await check_password_history(db, current_user.id, body.new_password, limit=5)
    if reused:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot reuse your current password or any of your recent 5 passwords",
        )

    # 4. Store current password in history
    db.add(PasswordHistory(user_id=current_user.id, password_hash=current_user.password_hash))

    # 5. Update user password
    now = datetime.now(timezone.utc)
    current_user.password_hash = hash_password(body.new_password)
    current_user.password_changed_at = now
    current_user.updated_at = now

    await log_audit_event(
        db,
        user_id=current_user.id,
        action="password.change",
        resource_type="user",
        resource_id=current_user.id,
        module="security",
    )
    await db.commit()
    return {"message": "Password changed successfully"}


@router.post(
    "/verify-email",
    summary="Verify Email",
    description="Verify user email address using action token.",
)
async def verify_email(
    body: VerifyEmailRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Verify user email with action token."""
    payload = decode_action_token(body.token, expected_type="email_verification")
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token payload",
        )

    user_id = uuid.UUID(user_id_str)
    stmt = select(User).where(User.id == user_id, User.is_deleted.is_(False))
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found",
        )

    now = datetime.now(timezone.utc)
    user.email_verified_at = now
    if user.status == "pending":
        user.status = "active"
    user.updated_at = now

    await db.commit()
    return {"message": "Email verified successfully"}


@router.post(
    "/resend-verification",
    summary="Resend Email Verification",
    description="Resend email verification link to unverified user account.",
)
async def resend_verification(
    body: ResendVerificationRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Resend email verification action token link."""
    email_clean = body.email.lower().strip()
    stmt = select(User).where(User.email == email_clean, User.is_deleted.is_(False))
    user = (await db.execute(stmt)).scalar_one_or_none()

    if user and not user.email_verified_at:
        token = create_action_token(
            subject=user.id,
            token_type="email_verification",  # noqa: S106
            extra_claims={"email": user.email},
            expires_delta=timedelta(hours=24),
        )
        verify_link = f"/verify-email?token={token}"
        message_body = (
            f"Hello {user.first_name},\n\n"
            f"Please verify your email address by clicking the link below:\n{verify_link}\n\n"
            "This verification link is valid for 24 hours."
        )
        await email_provider.send_email(
            to_email=user.email,
            subject="Verify Your Email Address - Healthcare Platform",
            body=message_body,
        )

    return {
        "message": "If the account exists and is unverified, a verification link has been sent."
    }


@router.post(
    "/register",
    response_model=UserMeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="User Registration",
    description="Public self-registration for new user accounts with default patient role.",
    responses={
        400: {"description": "Invalid input payload or weak password"},
        409: {"description": "User with specified email address already exists"},
    },
)
async def register_user(
    body: UserRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserMeResponse:
    """Self-register a new user account."""
    email_clean = body.email.lower().strip()

    # 1. Validate password strength
    is_valid, _score, errors = validate_password_strength(body.password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password does not satisfy complexity rules: {'; '.join(errors)}",
        )

    # 2. Check existing user
    stmt = select(User).where(User.email == email_clean, User.is_deleted.is_(False))
    existing_user = (await db.execute(stmt)).scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with email '{body.email}' already exists",
        )

    now = datetime.now(timezone.utc)
    pwd_hash = hash_password(body.password)

    new_user = User(
        email=email_clean,
        password_hash=pwd_hash,
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        phone=body.phone,
        status="pending",
        is_mfa_enabled=False,
    )
    db.add(new_user)
    await db.flush()

    # Assign default 'patient' role if exists
    role_stmt = select(Role).where(Role.name == "patient", Role.is_deleted.is_(False))
    patient_role = (await db.execute(role_stmt)).scalar_one_or_none()
    if patient_role:
        db.add(UserRole(user_id=new_user.id, role_id=patient_role.id))

    await log_audit_event(
        db,
        action="user.register",
        resource_type="user",
        resource_id=new_user.id,
        module="security",
        new_values={
            "email": new_user.email,
            "first_name": new_user.first_name,
            "last_name": new_user.last_name,
            "status": new_user.status,
        },
    )

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        logger.error("Integrity error during user registration for email '%s': %s", email_clean, exc)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with email '{body.email}' already exists",
        ) from exc

    # Send email verification token link
    token = create_action_token(
        subject=new_user.id,
        token_type="email_verification",  # noqa: S106
        extra_claims={"email": new_user.email},
        expires_delta=timedelta(hours=24),
    )
    verify_link = f"/verify-email?token={token}"
    message_body = (
        f"Hello {new_user.first_name},\n\n"
        f"Welcome! Please verify your email address by clicking the link below:\n{verify_link}\n\n"
        "This link is valid for 24 hours."
    )
    await email_provider.send_email(
        to_email=new_user.email,
        subject="Welcome! Please Verify Your Email Address",
        body=message_body,
    )

    logger.info("Registered new user '%s' (ID: %s)", new_user.email, new_user.id)

    # Load complete user with roles for response
    user_full_stmt = (
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(User.id == new_user.id)
    )
    loaded_user = (await db.execute(user_full_stmt)).scalar_one()
    return UserMeResponse.model_validate(loaded_user)


@router.post(
    "/logout-all",
    status_code=status.HTTP_200_OK,
    summary="Logout All Devices",
    description="Revoke all active refresh token sessions for authenticated user.",
)
async def logout_all_devices(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Revoke all active sessions for current user."""
    stmt = select(RefreshToken).where(
        RefreshToken.user_id == current_user.id,
        RefreshToken.is_revoked.is_(False),
        RefreshToken.is_deleted.is_(False),
    )
    tokens = (await db.execute(stmt)).scalars().all()
    for token in tokens:
        token.is_revoked = True

    await db.commit()
    logger.info("Revoked all %d active sessions for user '%s'", len(tokens), current_user.email)
    return {"message": f"Successfully revoked {len(tokens)} active sessions."}


@router.get(
    "/sessions",
    response_model=list[SessionRead],
    summary="List Active Sessions",
    description="Retrieve all active login sessions for authenticated user.",
)
async def list_active_sessions(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[SessionRead]:
    """List active, non-revoked login sessions for current user."""
    now = datetime.now(timezone.utc)
    stmt = (
        select(RefreshToken)
        .where(
            RefreshToken.user_id == current_user.id,
            RefreshToken.is_revoked.is_(False),
            RefreshToken.is_deleted.is_(False),
            RefreshToken.expires_at > now,
        )
        .order_by(RefreshToken.created_at.desc())
    )
    sessions = (await db.execute(stmt)).scalars().all()
    return [SessionRead.model_validate(s) for s in sessions]


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_200_OK,
    summary="Revoke Session",
    description="Revoke specific login session by ID.",
)
async def revoke_session(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Revoke an individual session by ID."""
    stmt = select(RefreshToken).where(
        RefreshToken.id == session_id,
        RefreshToken.user_id == current_user.id,
        RefreshToken.is_deleted.is_(False),
    )
    token = (await db.execute(stmt)).scalar_one_or_none()
    if not token or token.is_revoked:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found or already revoked",
        )

    token.is_revoked = True
    await db.commit()
    return {"message": "Session revoked successfully"}


@router.delete(
    "/sessions",
    status_code=status.HTTP_200_OK,
    summary="Revoke All Sessions",
    description="Revoke all active sessions for authenticated user.",
)
async def revoke_all_sessions(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Revoke all active sessions for current user."""
    return await logout_all_devices(current_user, db)


@router.post(
    "/password-strength",
    response_model=PasswordStrengthResponse,
    summary="Password Strength Evaluation",
    description="Analyze password complexity and return strength score and validation rules.",
)
async def check_password_strength_endpoint(
    body: PasswordStrengthCheckRequest,
) -> PasswordStrengthResponse:
    """Evaluate password strength score and return rules feedback."""
    is_valid, score, errors = validate_password_strength(body.password)
    return PasswordStrengthResponse(
        is_valid=is_valid,
        score=score,
        errors=errors,
    )


def math_ceil_mins(seconds: int) -> int:
    """Helper to convert remaining seconds to ceiling minutes."""
    return (seconds + 59) // 60
