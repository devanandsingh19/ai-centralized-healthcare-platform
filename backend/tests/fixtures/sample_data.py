"""
Sample Test Data Generators and Mock Object Factories for Pytest Suite.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from app.models.security import Permission, Role, User
from app.security import create_access_token, hash_password


def create_sample_permission(
    resource: str = "patient",
    action: str = "read",
    module: str = "core",
    description: str = "Read patient records",
) -> Permission:
    """Generate a sample Permission ORM instance for unit testing."""
    now = datetime.now(timezone.utc)
    return Permission(
        id=uuid.uuid4(),
        resource=resource,
        action=action,
        module=module,
        description=description,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )


def create_sample_role(
    name: str = "doctor",
    display_name: str = "Attending Physician",
    hierarchy_level: int = 60,
    permissions: Optional[list[Permission]] = None,
) -> Role:
    """Generate a sample Role ORM instance for unit testing."""
    now = datetime.now(timezone.utc)
    role = Role(
        id=uuid.uuid4(),
        name=name,
        display_name=display_name,
        description=f"Sample role for {name}",
        is_system_role=True,
        hierarchy_level=hierarchy_level,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    if permissions:
        role.permissions = permissions
    return role


def create_sample_user(
    email: str = "doctor@hospital.org",
    first_name: str = "Jane",
    last_name: str = "Doe",
    status: str = "active",
    roles: Optional[list[Role]] = None,
) -> User:
    """Generate a sample User ORM instance for unit testing."""
    now = datetime.now(timezone.utc)
    user = User(
        id=uuid.uuid4(),
        email=email,
        password_hash=hash_password("TestPassword123!"),
        first_name=first_name,
        last_name=last_name,
        phone="+1234567890",
        status=status,
        is_mfa_enabled=False,
        failed_login_attempts=0,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    if roles:
        user.roles = roles
    return user


def create_sample_tokens(user: User) -> dict[str, Any]:
    """Generate valid JWT access token and auth headers dict for testing."""
    token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "headers": {"Authorization": f"Bearer {token}"},
    }
