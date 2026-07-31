"""Unit and integration tests for User Profile & Preferences API endpoints."""

import io
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import status

from app.database import get_db
from app.models.security import User, UserProfile
from app.security import create_access_token, get_current_active_user, get_current_user


@pytest.fixture
def mock_user_with_profile():
    """Mock user with initialized profile."""
    now = datetime.now(timezone.utc)
    user_id = uuid.uuid4()
    user = User(
        id=user_id,
        email="doctor.jones@hospital.org",
        password_hash="hashed",
        first_name="Indiana",
        last_name="Jones",
        status="active",
        is_mfa_enabled=False,
        failed_login_attempts=0,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    profile = UserProfile(
        id=uuid.uuid4(),
        user_id=user_id,
        title="Dr.",
        bio="Cardiology specialist",
        specialization="Cardiology",
        license_number="MD-12345",
        timezone="America/New_York",
        language="en",
        notification_settings={"email": True, "sms": True, "in_app": True},
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    user.profile = profile
    return user, profile


@pytest.fixture
def valid_auth_headers(mock_user_with_profile):
    """Generate valid signed JWT authorization header for mock user."""
    user, _ = mock_user_with_profile
    token = create_access_token(
        subject=user.id,
        extra_claims={"email": user.email},
    )
    return {"Authorization": f"Bearer {token}"}


def _setup_overrides(app, mock_user, mock_session):
    """Helper to register dependency overrides for FastAPI app."""
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_current_active_user] = lambda: mock_user
    app.dependency_overrides[get_db] = lambda: mock_session


@pytest.mark.asyncio
async def test_get_my_profile(client, mock_user_with_profile, valid_auth_headers):
    """GET /api/v1/profile should return current user profile and preferences."""
    user, _profile = mock_user_with_profile
    mock_session = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, user, mock_session)

    try:
        response = await client.get("/api/v1/profile", headers=valid_auth_headers)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["user_id"] == str(user.id)
        assert data["specialization"] == "Cardiology"
        assert data["timezone"] == "America/New_York"
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_update_my_profile(client, mock_user_with_profile, valid_auth_headers):
    """PUT /api/v1/profile should update profile fields."""
    user, _profile = mock_user_with_profile
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, user, mock_session)

    try:
        payload = {"bio": "Updated bio text", "city": "Boston"}
        response = await client.put("/api/v1/profile", json=payload, headers=valid_auth_headers)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["bio"] == "Updated bio text"
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_upload_profile_picture_success(client, mock_user_with_profile, valid_auth_headers):
    """POST /api/v1/profile/picture should accept valid image file."""
    user, _profile = mock_user_with_profile
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, user, mock_session)

    try:
        file_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
        files = {"file": ("avatar.png", io.BytesIO(file_bytes), "image/png")}

        response = await client.post(
            "/api/v1/profile/picture", files=files, headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "avatar_url" in data
        assert "/static/uploads/avatars/" in data["avatar_url"]
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_upload_profile_picture_invalid_type(
    client, mock_user_with_profile, valid_auth_headers
):
    """POST /api/v1/profile/picture should reject non-image file type."""
    user, _profile = mock_user_with_profile
    mock_session = AsyncMock()

    _setup_overrides(client.app, user, mock_session)

    try:
        file_bytes = b"%PDF-1.4 header text"
        files = {"file": ("document.pdf", io.BytesIO(file_bytes), "application/pdf")}

        response = await client.post(
            "/api/v1/profile/picture", files=files, headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Invalid image content-type" in response.json()["error"]["message"]
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_update_my_preferences(client, mock_user_with_profile, valid_auth_headers):
    """PUT /api/v1/profile/preferences should update timezone, language, and notification settings."""
    user, _profile = mock_user_with_profile
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, user, mock_session)

    try:
        payload = {
            "timezone": "Europe/London",
            "language": "fr",
            "notification_settings": {"email": False, "sms": True},
        }
        response = await client.put(
            "/api/v1/profile/preferences", json=payload, headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["timezone"] == "Europe/London"
        assert data["language"] == "fr"
        assert data["notification_settings"]["email"] is False
    finally:
        client.app.dependency_overrides.clear()
