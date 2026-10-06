"""
Password Hashing, Verification, Strength Scoring, and Password History Utilities.

Uses Passlib with bcrypt hashing algorithm and enforces password strength & reuse policies.
"""

from __future__ import annotations

import re
import uuid
from typing import TYPE_CHECKING

import bcrypt
from passlib.context import CryptContext
from sqlalchemy import select

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plain text password using bcrypt."""
    try:
        pw_bytes = password.encode("utf-8")[:72]
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")
    except Exception:
        return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain text password against a stored bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        pw_bytes = plain_password.encode("utf-8")[:72]
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(pw_bytes, hash_bytes)
    except Exception:
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            return False


def validate_password_strength(password: str) -> tuple[bool, int, list[str]]:
    """
    Validate password complexity and calculate strength score (0 to 100).

    Returns:
        tuple[bool, int, list[str]]: (is_valid, score, list_of_errors)
    """
    errors: list[str] = []
    score = 0

    if not password:
        return False, 0, ["Password cannot be empty"]

    if len(password) >= 8:
        score += 20
    else:
        errors.append("Password must be at least 8 characters long")

    if re.search(r"[A-Z]", password):
        score += 20
    else:
        errors.append("Password must contain at least one uppercase letter (A-Z)")

    if re.search(r"[a-z]", password):
        score += 20
    else:
        errors.append("Password must contain at least one lowercase letter (a-z)")

    if re.search(r"\d", password):
        score += 20
    else:
        errors.append("Password must contain at least one numeric digit (0-9)")

    if re.search(r"[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]", password):
        score += 20
    else:
        errors.append("Password must contain at least one special character (!@#$%^&*)")

    is_valid = len(errors) == 0
    return is_valid, score, errors


async def check_password_history(
    db: AsyncSession,
    user_id: uuid.UUID,
    new_password: str,
    limit: int = 5,
) -> bool:
    """
    Check whether new_password matches any of the user's last N historical password hashes or current password.

    Returns:
        bool: True if new_password WAS REUSED (invalid), False if new_password is unique.
    """
    from app.models.security import PasswordHistory, User

    # 1. Check current password hash
    stmt_user = select(User).where(User.id == user_id, User.is_deleted.is_(False))
    user_obj = (await db.execute(stmt_user)).scalar_one_or_none()
    if user_obj and verify_password(new_password, user_obj.password_hash):
        return True

    # 2. Check last N password history records
    stmt_hist = (
        select(PasswordHistory)
        .where(PasswordHistory.user_id == user_id, PasswordHistory.is_deleted.is_(False))
        .order_by(PasswordHistory.created_at.desc())
        .limit(limit)
    )
    histories = (await db.execute(stmt_hist)).scalars().all()
    return any(verify_password(new_password, hist.password_hash) for hist in histories)
