"""
JWT Token Creation, Decoding, and Hashing Utilities.

Generates signed JWT Access Tokens, Refresh Tokens, Password Reset Tokens, and Email Verification Tokens using PyJWT.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union

import jwt
from fastapi import HTTPException, status

from app.config import get_settings


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hash of a raw token string for secure database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    subject: Union[str, uuid.UUID],
    extra_claims: Optional[dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Generate a signed JWT access token.

    Args:
        subject: Target user ID (sub claim).
        extra_claims: Additional claims (email, roles, etc.).
        expires_delta: Custom expiration duration.

    Returns:
        str: Encoded JWT string.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)

    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": now,
        "exp": expire,
        "type": "access",
        "jti": uuid.uuid4().hex,
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


async def revoke_access_token(token_str: str, ttl_seconds: int = 900) -> bool:
    """Add access token to revocation blacklist in cache service."""
    from app.core.cache import get_cache_service
    cache = get_cache_service()
    try:
        payload = jwt.decode(
            token_str,
            get_settings().jwt_secret_key,
            algorithms=[get_settings().jwt_algorithm],
            options={"verify_exp": False},
        )
        jti = payload.get("jti") or hash_token(token_str)
    except Exception:
        jti = hash_token(token_str)
    return await cache.set(f"revoked_token:{jti}", "1", ttl_seconds=ttl_seconds)


async def is_access_token_revoked(token_str: str) -> bool:
    """Check if access token has been revoked in cache blacklist."""
    from app.core.cache import get_cache_service
    cache = get_cache_service()
    try:
        payload = jwt.decode(
            token_str,
            get_settings().jwt_secret_key,
            algorithms=[get_settings().jwt_algorithm],
            options={"verify_exp": False},
        )
        jti = payload.get("jti") or hash_token(token_str)
    except Exception:
        jti = hash_token(token_str)
    val = await cache.get(f"revoked_token:{jti}")
    return val is not None


def create_refresh_token(
    subject: Union[str, uuid.UUID],
    expires_delta: Optional[timedelta] = None,
) -> tuple[str, str, datetime]:
    """
    Generate a raw refresh token and its SHA-256 database hash.

    Returns:
        tuple[str, str, datetime]: (raw_token, token_hash, expires_at)
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expires_at = now + expires_delta
    else:
        expires_at = now + timedelta(days=settings.jwt_refresh_token_expire_days)

    raw_token = f"ref_{uuid.uuid4().hex}_{uuid.uuid4().hex}"
    token_hash = hash_token(raw_token)

    return raw_token, token_hash, expires_at


def create_action_token(
    subject: Union[str, uuid.UUID],
    token_type: str,
    extra_claims: Optional[dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Generate a signed single-purpose action token (password_reset, email_verification).

    Args:
        subject: User ID string.
        token_type: Action type identifier ("password_reset", "email_verification").
        extra_claims: Additional metadata payload.
        expires_delta: Custom expiration duration (default 30 mins for pwd reset, 24 hours for email verification).
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    elif token_type == "email_verification":  # noqa: S105
        expire = now + timedelta(hours=24)
    else:
        expire = now + timedelta(minutes=30)

    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": now,
        "exp": expire,
        "type": token_type,
        "jti": str(uuid.uuid4()),
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_jwt_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a JWT access token.

    Raises:
        HTTPException 401 if token is expired, invalid, or wrong type.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        # Ensure token type is 'access' if type claim exists
        if payload.get("type") and payload.get("type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token type: Expected access token, got {payload.get('type')}",
                headers={"WWW-Authenticate": 'Bearer error="invalid_token"'},
            )
        return payload
    except jwt.ExpiredSignatureError as err:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired",
            headers={"WWW-Authenticate": 'Bearer error="invalid_token", error_description="The token has expired"'},
        ) from err
    except jwt.PyJWTError as err:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": 'Bearer error="invalid_token"'},
        ) from err


def decode_action_token(token: str, expected_type: str) -> dict[str, Any]:
    """
    Decode and validate a single-purpose action token.

    Args:
        token: Raw JWT string.
        expected_type: Required token type claim ("password_reset", "email_verification").

    Raises:
        HTTPException 400 if token is invalid, expired, or wrong type.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != expected_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid token type. Expected '{expected_type}' action token",
            )
        return payload
    except jwt.ExpiredSignatureError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token has expired. Please request a new link",
        ) from err
    except jwt.PyJWTError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted token",
        ) from err
