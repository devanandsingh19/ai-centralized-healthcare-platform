"""Unit and integration tests for User Management API endpoints."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import status

from app.database import get_db
from app.models.security import Role, User, UserRole
from app.security import create_access_token, get_current_active_user, get_current_user


@pytest.fixture
def mock_admin_user():
    """Mock super admin user with full permissions."""
    now = datetime.now(timezone.utc)
    super_admin_role = Role(
        id=uuid.uuid4(),
        name="super_admin",
        display_name="Super Admin",
        is_system_role=True,
        hierarchy_level=100,
        is_deleted=False,
        created_at=now,
        updated_at=now,
        permissions=[],
    )
    user = User(
        id=uuid.uuid4(),
        email="admin@healthcare.org",
        password_hash="hashed",
        first_name="Admin",
        last_name="User",
        status="active",
        is_mfa_enabled=False,
        failed_login_attempts=0,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    user.roles = [super_admin_role]
    user.user_roles = [
        UserRole(
            user_id=user.id,
            role_id=super_admin_role.id,
            role=super_admin_role,
            is_deleted=False,
            created_at=now,
            updated_at=now,
        )
    ]
    return user


@pytest.fixture
def valid_auth_headers(mock_admin_user):
    """Generate valid signed JWT authorization header for mock admin user."""
    token = create_access_token(
        subject=mock_admin_user.id,
        extra_claims={"email": mock_admin_user.email},
    )
    return {"Authorization": f"Bearer {token}"}


def _setup_overrides(app, mock_admin_user, mock_session):
    """Helper to register dependency overrides for FastAPI app."""
    app.dependency_overrides[get_current_user] = lambda: mock_admin_user
    app.dependency_overrides[get_current_active_user] = lambda: mock_admin_user
    app.dependency_overrides[get_db] = lambda: mock_session


@pytest.mark.asyncio
async def test_create_user_endpoint_success(client, mock_admin_user, valid_auth_headers):
    """POST /api/v1/users should create a user and return 201 Created."""
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.flush = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_check = MagicMock()
    mock_res_check.scalar_one_or_none.return_value = None

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_admin_user

    mock_session.execute.side_effect = [mock_res_check, mock_res_user]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        payload = {
            "email": "doctor.smith@hospital.org",
            "password": "Password123!",
            "first_name": "John",
            "last_name": "Smith",
            "phone": "+15551234567",
            "status": "active",
        }
        response = await client.post("/api/v1/users", json=payload, headers=valid_auth_headers)
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["email"] == "admin@healthcare.org"
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_users_endpoint(client, mock_admin_user, valid_auth_headers):
    """GET /api/v1/users should return paginated list of users."""
    mock_session = AsyncMock()

    mock_res_count = MagicMock()
    mock_res_count.scalar.return_value = 1

    mock_res_users = MagicMock()
    mock_res_users.scalars.return_value.all.return_value = [mock_admin_user]

    mock_session.execute.side_effect = [mock_res_count, mock_res_users]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.get("/api/v1/users?page=1&limit=10", headers=valid_auth_headers)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert data["total"] == 1
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_search_users_endpoint(client, mock_admin_user, valid_auth_headers):
    """GET /api/v1/users/search should search users by term."""
    mock_session = AsyncMock()

    mock_res_count = MagicMock()
    mock_res_count.scalar.return_value = 1

    mock_res_users = MagicMock()
    mock_res_users.scalars.return_value.all.return_value = [mock_admin_user]

    mock_session.execute.side_effect = [mock_res_count, mock_res_users]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.get("/api/v1/users/search?q=admin", headers=valid_auth_headers)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 1
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_user_by_id(client, mock_admin_user, valid_auth_headers):
    """GET /api/v1/users/{user_id} should return user profile."""
    mock_session = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_admin_user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.get(
            f"/api/v1/users/{mock_admin_user.id}", headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == str(mock_admin_user.id)
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_update_user_endpoint(client, mock_admin_user, valid_auth_headers):
    """PUT /api/v1/users/{user_id} should update user attributes."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_admin_user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        payload = {"first_name": "UpdatedAdmin"}
        response = await client.put(
            f"/api/v1/users/{mock_admin_user.id}",
            json=payload,
            headers=valid_auth_headers,
        )
        assert response.status_code == status.HTTP_200_OK
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_delete_user_endpoint(client, mock_admin_user, valid_auth_headers):
    """DELETE /api/v1/users/{user_id} should soft delete user."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_admin_user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.delete(
            f"/api/v1/users/{mock_admin_user.id}", headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_enable_and_disable_user(client, mock_admin_user, valid_auth_headers):
    """POST /api/v1/users/{id}/disable and enable should update status."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_admin_user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        # Disable
        dis_res = await client.post(
            f"/api/v1/users/{mock_admin_user.id}/disable",
            headers=valid_auth_headers,
        )
        assert dis_res.status_code == status.HTTP_200_OK

        # Enable
        en_res = await client.post(
            f"/api/v1/users/{mock_admin_user.id}/enable",
            headers=valid_auth_headers,
        )
        assert en_res.status_code == status.HTTP_200_OK
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_reset_password(client, mock_admin_user, valid_auth_headers):
    """POST /api/v1/users/{id}/reset-password should update password."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_user = MagicMock()
    mock_res_user.scalar_one_or_none.return_value = mock_admin_user

    mock_session.execute.return_value = mock_res_user
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        payload = {"new_password": "NewSecretPassword123!"}
        res = await client.post(
            f"/api/v1/users/{mock_admin_user.id}/reset-password",
            json=payload,
            headers=valid_auth_headers,
        )
        assert res.status_code == status.HTTP_200_OK
        assert "Password reset successfully" in res.json()["message"]
    finally:
        client.app.dependency_overrides.clear()
