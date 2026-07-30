"""Unit tests for Role Based Access Control (RBAC) checking, dependencies, decorators, and seeding."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security import Permission, Role, User
from app.security import (
    DEFAULT_PERMISSIONS,
    DEFAULT_ROLES,
    RequireAnyRole,
    RequirePermission,
    RequireRole,
    check_user_any_role,
    check_user_permission,
    check_user_role,
    require_permission,
    require_role,
    seed_rbac_defaults,
)


@pytest.fixture
def sample_permission():
    return Permission(resource="patient", action="read", module="core", is_deleted=False)


@pytest.fixture
def sample_doctor_role(sample_permission):
    role = Role(name="doctor", display_name="Doctor", is_system_role=True, is_deleted=False)
    role.permissions = [sample_permission]
    return role


@pytest.fixture
def sample_admin_role():
    return Role(
        name="super_admin", display_name="Super Admin", is_system_role=True, is_deleted=False
    )


@pytest.fixture
def doctor_user(sample_doctor_role):
    user = User(
        email="doctor@hospital.org",
        first_name="Jane",
        last_name="Doe",
        status="active",
        is_deleted=False,
    )
    user.roles = [sample_doctor_role]
    return user


@pytest.fixture
def super_admin_user(sample_admin_role):
    user = User(
        email="admin@platform.org",
        first_name="Admin",
        last_name="User",
        status="active",
        is_deleted=False,
    )
    user.roles = [sample_admin_role]
    return user


# ── 1. Role & Permission Checking Utilities ───────────────────
def test_check_user_role(doctor_user, super_admin_user):
    """Test check_user_role utility."""
    assert check_user_role(doctor_user, "doctor") is True
    assert check_user_role(doctor_user, "super_admin") is False
    assert check_user_role(super_admin_user, "super_admin") is True


def test_check_user_any_role(doctor_user):
    """Test check_user_any_role utility."""
    assert check_user_any_role(doctor_user, ["doctor", "nurse"]) is True
    assert check_user_any_role(doctor_user, ["lab_technician", "pharmacist"]) is False


def test_check_user_permission(doctor_user, super_admin_user):
    """Test check_user_permission utility and super admin bypass."""
    # Doctor has patient:read permission
    assert check_user_permission(doctor_user, "patient", "read") is True
    assert check_user_permission(doctor_user, "patient", "delete") is False

    # Super admin bypasses all permission checks
    assert check_user_permission(super_admin_user, "patient", "delete") is True
    assert check_user_permission(super_admin_user, "user", "manage") is True


# ── 2. Authorization Dependency Classes ─────────────────────────
def test_require_permission_dependency(doctor_user):
    """Test RequirePermission dependency class."""
    dep = RequirePermission("patient", "read")
    assert dep(doctor_user) is True

    dep_forbidden = RequirePermission("patient", "delete")
    with pytest.raises(HTTPException) as exc_info:
        dep_forbidden(doctor_user)
    assert exc_info.value.status_code == 403


def test_require_role_dependency(doctor_user, super_admin_user):
    """Test RequireRole dependency class."""
    dep = RequireRole("doctor")
    assert dep(doctor_user) is True
    assert dep(super_admin_user) is True  # super_admin bypass

    dep_nurse = RequireRole("nurse")
    with pytest.raises(HTTPException) as exc_info:
        dep_nurse(doctor_user)
    assert exc_info.value.status_code == 403


def test_require_any_role_dependency(doctor_user):
    """Test RequireAnyRole dependency class."""
    dep = RequireAnyRole(["doctor", "nurse"])
    assert dep(doctor_user) is True

    dep_invalid = RequireAnyRole(["lab_technician", "pharmacist"])
    with pytest.raises(HTTPException) as exc_info:
        dep_invalid(doctor_user)
    assert exc_info.value.status_code == 403


# ── 3. Access Control Function Decorators ──────────────────────
def test_require_permission_decorator(doctor_user):
    """Test @require_permission decorator."""

    @require_permission("patient", "read")
    def get_patient_data(user: User):
        return "patient_record_content"

    assert get_patient_data(doctor_user) == "patient_record_content"

    @require_permission("patient", "delete")
    def delete_patient_data(user: User):
        return "deleted"

    with pytest.raises(HTTPException) as exc_info:
        delete_patient_data(doctor_user)
    assert exc_info.value.status_code == 403


def test_require_role_decorator(doctor_user):
    """Test @require_role decorator."""

    @require_role("doctor")
    def doctor_only_action(user: User):
        return "ok"

    assert doctor_only_action(doctor_user) == "ok"

    @require_role("super_admin")
    def admin_only_action(user: User):
        return "ok"

    with pytest.raises(HTTPException) as exc_info:
        admin_only_action(doctor_user)
    assert exc_info.value.status_code == 403


# ── 4. Defaults & Seeding Tests ─────────────────────────────────
def test_default_roles_and_permissions_definitions():
    """Verify default roles and permissions lists are non-empty and formatted."""
    assert len(DEFAULT_ROLES) >= 8
    role_names = [r["name"] for r in DEFAULT_ROLES]
    assert "super_admin" in role_names
    assert "doctor" in role_names

    assert len(DEFAULT_PERMISSIONS) > 20
    assert any(p["resource"] == "patient" for p in DEFAULT_PERMISSIONS)


@pytest.mark.asyncio
async def test_seed_rbac_defaults_mocked():
    """Verify seed_rbac_defaults executes queries and commits."""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_result = MagicMock()
    mock_result.scalars.return_value = []
    mock_session.execute.return_value = mock_result

    stats = await seed_rbac_defaults(mock_session)
    assert "permissions_created" in stats
    assert "roles_created" in stats
    assert "mappings_created" in stats
    assert stats["permissions_created"] == len(DEFAULT_PERMISSIONS)
    assert stats["roles_created"] == len(DEFAULT_ROLES)
    mock_session.commit.assert_called_once()
