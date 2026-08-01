"""
Unit tests for Integration REST APIs (Hospitals, Connectors, Health, Test Connection, Sync Jobs).
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.core.application import create_application
from app.database import get_db
from app.models.integration import Connector, Organization, OrganizationSettings, SyncJob
from app.models.security import Role, User
from app.security import get_current_active_user, get_current_user


@pytest.fixture
def mock_admin_user():
    """Mock admin user with full system permissions."""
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
        email="admin@hospital.org",
        password_hash="hashed",
        first_name="System",
        last_name="Admin",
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
def mock_db_session():
    """Mock AsyncSession for Database dependency override."""
    db = AsyncMock()

    async def mock_execute(stmt, *args, **kwargs):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalars.return_value.first.return_value = None
        mock_result.scalar.return_value = 0
        return mock_result

    db.execute = AsyncMock(side_effect=mock_execute)
    db.commit = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.add = MagicMock()
    return db


@pytest.fixture
def test_client(mock_admin_user, mock_db_session):
    """FastAPI TestClient with overridden dependencies."""
    app = create_application()
    app.dependency_overrides[get_db] = lambda: mock_db_session
    app.dependency_overrides[get_current_user] = lambda: mock_admin_user
    app.dependency_overrides[get_current_active_user] = lambda: mock_admin_user
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_create_hospital(test_client, mock_db_session):
    """Verify POST /api/v1/hospitals endpoint."""
    hospital_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    org = Organization(
        id=hospital_id,
        name="St Jude Hospital",
        code="ST-JUDE",
        type="hospital",
        email="info@stjude.org",
        phone="555-0100",
        address_line_1="100 Hospital Way",
        city="Cityville",
        state="Stateville",
        country="USA",
        postal_code="10001",
        onboarding_status="active",
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    org.settings = OrganizationSettings(hospital_id=hospital_id, default_timezone="UTC")

    calls = 0

    async def mock_execute(stmt, *args, **kwargs):
        nonlocal calls
        calls += 1
        result = MagicMock()
        if calls == 1:
            result.scalar_one_or_none.return_value = None  # No duplicate
        else:
            result.scalar_one_or_none.return_value = org
            result.scalars.return_value.all.return_value = [org]
        return result

    mock_db_session.execute = AsyncMock(side_effect=mock_execute)

    payload = {
        "name": "St Jude Hospital",
        "code": "ST-JUDE",
        "email": "info@stjude.org",
        "phone": "555-0100",
        "address_line_1": "100 Hospital Way",
        "city": "Cityville",
        "state": "Stateville",
        "country": "USA",
        "postal_code": "10001",
        "type": "hospital",
        "onboarding_status": "active",
    }
    response = test_client.post("/api/v1/hospitals", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "St Jude Hospital"
    assert data["code"] == "ST-JUDE"


def test_list_hospitals(test_client, mock_db_session):
    """Verify GET /api/v1/hospitals paginated list endpoint."""
    h_id = uuid.uuid4()
    org = Organization(
        id=h_id,
        name="City General Hospital",
        code="CGH-01",
        type="hospital",
        email="info@cgh.org",
        phone="555-0100",
        address_line_1="100 Hospital Way",
        city="Cityville",
        state="Stateville",
        country="USA",
        postal_code="10001",
        onboarding_status="active",
        is_deleted=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    org.settings = OrganizationSettings(hospital_id=h_id, default_timezone="UTC")

    async def mock_execute(stmt, *args, **kwargs):
        result = MagicMock()
        result.scalar.return_value = 1
        result.scalars.return_value.all.return_value = [org]
        result.scalar_one_or_none.return_value = org
        return result

    mock_db_session.execute = AsyncMock(side_effect=mock_execute)

    response = test_client.get("/api/v1/hospitals?page=1&size=10")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "City General Hospital"


def test_get_hospital_by_id(test_client, mock_db_session):
    """Verify GET /api/v1/hospitals/{id} endpoint."""
    h_id = uuid.uuid4()
    org = Organization(
        id=h_id,
        name="Mercy Health Center",
        code="MHC-100",
        type="hospital",
        email="info@mhc.org",
        phone="555-0100",
        address_line_1="100 Hospital Way",
        city="Cityville",
        state="Stateville",
        country="USA",
        postal_code="10001",
        onboarding_status="active",
        is_deleted=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    org.settings = OrganizationSettings(hospital_id=h_id, default_timezone="UTC")

    async def mock_execute(stmt, *args, **kwargs):
        result = MagicMock()
        result.scalar_one_or_none.return_value = org
        result.scalars.return_value.all.return_value = [org]
        return result

    mock_db_session.execute = AsyncMock(side_effect=mock_execute)

    response = test_client.get(f"/api/v1/hospitals/{h_id}")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["id"] == str(h_id)


def test_create_connector(test_client, mock_db_session):
    """Verify POST /api/v1/connectors endpoint."""
    h_id = uuid.uuid4()
    c_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    org = Organization(
        id=h_id,
        name="General Hospital",
        code="GH-1",
        type="hospital",
        email="info@gh.org",
        phone="555-0100",
        address_line_1="100 Way",
        city="City",
        state="State",
        country="USA",
        postal_code="10001",
        is_deleted=False,
    )
    conn = Connector(
        id=c_id,
        hospital_id=h_id,
        name="EHR Postgres Connector",
        connector_type="postgres_db",
        config={"host": "localhost", "port": 5432},
        status="active",
        health_status="healthy",
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )

    async def mock_execute(stmt, *args, **kwargs):
        result = MagicMock()
        result.scalar_one_or_none.return_value = conn if "connectors" in str(stmt) else org
        result.scalars.return_value.all.return_value = [conn]
        return result

    mock_db_session.execute = AsyncMock(side_effect=mock_execute)

    payload = {
        "hospital_id": str(h_id),
        "name": "EHR Postgres Connector",
        "connector_type": "postgres_db",
        "config": {"host": "localhost", "port": 5432},
    }
    response = test_client.post("/api/v1/connectors", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "EHR Postgres Connector"
    assert data["connector_type"] == "postgres_db"


def test_connector_health_and_test_connection(test_client, mock_db_session):
    """Verify GET /api/v1/connectors/{id}/health and POST /api/v1/connectors/{id}/test-connection."""
    c_id = uuid.uuid4()
    conn = Connector(
        id=c_id,
        hospital_id=uuid.uuid4(),
        name="REST Lab Connector",
        connector_type="rest_api",
        config={},
        status="active",
        health_status="healthy",
        is_deleted=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    async def mock_execute(stmt, *args, **kwargs):
        result = MagicMock()
        result.scalar_one_or_none.return_value = conn
        return result

    mock_db_session.execute = AsyncMock(side_effect=mock_execute)

    # Health check
    res_health = test_client.get(f"/api/v1/connectors/{c_id}/health")
    assert res_health.status_code == status.HTTP_200_OK
    assert res_health.json()["health_status"] == "healthy"

    # Test connection
    res_test = test_client.post(f"/api/v1/connectors/{c_id}/test-connection")
    assert res_test.status_code == status.HTTP_200_OK
    assert res_test.json()["success"] is True


def test_run_sync_and_sync_status(test_client, mock_db_session):
    """Verify POST /api/v1/connectors/{id}/sync and GET /api/v1/sync/{job_id}/status."""
    c_id = uuid.uuid4()
    h_id = uuid.uuid4()
    j_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    conn = Connector(
        id=c_id,
        hospital_id=h_id,
        name="CSV Batch Connector",
        connector_type="csv_import",
        config={},
        status="active",
        is_deleted=False,
    )

    job = SyncJob(
        id=j_id,
        connector_id=c_id,
        hospital_id=h_id,
        sync_mode="incremental",
        status="success",
        total_records=10,
        created_records=10,
        updated_records=0,
        skipped_records=0,
        failed_records=0,
        dlq_records=0,
        duration_ms=150.0,
        throughput=66.6,
        error_log=[],
        is_deleted=False,
        started_at=now,
        completed_at=now,
    )

    async def mock_execute(stmt, *args, **kwargs):
        result = MagicMock()
        result.scalar_one_or_none.return_value = conn if "connectors" in str(stmt) else job
        result.scalars.return_value.first.return_value = job
        result.scalars.return_value.all.return_value = [job]
        return result

    mock_db_session.execute = AsyncMock(side_effect=mock_execute)

    # Run Sync
    sync_req = {"sync_mode": "incremental", "batch_size": 100}
    res_sync = test_client.post(f"/api/v1/connectors/{c_id}/sync", json=sync_req)
    assert res_sync.status_code == status.HTTP_202_ACCEPTED
    assert res_sync.json()["status"] == "success"

    # Get Job Status by ID
    res_status = test_client.get(f"/api/v1/sync/{j_id}/status")
    assert res_status.status_code == status.HTTP_200_OK
    assert res_status.json()["id"] == str(j_id)
