"""Unit and integration tests for Account Management & Security Endpoints."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import status

from app.database import get_db
from app.models.security import User
from app.security import (
    create_access_token,
    create_action_token,
    get_current_active_user,
    get_current_user,
    hash_password,
)


@pytest.fixture
def mock_account_user():
    """Mock User entity with hashed password."""
    now = datetime.now(timezone.utc)
    user_id = uuid.uuid4()
    user = User(
        id=user_id,
        email="patient.test@healthcare.org",
        password_hash=hash_password("OldSecret123!"),
        first_name="Test",
        last_name="Patient",
        status="active",
        is_mfa_enabled=False,
        failed_login_attempts=0,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    return user


@pytest.fixture
def valid_auth_headers(mock_account_user):
    """Generate valid signed JWT authorization header."""
    token = create_access_token(
        subject=mock_account_user.id,
        extra_claims={"email": mock_account_user.email},
    )
    return {"Authorization": f"Bearer {token}"}


def _setup_overrides(app, mock_user, mock_session):
    """Helper to register dependency overrides for FastAPI app."""
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_current_active_user] = lambda: mock_user
    app.dependency_overrides[get_db] = lambda: mock_session


@pytest.mark.asyncio
async def test_forgot_password_endpoint(client, mock_account_user):
    """POST /api/v1/auth/forgot-password should generate token and return generic message."""
    mock_session = AsyncMock()
    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_account_user

    mock_session.execute.return_value = mock_res_user
    client.app.dependency_overrides[get_db] = lambda: mock_session

    try:
        payload = {"email": "patient.test@healthcare.org"}
        res = await client.post("/api/v1/auth/forgot-password", json=payload)
        assert res.status_code == status.HTTP_200_OK
        assert "password reset instructions have been sent" in res.json()["message"]
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_reset_password_success(client, mock_account_user):
    """POST /api/v1/auth/reset-password should update user password when token is valid."""
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_account_user

    mock_res_hist = MagicMock()
    mock_res_hist.scalars.return_value.all.return_value = []

    mock_session.execute.side_effect = [mock_res_user, mock_res_user, mock_res_hist]
    client.app.dependency_overrides[get_db] = lambda: mock_session

    try:
        reset_token = create_action_token(
            subject=mock_account_user.id,
            token_type="password_reset",
            extra_claims={"email": mock_account_user.email},
        )
        payload = {"token": reset_token, "new_password": "NewBrandSecret123!"}
        res = await client.post("/api/v1/auth/reset-password", json=payload)
        assert res.status_code == status.HTTP_200_OK
        assert "Password reset successfully" in res.json()["message"]
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_reset_password_weak_password(client, mock_account_user):
    """POST /api/v1/auth/reset-password should reject weak password."""
    mock_session = AsyncMock()
    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_account_user

    mock_session.execute.return_value = mock_res_user
    client.app.dependency_overrides[get_db] = lambda: mock_session

    try:
        reset_token = create_action_token(
            subject=mock_account_user.id,
            token_type="password_reset",
        )
        payload = {"token": reset_token, "new_password": "weakpassword"}
        res = await client.post("/api/v1/auth/reset-password", json=payload)
        assert res.status_code == status.HTTP_400_BAD_REQUEST
        assert "complexity" in res.json()["error"]["message"]
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_change_password_success(client, mock_account_user, valid_auth_headers):
    """POST /api/v1/auth/change-password should change password for authenticated user."""
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_account_user

    mock_res_hist = MagicMock()
    mock_res_hist.scalars.return_value.all.return_value = []

    mock_session.execute.side_effect = [mock_res_user, mock_res_hist]
    _setup_overrides(client.app, mock_account_user, mock_session)

    try:
        payload = {
            "current_password": "OldSecret123!",
            "new_password": "NewSuperSecret999!",
        }
        res = await client.post(
            "/api/v1/auth/change-password", json=payload, headers=valid_auth_headers
        )
        assert res.status_code == status.HTTP_200_OK
        assert "Password changed successfully" in res.json()["message"]
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_verify_email_endpoint(client, mock_account_user):
    """POST /api/v1/auth/verify-email should mark user email_verified_at."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_account_user

    mock_session.execute.return_value = mock_res_user
    client.app.dependency_overrides[get_db] = lambda: mock_session

    try:
        verify_token = create_action_token(
            subject=mock_account_user.id,
            token_type="email_verification",
        )
        payload = {"token": verify_token}
        res = await client.post("/api/v1/auth/verify-email", json=payload)
        assert res.status_code == status.HTTP_200_OK
        assert "Email verified successfully" in res.json()["message"]
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_password_strength_endpoint(client):
    """POST /api/v1/auth/password-strength should analyze password score."""
    payload = {"password": "StrongPassword123!"}
    res = await client.post("/api/v1/auth/password-strength", json=payload)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert data["is_valid"] is True
    assert data["score"] == 100
