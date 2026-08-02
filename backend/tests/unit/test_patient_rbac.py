"""
Unit tests for Patient API Role-Based Access Control (RBAC) and Security Guards.

Verifies fine-grained permission enforcement (patient:read, patient:write, patient:delete, patient:merge, patient:export)
for Patient REST API endpoints.
"""

import uuid

import pytest
from fastapi import Depends, FastAPI, status
from fastapi.testclient import TestClient

from app.security import RequirePermission


class MockPermission:
    """Mock Permission ORM entity for RBAC testing."""
    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action
        self.is_deleted = False


class MockRole:
    """Mock Role ORM entity for RBAC testing."""
    def __init__(self, name: str, permissions=None):
        self.name = name
        self.is_deleted = False
        self.permissions = permissions or []


class MockUser:
    """Mock User ORM entity for RBAC testing."""
    def __init__(self, permissions=None, role_name: str = "doctor"):
        self.id = uuid.uuid4()
        perms = []
        if permissions:
            for p in permissions:
                res, act = p.split(":")
                perms.append(MockPermission(res, act))
        self.roles = [MockRole(role_name, perms)]


def create_test_app():
    """Create a lightweight FastAPI app with permission-guarded routes for testing RBAC."""
    app = FastAPI(title="RBAC Test App")

    @app.get("/api/v1/patients", dependencies=[Depends(RequirePermission("patient", "read"))])
    def get_patients():
        return {"status": "success", "data": []}

    @app.post("/api/v1/patients", dependencies=[Depends(RequirePermission("patient", "write"))])
    def create_patient():
        return {"status": "created"}

    @app.put("/api/v1/patients/{patient_id}", dependencies=[Depends(RequirePermission("patient", "write"))])
    def update_patient(patient_id: str):
        return {"status": "updated", "id": patient_id}

    @app.delete("/api/v1/patients/{patient_id}", dependencies=[Depends(RequirePermission("patient", "delete"))])
    def delete_patient(patient_id: str):
        return {"status": "deleted", "id": patient_id}

    @app.post("/api/v1/patients/merge", dependencies=[Depends(RequirePermission("patient", "merge"))])
    def merge_patients():
        return {"status": "merged"}

    @app.get("/api/v1/patients/export", dependencies=[Depends(RequirePermission("patient", "export"))])
    def export_patients():
        return {"status": "exported"}

    return app


@pytest.fixture
def rbac_app():
    return create_test_app()


def test_patient_read_permission_granted(rbac_app):
    """User with patient:read permission can access GET /patients."""
    from app.security.rbac import get_current_active_user

    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:read"])
    client = TestClient(rbac_app)

    response = client.get("/api/v1/patients")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "success"


def test_patient_read_permission_denied(rbac_app):
    """User without patient:read permission receives HTTP 403 Forbidden."""
    from app.security.rbac import get_current_active_user

    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["billing:read"])
    client = TestClient(rbac_app)

    response = client.get("/api/v1/patients")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_patient_write_permission_enforcement(rbac_app):
    """User with patient:write can POST/PUT, user without is rejected with HTTP 403."""
    from app.security.rbac import get_current_active_user

    client = TestClient(rbac_app)

    # 1. Without write permission
    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:read"])
    res_forbidden = client.post("/api/v1/patients")
    assert res_forbidden.status_code == status.HTTP_403_FORBIDDEN

    # 2. With write permission
    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:read", "patient:write"])
    res_ok = client.post("/api/v1/patients")
    assert res_ok.status_code == status.HTTP_200_OK


def test_patient_delete_permission_enforcement(rbac_app):
    """User with patient:delete permission can soft-delete patients."""
    from app.security.rbac import get_current_active_user

    client = TestClient(rbac_app)
    patient_id = str(uuid.uuid4())

    # Unauthorized
    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:read", "patient:write"])
    res = client.delete(f"/api/v1/patients/{patient_id}")
    assert res.status_code == status.HTTP_403_FORBIDDEN

    # Authorized
    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:delete"])
    res_ok = client.delete(f"/api/v1/patients/{patient_id}")
    assert res_ok.status_code == status.HTTP_200_OK


def test_patient_merge_permission_enforcement(rbac_app):
    """Merging patients requires patient:merge permission."""
    from app.security.rbac import get_current_active_user

    client = TestClient(rbac_app)

    # Standard doctor cannot merge
    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:read", "patient:write"])
    res = client.post("/api/v1/patients/merge")
    assert res.status_code == status.HTTP_403_FORBIDDEN

    # Health Informatics Specialist with merge permission
    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:merge"])
    res_ok = client.post("/api/v1/patients/merge")
    assert res_ok.status_code == status.HTTP_200_OK


def test_patient_export_permission_enforcement(rbac_app):
    """Exporting patient records requires patient:export permission."""
    from app.security.rbac import get_current_active_user

    client = TestClient(rbac_app)

    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:read"])
    res = client.get("/api/v1/patients/export")
    assert res.status_code == status.HTTP_403_FORBIDDEN

    rbac_app.dependency_overrides[get_current_active_user] = lambda: MockUser(permissions=["patient:export"])
    res_ok = client.get("/api/v1/patients/export")
    assert res_ok.status_code == status.HTTP_200_OK
