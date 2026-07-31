"""
Unit tests for input validation, Pydantic schemas, password strength scoring, and security edge cases.
"""

import uuid
from datetime import datetime, timezone
import pytest
from pydantic import ValidationError

from app.schemas.integration import (
    DepartmentCreate,
    DepartmentUpdate,
    OrganizationCreate,
    OrganizationSettingsUpdate,
    OrganizationUpdate,
)
from app.schemas.security import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    UserCreate,
    UserRoleAssignRequest,
    UserRoleRemoveRequest,
    UserUpdate,
)
from app.security.password import (
    validate_password_strength,
    verify_password,
)


def test_user_create_validation_valid():
    """Verify valid UserCreate schema instantiation."""
    user = UserCreate(
        email="valid.user@healthcare.org",
        password="SecurePass123!",
        first_name="John",
        last_name="Doe",
    )
    assert user.email == "valid.user@healthcare.org"
    assert user.first_name == "John"


def test_user_create_validation_invalid_email():
    """Verify UserCreate rejects invalid email format."""
    with pytest.raises(ValidationError):
        UserCreate(
            email="not-an-email",
            password="SecurePass123!",
            first_name="John",
            last_name="Doe",
        )


def test_user_create_validation_missing_fields():
    """Verify UserCreate raises ValidationError when required fields are missing."""
    with pytest.raises(ValidationError):
        UserCreate(email="user@example.com", password="Password123!")


def test_login_request_validation():
    """Verify LoginRequest schema validation."""
    req = LoginRequest(email="admin@healthcare.org", password="AdminPass123!")
    assert req.email == "admin@healthcare.org"
    assert req.password == "AdminPass123!"

    with pytest.raises(ValidationError):
        LoginRequest(email="invalid", password="123")


def test_password_strength_validation_strong():
    """Verify validate_password_strength for strong password."""
    is_valid, score, errors = validate_password_strength("ComplexPass123!")
    assert is_valid is True
    assert score == 100
    assert len(errors) == 0


def test_password_strength_validation_weak_cases():
    """Verify validate_password_strength for various weak passwords."""
    # Too short
    is_valid, score, errors = validate_password_strength("Short1!")
    assert is_valid is False
    assert any("at least 8 characters" in e for e in errors)

    # Missing uppercase
    is_valid, score, errors = validate_password_strength("lowercase123!")
    assert is_valid is False
    assert any("uppercase" in e for e in errors)

    # Missing lowercase
    is_valid, score, errors = validate_password_strength("UPPERCASE123!")
    assert is_valid is False
    assert any("lowercase" in e for e in errors)

    # Missing digit
    is_valid, score, errors = validate_password_strength("NoDigitsHere!")
    assert is_valid is False
    assert any("numeric digit" in e for e in errors)

    # Missing special char
    is_valid, score, errors = validate_password_strength("NoSpecialChar123")
    assert is_valid is False
    assert any("special character" in e for e in errors)

    # Empty string
    is_valid, score, errors = validate_password_strength("")
    assert is_valid is False
    assert score == 0


def test_organization_create_validation():
    """Verify OrganizationCreate Pydantic schema validation."""
    org = OrganizationCreate(
        name="General Hospital",
        code="GH-001",
        email="contact@ghospital.org",
        phone="+1-555-0100",
        address_line_1="123 Health Way",
        city="Chicago",
        state="IL",
        country="USA",
        postal_code="60601",
    )
    assert org.code == "GH-001"
    assert org.type == "private"  # Default type

    # Invalid code / email
    with pytest.raises(ValidationError):
        OrganizationCreate(
            name="General Hospital",
            code="GH-001",
            email="invalid-email",
            phone="+1-555-0100",
            address_line_1="123 Health Way",
            city="Chicago",
            state="IL",
            country="USA",
            postal_code="60601",
        )


def test_department_create_validation():
    """Verify DepartmentCreate schema validation."""
    hospital_id = uuid.uuid4()
    dept = DepartmentCreate(
        hospital_id=hospital_id,
        name="Cardiology",
        code="CARD",
        description="Heart center",
        floor="3rd Floor",
        phone_extension="300",
    )
    assert dept.hospital_id == hospital_id
    assert dept.code == "CARD"

    # Missing required hospital_id
    with pytest.raises(ValidationError):
        DepartmentCreate(
            name="Cardiology",
            code="CARD",
        )


def test_user_role_assign_and_remove_validation():
    """Verify UserRoleAssignRequest and UserRoleRemoveRequest schema validation."""
    role_id1 = uuid.uuid4()
    role_id2 = uuid.uuid4()

    assign_req = UserRoleAssignRequest(role_ids=[role_id1, role_id2])
    assert len(assign_req.role_ids) == 2

    remove_req = UserRoleRemoveRequest(role_ids=[role_id1])
    assert len(remove_req.role_ids) == 1

    with pytest.raises(ValidationError):
        UserRoleAssignRequest(role_ids=[])
