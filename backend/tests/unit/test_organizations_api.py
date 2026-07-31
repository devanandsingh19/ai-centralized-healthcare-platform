"""Unit and integration tests for Organization & Department Management API endpoints."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import status

from app.database import get_db
from app.models.integration import Department, Organization, OrganizationSettings
from app.models.security import Role, User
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
    return user


@pytest.fixture
def valid_auth_headers(mock_admin_user):
    """Generate valid signed JWT authorization header for mock admin user."""
    token = create_access_token(
        subject=mock_admin_user.id,
        extra_claims={"email": mock_admin_user.email},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_organization():
    """Mock Organization entity."""
    now = datetime.now(timezone.utc)
    org = Organization(
        id=uuid.uuid4(),
        name="Metro Central Hospital",
        code="MCH-001",
        type="private",
        email="info@metrocentral.org",
        phone="+15550001111",
        address_line_1="100 Main St",
        city="Metropolis",
        state="NY",
        country="USA",
        postal_code="10001",
        timezone="UTC",
        onboarding_status="active",
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    org.settings = OrganizationSettings(
        id=uuid.uuid4(),
        hospital_id=org.id,
        theme="light",
        session_timeout_minutes=30,
        require_mfa=False,
        default_timezone="UTC",
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    return org


@pytest.fixture
def mock_department(mock_organization):
    """Mock Department entity."""
    now = datetime.now(timezone.utc)
    return Department(
        id=uuid.uuid4(),
        hospital_id=mock_organization.id,
        name="Cardiology",
        code="CARD",
        description="Heart and Vascular Center",
        is_active=True,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )


def _setup_overrides(app, mock_admin_user, mock_session):
    """Helper to register dependency overrides for FastAPI app."""
    app.dependency_overrides[get_current_user] = lambda: mock_admin_user
    app.dependency_overrides[get_current_active_user] = lambda: mock_admin_user
    app.dependency_overrides[get_db] = lambda: mock_session


# ── Organization API Tests ──────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_organization_success(
    client, mock_admin_user, mock_organization, valid_auth_headers
):
    """POST /api/v1/organizations should create organization and return 201 Created."""
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()

    mock_res_check = MagicMock()
    mock_res_check.scalar_one_or_none.return_value = None

    mock_res_org = MagicMock()
    mock_res_org.scalar_one_or_none.return_value = mock_organization

    mock_session.execute.side_effect = [mock_res_check, mock_res_org]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        payload = {
            "name": "Metro Central Hospital",
            "code": "MCH-001",
            "type": "private",
            "email": "info@metrocentral.org",
            "phone": "+15550001111",
            "address_line_1": "100 Main St",
            "city": "Metropolis",
            "state": "NY",
            "country": "USA",
            "postal_code": "10001",
        }
        response = await client.post(
            "/api/v1/organizations", json=payload, headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["code"] == "MCH-001"
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_organizations_endpoint(
    client, mock_admin_user, mock_organization, valid_auth_headers
):
    """GET /api/v1/organizations should return paginated list of organizations."""
    mock_session = AsyncMock()

    mock_res_count = MagicMock()
    mock_res_count.scalar.return_value = 1

    mock_res_orgs = MagicMock()
    mock_res_orgs.scalars.return_value.all.return_value = [mock_organization]

    mock_session.execute.side_effect = [mock_res_count, mock_res_orgs]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.get(
            "/api/v1/organizations?page=1&limit=10", headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert data["total"] == 1
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_search_organizations_endpoint(
    client, mock_admin_user, mock_organization, valid_auth_headers
):
    """GET /api/v1/organizations/search should search organizations by term."""
    mock_session = AsyncMock()

    mock_res_count = MagicMock()
    mock_res_count.scalar.return_value = 1

    mock_res_orgs = MagicMock()
    mock_res_orgs.scalars.return_value.all.return_value = [mock_organization]

    mock_session.execute.side_effect = [mock_res_count, mock_res_orgs]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.get(
            "/api/v1/organizations/search?q=metro", headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 1
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_organization_by_id(
    client, mock_admin_user, mock_organization, valid_auth_headers
):
    """GET /api/v1/organizations/{org_id} should return organization profile."""
    mock_session = AsyncMock()

    mock_res_org = MagicMock()
    mock_res_org.scalar_one_or_none.return_value = mock_organization

    mock_session.execute.return_value = mock_res_org
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.get(
            f"/api/v1/organizations/{mock_organization.id}", headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == str(mock_organization.id)
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_update_organization_endpoint(
    client, mock_admin_user, mock_organization, valid_auth_headers
):
    """PUT /api/v1/organizations/{org_id} should update organization details."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_org = MagicMock()
    mock_res_org.scalar_one_or_none.return_value = mock_organization

    mock_session.execute.return_value = mock_res_org
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        payload = {"name": "Metro General Hospital"}
        response = await client.put(
            f"/api/v1/organizations/{mock_organization.id}",
            json=payload,
            headers=valid_auth_headers,
        )
        assert response.status_code == status.HTTP_200_OK
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_delete_organization_endpoint(
    client, mock_admin_user, mock_organization, valid_auth_headers
):
    """DELETE /api/v1/organizations/{org_id} should soft delete organization."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_org = MagicMock()
    mock_res_org.scalar_one_or_none.return_value = mock_organization

    mock_session.execute.return_value = mock_res_org
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        response = await client.delete(
            f"/api/v1/organizations/{mock_organization.id}", headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT
    finally:
        client.app.dependency_overrides.clear()


# ── Organization Settings API Tests ──────────────────────────────────


@pytest.mark.asyncio
async def test_get_and_update_organization_settings(
    client, mock_admin_user, mock_organization, valid_auth_headers
):
    """GET & PUT /api/v1/organizations/{org_id}/settings should read and update settings."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    mock_res_org = MagicMock()
    mock_res_org.scalar_one_or_none.return_value = mock_organization

    mock_res_settings = MagicMock()
    mock_res_settings.scalar_one_or_none.return_value = mock_organization.settings

    mock_session.execute.side_effect = [
        mock_res_org,
        mock_res_settings,
        mock_res_org,
        mock_res_settings,
    ]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        # GET Settings
        get_res = await client.get(
            f"/api/v1/organizations/{mock_organization.id}/settings", headers=valid_auth_headers
        )
        assert get_res.status_code == status.HTTP_200_OK

        # PUT Settings
        put_payload = {"theme": "dark", "require_mfa": True}
        put_res = await client.put(
            f"/api/v1/organizations/{mock_organization.id}/settings",
            json=put_payload,
            headers=valid_auth_headers,
        )
        assert put_res.status_code == status.HTTP_200_OK
    finally:
        client.app.dependency_overrides.clear()


# ── Department API Tests ─────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_department_success(
    client, mock_admin_user, mock_organization, mock_department, valid_auth_headers
):
    """POST /api/v1/departments should create department and return 201 Created."""
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()

    mock_res_org = MagicMock()
    mock_res_org.scalar_one_or_none.return_value = mock_organization

    mock_res_dept_check = MagicMock()
    mock_res_dept_check.scalar_one_or_none.return_value = None

    mock_res_dept = MagicMock()
    mock_res_dept.scalar_one_or_none.return_value = mock_department

    mock_session.execute.side_effect = [mock_res_org, mock_res_dept_check, mock_res_dept]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        payload = {
            "hospital_id": str(mock_organization.id),
            "name": "Cardiology",
            "code": "CARD",
            "description": "Heart and Vascular Center",
        }
        response = await client.post(
            "/api/v1/departments", json=payload, headers=valid_auth_headers
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["code"] == "CARD"
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_and_search_departments(
    client, mock_admin_user, mock_department, valid_auth_headers
):
    """GET /api/v1/departments and /search should return paginated departments."""
    mock_session = AsyncMock()

    mock_res_count = MagicMock()
    mock_res_count.scalar.return_value = 1

    mock_res_depts = MagicMock()
    mock_res_depts.scalars.return_value.all.return_value = [mock_department]

    mock_session.execute.side_effect = [
        mock_res_count,
        mock_res_depts,
        mock_res_count,
        mock_res_depts,
    ]
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        list_res = await client.get(
            "/api/v1/departments?page=1&limit=10", headers=valid_auth_headers
        )
        assert list_res.status_code == status.HTTP_200_OK

        search_res = await client.get(
            "/api/v1/departments/search?q=card", headers=valid_auth_headers
        )
        assert search_res.status_code == status.HTTP_200_OK
    finally:
        client.app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_update_delete_department(
    client, mock_admin_user, mock_department, valid_auth_headers
):
    """GET, PUT, and DELETE /api/v1/departments/{dept_id} endpoints."""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()

    mock_res_dept = MagicMock()
    mock_res_dept.scalar_one_or_none.return_value = mock_department

    mock_session.execute.return_value = mock_res_dept
    _setup_overrides(client.app, mock_admin_user, mock_session)

    try:
        # GET
        get_res = await client.get(
            f"/api/v1/departments/{mock_department.id}", headers=valid_auth_headers
        )
        assert get_res.status_code == status.HTTP_200_OK

        # PUT
        put_res = await client.put(
            f"/api/v1/departments/{mock_department.id}",
            json={"name": "Cardio Care"},
            headers=valid_auth_headers,
        )
        assert put_res.status_code == status.HTTP_200_OK

        # DELETE
        del_res = await client.delete(
            f"/api/v1/departments/{mock_department.id}", headers=valid_auth_headers
        )
        assert del_res.status_code == status.HTTP_204_NO_CONTENT
    finally:
        client.app.dependency_overrides.clear()
