"""
JWT Token Creation, Decoding, and Hashing Utilities.

Generates signed JWT Access Tokens and Refresh Tokens using PyJWT.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from fastapi import HTTPException, status

from app.config import get_settings

settings = get_settings()


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hash of a raw token string for secure database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    subject: str | uuid.UUID,
    extra_claims: Optional[dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Generate a signed JWT access token.

    Args:
        subject: Target user ID (sub claim).
        extra_claims: Additional claims (email, roles, etc.).
        expires_delta: Custom expiration duration. Defaults to settings.jwt_access_token_expire_minutes.

    Returns:
        str: Encoded JWT string.
    """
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
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(
    subject: str | uuid.UUID,
    expires_delta: Optional[timedelta] = None,
) -> tuple[str, str, datetime]:
    """
    Generate a raw refresh token and its SHA-256 database hash.

    Returns:
        tuple[str, str, datetime]: (raw_token, token_hash, expires_at)
    """
    now = datetime.now(timezone.utc)
    if expires_delta:
        expires_at = now + expires_delta
    else:
        expires_at = now + timedelta(days=settings.jwt_refresh_token_expire_days)

    raw_token = f"ref_{uuid.uuid4().hex}_{uuid.uuid4().hex}"
    token_hash = hash_token(raw_token)

    return raw_token, token_hash, expires_at


def decode_jwt_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a JWT access token.

    Raises:
        HTTPException 401 if token is expired or invalid.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
