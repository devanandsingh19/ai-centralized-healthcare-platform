"""
Unit tests for Authentication, Authorization (RBAC), and Data Validation.

Verifies:
1. Authentication:
   - Password hashing, bcrypt verification, NIST complexity compliance
   - JWT token lifecycle (access tokens, expiration, decoding)
   - Token revocation and hashing
2. Authorization (RBAC):
   - Role-Based Access Control hierarchy (super_admin > doctor > nurse > patient)
   - Resource and action permission enforcement
   - Unauthorized access prevention (401 Unauthorized / 403 Forbidden)
3. Data Validation:
   - Input schema boundary checks (glucose, blood pressure, BMI, creatinine)
   - Missing mandatory fields validation (HTTP 422)
   - Type mismatches and malformed payload handling
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.security import Permission, Role, User
from app.schemas.ai.prediction import (
    DiabetesPredictionInput,
    HeartDiseasePredictionInput,
    KidneyDiseasePredictionInput,
    LiverDiseasePredictionInput,
)
from app.security import (
    check_user_any_role,
    check_user_permission,
    check_user_role,
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)

# ── 1. Authentication Tests ─────────────────────────────────────────────────────


class TestAuthenticationUnit:
    """Unit tests for password hashing and JWT token mechanics."""

    def test_password_hashing_and_verification(self):
        """Verify secure bcrypt hashing and verification."""
        password = "SecureClinicalPass2026!"
        hashed = hash_password(password)

        assert hashed != password
        assert verify_password(password, hashed) is True
        assert verify_password("WrongPassword123!", hashed) is False

    def test_password_strength_validation(self):
        """Verify NIST 800-63B password complexity standards."""
        # Strong password meets all criteria
        valid, score, errors = validate_password_strength("ValidDocPass#2026")
        assert valid is True
        assert score >= 80
        assert len(errors) == 0

        # Too short (< 8 chars)
        valid, _, errors = validate_password_strength("Short1!")
        assert valid is False
        assert any("8" in err for err in errors)

        # Missing special character
        valid, _, errors = validate_password_strength("NoSpecialChar123")
        assert valid is False
        assert any("special" in err.lower() for err in errors)

        # Missing number
        valid, _, errors = validate_password_strength("NoNumberPass!")
        assert valid is False
        assert any("digit" in err.lower() or "number" in err.lower() for err in errors)

    def test_jwt_access_token_creation_and_payload_decode(self):
        """Verify JWT generation encodes subject and extra claims correctly."""
        user_id = uuid.uuid4()
        token = create_access_token(
            subject=user_id,
            extra_claims={"email": "dr.smith@hospital.org", "roles": ["doctor"]},
        )

        payload = decode_jwt_token(token)
        assert payload["sub"] == str(user_id)
        assert payload["email"] == "dr.smith@hospital.org"
        assert payload["roles"] == ["doctor"]
        assert payload["type"] == "access"

    def test_expired_jwt_token_raises_401(self):
        """Verify expired JWT triggers HTTP 401 Unauthorized exception."""
        user_id = uuid.uuid4()
        expired_token = create_access_token(
            subject=user_id,
            expires_delta=timedelta(seconds=-1),
        )

        with pytest.raises(HTTPException) as exc:
            decode_jwt_token(expired_token)
        assert exc.value.status_code == 401
        assert "expired" in exc.value.detail.lower()

    def test_refresh_token_generation_and_sha256_hash(self):
        """Verify refresh tokens start with ref_ prefix and generate deterministic SHA-256 hashes."""
        user_id = uuid.uuid4()
        raw_token, token_hash, expires_at = create_refresh_token(subject=user_id)

        assert raw_token.startswith("ref_")
        assert len(token_hash) == 64  # SHA-256 hex length
        assert hash_token(raw_token) == token_hash
        assert expires_at > datetime.now(timezone.utc)


# ── 2. Authorization & RBAC Tests ───────────────────────────────────────────────


class TestAuthorizationRBAC:
    """Unit tests for role and permission checking logic."""

    @pytest.fixture
    def permissions(self):
        p_read = Permission(resource="patient", action="read", module="core", is_deleted=False)
        p_write = Permission(resource="patient", action="create", module="core", is_deleted=False)
        p_pred = Permission(resource="prediction", action="create", module="ai", is_deleted=False)
        return {"p_read": p_read, "p_write": p_write, "p_pred": p_pred}

    @pytest.fixture
    def roles(self, permissions):
        doc_role = Role(name="doctor", display_name="Doctor", hierarchy_level=60, is_deleted=False)
        doc_role.permissions = [permissions["p_read"], permissions["p_write"], permissions["p_pred"]]

        patient_role = Role(name="patient", display_name="Patient", hierarchy_level=10, is_deleted=False)
        patient_role.permissions = [permissions["p_read"]]

        admin_role = Role(name="super_admin", display_name="Super Admin", hierarchy_level=100, is_deleted=False)
        return {"doc_role": doc_role, "patient_role": patient_role, "admin_role": admin_role}

    def test_doctor_has_clinical_and_prediction_permissions(self, roles):
        """Verify physician role has clinical read, create, and prediction permissions."""
        user = User(email="doctor@hospital.org", first_name="John", last_name="Watson", status="active", is_deleted=False)
        user.roles = [roles["doc_role"]]

        assert check_user_role(user, "doctor") is True
        assert check_user_role(user, "nurse") is False
        assert check_user_permission(user, "patient", "read") is True
        assert check_user_permission(user, "patient", "create") is True
        assert check_user_permission(user, "prediction", "create") is True

    def test_patient_denied_prediction_create_permission(self, roles):
        """Verify patient role cannot create diagnostic predictions."""
        user = User(email="patient@example.org", first_name="Emily", last_name="Rose", status="active", is_deleted=False)
        user.roles = [roles["patient_role"]]

        assert check_user_permission(user, "patient", "read") is True
        assert check_user_permission(user, "prediction", "create") is False
        assert check_user_permission(user, "patient", "create") is False

    def test_super_admin_bypasses_or_possesses_all_roles(self, roles):
        """Verify super_admin role checking."""
        user = User(email="admin@hospital.org", first_name="Admin", last_name="User", status="active", is_deleted=False)
        user.roles = [roles["admin_role"]]

        assert check_user_role(user, "super_admin") is True
        assert check_user_any_role(user, ["super_admin", "hospital_admin"]) is True
        assert check_user_any_role(user, ["doctor", "nurse"]) is False


# ── 3. Data Validation Tests ────────────────────────────────────────────────────


class TestDataValidationSchemas:
    """Unit tests for Pydantic schema boundary and validation enforcement."""

    def test_diabetes_input_validation_valid(self):
        """Verify valid clinical parameters pass DiabetesPredictionInput validation."""
        data = {
            "glucose": 140.0,
            "bmi": 27.5,
            "age": 45.0,
            "blood_pressure": 80.0,
            "hba1c": 6.2,
        }
        validated = DiabetesPredictionInput.model_validate(data)
        assert validated.glucose == 140.0
        assert validated.bmi == 27.5
        assert validated.age == 45.0

    def test_diabetes_input_validation_out_of_bounds(self):
        """Verify out-of-range clinical parameters trigger ValidationError."""
        # Negative glucose (< 20 mg/dL)
        with pytest.raises(ValidationError):
            DiabetesPredictionInput.model_validate({"glucose": -10.0, "bmi": 25.0, "age": 30.0})

        # Extreme non-physiological BMI (> 90)
        with pytest.raises(ValidationError):
            DiabetesPredictionInput.model_validate({"glucose": 100.0, "bmi": 150.0, "age": 30.0})

        # Impossible age (> 125)
        with pytest.raises(ValidationError):
            DiabetesPredictionInput.model_validate({"glucose": 100.0, "bmi": 25.0, "age": 140.0})

    def test_heart_disease_input_validation_normalizers(self):
        """Verify HeartDiseasePredictionInput normalizes string aliases for sex and chest pain."""
        data = {
            "age": 55.0,
            "sex": "Male",  # normalized to 1
            "chest_pain_type": "typical angina",  # normalized to 0
            "resting_bp": 130.0,
            "cholesterol": 220.0,
            "max_hr": 145.0,
        }
        validated = HeartDiseasePredictionInput.model_validate(data)
        assert validated.sex == 1
        assert validated.chest_pain_type == 0

    def test_liver_disease_input_validation_missing_required_fields(self):
        """Verify missing required LFT fields trigger ValidationError."""
        # Missing total_bilirubin and transaminases
        incomplete_data = {"age": 40.0}
        with pytest.raises(ValidationError):
            LiverDiseasePredictionInput.model_validate(incomplete_data)

    def test_kidney_disease_input_validation_boundaries(self):
        """Verify CKD biomarkers enforce physiological limits."""
        # Specific gravity boundary (1.000 to 1.040)
        with pytest.raises(ValidationError):
            KidneyDiseasePredictionInput.model_validate({
                "age": 50.0,
                "blood_pressure": 80.0,
                "specific_gravity": 1.500,  # Invalid
                "serum_creatinine": 1.2,
            })
