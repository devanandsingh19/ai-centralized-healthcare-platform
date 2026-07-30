"""Unit tests for Security ORM Models (User, Role, Permission, UserRole, RolePermission) and Pydantic Schemas."""

import uuid
from datetime import datetime, timezone

from app.models.security import Permission, Role, RolePermission, User, UserRole
from app.schemas.security import (
    PermissionCreate,
    PermissionRead,
    RoleCreate,
    RoleRead,
    UserCreate,
    UserRead,
)


def test_security_orm_table_names_and_schemas():
    """Verify ORM table names and PostgreSQL schema definitions."""
    assert User.__tablename__ == "users"
    assert User.__table_args__["schema"] == "security"

    assert Role.__tablename__ == "roles"
    assert Role.__table_args__["schema"] == "security"

    assert Permission.__tablename__ == "permissions"
    assert Permission.__table_args__[1]["schema"] == "security"

    assert UserRole.__tablename__ == "user_roles"
    assert UserRole.__table_args__[1]["schema"] == "security"

    assert RolePermission.__tablename__ == "role_permissions"
    assert RolePermission.__table_args__[1]["schema"] == "security"


def test_user_model_instantiation():
    """Verify User ORM model attributes and full_name property."""
    user = User(
        email="doctor@hospital.org",
        password_hash="hashed_secret_123",
        first_name="Jane",
        last_name="Doe",
        phone="+1234567890",
        status="active",
        is_mfa_enabled=False,
        failed_login_attempts=0,
        is_deleted=False,
    )
    assert user.email == "doctor@hospital.org"
    assert user.full_name == "Jane Doe"
    assert user.status == "active"
    assert user.is_mfa_enabled is False


def test_role_and_permission_relationships_structure():
    """Verify Role and Permission attributes and relationships configuration."""
    role = Role(
        name="doctor",
        display_name="Medical Doctor",
        description="Clinical physician role",
        is_system_role=True,
        hierarchy_level=1,
        is_deleted=False,
    )
    perm = Permission(
        resource="patient_record",
        action="read",
        description="Read patient records",
        module="core",
        is_deleted=False,
    )
    assert role.name == "doctor"
    assert perm.resource == "patient_record"
    assert perm.action == "read"


def test_pydantic_user_schemas_validation():
    """Verify Pydantic UserCreate and UserRead schemas."""
    user_in = UserCreate(
        email="doctor@example.com",
        password="supersecretpassword",
        first_name="John",
        last_name="Smith",
        phone="+1987654321",
    )
    assert user_in.email == "doctor@example.com"
    assert user_in.password == "supersecretpassword"

    user_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    # Validate ORM -> Pydantic conversion
    user_orm = User(
        id=user_id,
        email="doctor@example.com",
        password_hash="hashed_secret",
        first_name="John",
        last_name="Smith",
        status="active",
        is_mfa_enabled=False,
        failed_login_attempts=0,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )

    user_out = UserRead.model_validate(user_orm)
    assert user_out.id == user_id
    assert user_out.email == "doctor@example.com"
    assert user_out.first_name == "John"
    assert not hasattr(user_out, "password_hash")


def test_pydantic_role_and_permission_schemas():
    """Verify Pydantic RoleRead and PermissionRead schemas."""
    perm_id = uuid.uuid4()
    role_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    perm_orm = Permission(
        id=perm_id,
        resource="diagnosis",
        action="create",
        module="core",
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    perm_out = PermissionRead.model_validate(perm_orm)
    assert perm_out.id == perm_id
    assert perm_out.resource == "diagnosis"

    role_orm = Role(
        id=role_id,
        name="hospital_admin",
        display_name="Hospital Administrator",
        is_system_role=True,
        hierarchy_level=10,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    role_out = RoleRead.model_validate(role_orm)
    assert role_out.id == role_id
    assert role_out.name == "hospital_admin"
    assert role_out.hierarchy_level == 10
