"""Unit tests for Authentication services, JWT utilities, password hashing, and API endpoints."""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.models.security import Permission, RefreshToken, Role, RolePermission, User, UserRole
from app.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    hash_password,
    hash_token,
    verify_password,
)


# ── 1. Password Hashing Tests ─────────────────────────────────
def test_password_hashing_and_verification():
    """Verify password hashing and verification."""
    raw_pwd = "MySecr3tPassword!"
    hashed = hash_password(raw_pwd)

    assert hashed != raw_pwd
    assert verify_password(raw_pwd, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False


# ── 2. JWT Token Tests ────────────────────────────────────────
def test_jwt_token_lifecycle():
    """Verify access token creation and decoding."""
    user_id = uuid.uuid4()
    token = create_access_token(subject=user_id, extra_claims={"email": "test@example.com"})

    payload = decode_jwt_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["email"] == "test@example.com"
    assert payload["type"] == "access"


def test_jwt_token_expired():
    """Verify expired JWT token raises 401 HTTPException."""
    user_id = uuid.uuid4()
    expired_token = create_access_token(subject=user_id, expires_delta=timedelta(seconds=-10))

    with pytest.raises(HTTPException) as exc_info:
        decode_jwt_token(expired_token)
    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()


def test_refresh_token_creation_and_hashing():
    """Verify raw refresh token generation and hashing."""
    user_id = uuid.uuid4()
    raw_token, token_hash, expires_at = create_refresh_token(subject=user_id)

    assert raw_token.startswith("ref_")
    assert token_hash == hash_token(raw_token)
    assert expires_at > datetime.now(timezone.utc)


# ── 3. Authentication API Endpoints Tests ──────────────────────
@pytest.mark.asyncio
async def test_login_success(client):
    """POST /api/v1/auth/login with valid credentials."""
    raw_pwd = "SecretPassword123"
    hashed_pwd = hash_password(raw_pwd)
    user_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    mock_user = User(
        id=user_id,
        email="doctor@hospital.org",
        password_hash=hashed_pwd,
        first_name="Jane",
        last_name="Doe",
        status="active",
        failed_login_attempts=0,
        is_mfa_enabled=False,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    mock_user.user_roles = []

    with patch("app.api.v1.endpoints.auth.get_db") as mock_get_db:
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result
        mock_get_db.return_value = mock_session

        from app.database import get_db
        client.app.dependency_overrides[get_db] = lambda: mock_session

        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "doctor@hospital.org", "password": raw_pwd},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    """POST /api/v1/auth/login with invalid password returns 401 in standardized JSON error format."""
    with patch("app.api.v1.endpoints.auth.get_db") as mock_get_db:
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        mock_get_db.return_value = mock_session

        from app.database import get_db
        client.app.dependency_overrides[get_db] = lambda: mock_session

        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "unknown@hospital.org", "password": "wrongpassword"},
        )
        assert response.status_code == 401
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "UNAUTHORIZED"
        assert "Invalid email or password" in data["error"]["message"]
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_me_endpoint(client):
    """GET /api/v1/auth/me returns current user profile and permissions."""
    user_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    perm = Permission(resource="patient", action="read", module="core", is_deleted=False)
    role = Role(name="doctor", display_name="Doctor", is_system_role=True, is_deleted=False)
    role.role_permissions = [RolePermission(permission=perm, is_deleted=False)]
    user_role = UserRole(role=role, is_deleted=False)

    mock_user = User(
        id=user_id,
        email="doctor@hospital.org",
        first_name="Jane",
        last_name="Doe",
        status="active",
        is_mfa_enabled=False,
        failed_login_attempts=0,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    mock_user.user_roles = [user_role]

    token = create_access_token(subject=user_id, extra_claims={"email": "doctor@hospital.org"})

    from app.database import get_db
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_user
    mock_session.execute.return_value = mock_result
    client.app.dependency_overrides[get_db] = lambda: mock_session

    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "doctor@hospital.org"
    assert "patient:read" in data["permissions"]
    client.app.dependency_overrides.clear()
