"""
Production Security & Healthcare Privacy Compliance Test Suite.

Verifies:
1. Authentication:
   - JWT-based authentication lifecycle
   - Token expiry and refresh token rotation
   - Access token revocation & cache blacklist enforcement
2. Authorization:
   - Role-Based Access Control for Admin, Doctor, Lab, and Pharmacy roles
   - Granular permission enforcement and sensitive endpoint restrictions
3. Data Security:
   - AES / Fernet authenticated encryption & decryption of sensitive PHI/PII
   - Blind indexing for searchability of encrypted data
   - HIPAA Minimum Necessary display masking (SSN / National ID)
   - SQLAlchemy EncryptedString column TypeDecorator
   - Enterprise HTTP security headers & Cache-Control protection on sensitive routes
4. Audit Logging:
   - Comprehensive access logging for patient PHI (who, what, when, IP, user-agent)
   - Admin audit log query endpoint (/api/v1/audit/logs)
   - HIPAA Patient Accounting of Disclosures endpoint (/api/v1/audit/patient/{id})
5. Rate Limiting:
   - Tiered rate limiting with anti-brute-force protection on authentication endpoints
   - Standard X-RateLimit headers and 429 response handling
6. Input Validation:
   - Strict Pydantic schema validation (DOB range, injection protection on names and IDs)
"""

from __future__ import annotations

import asyncio
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from starlette.datastructures import Headers

from app.core.cache import get_cache_service
from app.database import get_db
from app.models.security import AuditLog, Permission, Role, User, UserRole
from app.schemas.core.patient import PatientCreate, PatientRead, PatientUpdate
from app.security import (
    DataEncryptionService,
    EncryptedString,
    RequireAdminRole,
    RequireAnyRole,
    RequireDoctorRole,
    RequireLabRole,
    RequirePermission,
    RequirePharmacyRole,
    RequireRole,
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    get_current_active_user,
    get_current_user,
    get_encryption_service,
    is_access_token_revoked,
    revoke_access_token,
)
from app.services.audit import log_audit_event, log_patient_access_audit
from tests.fixtures.sample_data import create_sample_user, create_sample_role, create_sample_permission


# ─────────────────────────────────────────────────────────────────────────────
# 1. Authentication: JWT Lifecycle, Expiry, and Token Revocation
# ─────────────────────────────────────────────────────────────────────────────
class TestAuthenticationSecurity:
    """Test JWT token generation, expiration enforcement, and cache blacklist revocation."""

    def test_jwt_access_token_creation_and_claims(self):
        """Verify access token contains subject, type, exp, iat, and unique jti."""
        user_id = uuid.uuid4()
        token = create_access_token(
            subject=user_id,
            extra_claims={"email": "surgeon@hospital.org", "hospital_id": str(uuid.uuid4())},
        )
        payload = decode_jwt_token(token)

        assert payload["sub"] == str(user_id)
        assert payload["type"] == "access"
        assert payload["email"] == "surgeon@hospital.org"
        assert "hospital_id" in payload
        assert "jti" in payload
        assert len(payload["jti"]) >= 16
        assert payload["exp"] > payload["iat"]

    def test_jwt_token_expiration_enforcement(self):
        """Verify expired token is rejected with 401 Unauthorized."""
        user_id = uuid.uuid4()
        expired_token = create_access_token(
            subject=user_id,
            expires_delta=timedelta(seconds=-30),
        )

        with pytest.raises(HTTPException) as exc_info:
            decode_jwt_token(expired_token)
        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert "expired" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_access_token_revocation_blacklist(self):
        """Verify revoking an access token prevents subsequent authentication."""
        user_id = uuid.uuid4()
        token = create_access_token(subject=user_id)

        cache = get_cache_service()
        await cache.clear()

        # Initially not revoked
        assert await is_access_token_revoked(token) is False

        # Revoke token
        await revoke_access_token(token, ttl_seconds=60)
        assert await is_access_token_revoked(token) is True

    @pytest.mark.asyncio
    async def test_get_current_user_rejects_revoked_token(self):
        """Verify get_current_user dependency rejects blacklisted access tokens."""
        user_id = uuid.uuid4()
        token = create_access_token(subject=user_id)

        cache = get_cache_service()
        await cache.clear()
        await revoke_access_token(token, ttl_seconds=60)

        mock_creds = MagicMock()
        mock_creds.credentials = token
        mock_db = AsyncMock()

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(mock_creds, mock_db)
        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert "revoked" in str(exc_info.value.detail).lower()

    def test_refresh_token_rotation_and_hash(self):
        """Verify refresh tokens have distinct secrets and secure SHA-256 hashes."""
        user_id = uuid.uuid4()
        raw1, hash1, exp1 = create_refresh_token(user_id)
        raw2, hash2, exp2 = create_refresh_token(user_id)

        assert raw1 != raw2
        assert hash1 != hash2
        assert raw1.startswith("ref_")
        assert len(hash1) == 64  # SHA-256 hex length
        assert exp1 > datetime.now(timezone.utc)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Authorization: Role-Based Access Control (Admin, Doctor, Lab, Pharmacy)
# ─────────────────────────────────────────────────────────────────────────────
class TestRoleBasedAccessControl:
    """Test RBAC enforcement across Admin, Doctor, Lab, and Pharmacy roles."""

    def _build_user_with_role(self, role_name: str) -> User:
        """Helper to create User model instance with a specified role."""
        role = Role(
            id=uuid.uuid4(),
            name=role_name,
            display_name=role_name.capitalize(),
            is_deleted=False,
        )
        user = User(
            id=uuid.uuid4(),
            email=f"{role_name}@hospital.org",
            first_name="Test",
            last_name="User",
            status="active",
            is_deleted=False,
        )
        user.roles = [role]
        return user

    def test_require_admin_role_allows_super_and_hospital_admin(self):
        """Verify RequireAdminRole permits super_admin and hospital_admin, rejects others."""
        guard = RequireAdminRole()

        super_admin = self._build_user_with_role("super_admin")
        hosp_admin = self._build_user_with_role("hospital_admin")
        doctor = self._build_user_with_role("doctor")
        nurse = self._build_user_with_role("nurse")

        assert guard(user=super_admin) == super_admin
        assert guard(user=hosp_admin) == hosp_admin

        with pytest.raises(HTTPException) as exc1:
            guard(user=doctor)
        assert exc1.value.status_code == status.HTTP_403_FORBIDDEN

        with pytest.raises(HTTPException) as exc2:
            guard(user=nurse)
        assert exc2.value.status_code == status.HTTP_403_FORBIDDEN

    def test_require_doctor_role_allows_doctor_and_admin(self):
        """Verify RequireDoctorRole permits doctor and super_admin, rejects pharmacist/lab."""
        guard = RequireDoctorRole()

        doctor = self._build_user_with_role("doctor")
        super_admin = self._build_user_with_role("super_admin")
        pharmacist = self._build_user_with_role("pharmacist")
        lab_tech = self._build_user_with_role("lab_technician")

        assert guard(user=doctor) == doctor
        assert guard(user=super_admin) == super_admin

        with pytest.raises(HTTPException) as exc:
            guard(user=pharmacist)
        assert exc.value.status_code == status.HTTP_403_FORBIDDEN

        with pytest.raises(HTTPException) as exc2:
            guard(user=lab_tech)
        assert exc2.value.status_code == status.HTTP_403_FORBIDDEN

    def test_require_lab_role_allows_lab_technician_and_admin(self):
        """Verify RequireLabRole permits lab_technician and super_admin, rejects doctor/patient."""
        guard = RequireLabRole()

        lab_tech = self._build_user_with_role("lab_technician")
        super_admin = self._build_user_with_role("super_admin")
        doctor = self._build_user_with_role("doctor")

        assert guard(user=lab_tech) == lab_tech
        assert guard(user=super_admin) == super_admin

        with pytest.raises(HTTPException) as exc:
            guard(user=doctor)
        assert exc.value.status_code == status.HTTP_403_FORBIDDEN

    def test_require_pharmacy_role_allows_pharmacist_and_admin(self):
        """Verify RequirePharmacyRole permits pharmacist and super_admin, rejects nurse/doctor."""
        guard = RequirePharmacyRole()

        pharmacist = self._build_user_with_role("pharmacist")
        super_admin = self._build_user_with_role("super_admin")
        nurse = self._build_user_with_role("nurse")

        assert guard(user=pharmacist) == pharmacist
        assert guard(user=super_admin) == super_admin

        with pytest.raises(HTTPException) as exc:
            guard(user=nurse)
        assert exc.value.status_code == status.HTTP_403_FORBIDDEN

    def test_require_any_role_allows_union_of_authorized_roles(self):
        """Verify RequireAnyRole permits any role in designated list."""
        guard = RequireAnyRole(["doctor", "nurse"])

        doctor = self._build_user_with_role("doctor")
        nurse = self._build_user_with_role("nurse")
        lab = self._build_user_with_role("lab_technician")

        assert guard(user=doctor) is True
        assert guard(user=nurse) is True

        with pytest.raises(HTTPException) as exc:
            guard(user=lab)
        assert exc.value.status_code == status.HTTP_403_FORBIDDEN


# ─────────────────────────────────────────────────────────────────────────────
# 3. Data Security: Encryption, Masking, Blind Indexing, and Headers
# ─────────────────────────────────────────────────────────────────────────────
class TestDataSecurityAndEncryption:
    """Test cryptographic protection of sensitive patient fields and API response headers."""

    def test_field_level_encryption_roundtrip(self):
        """Verify AES authenticated encryption and decryption of sensitive string values."""
        service = get_encryption_service()
        raw_national_id = "987-65-4321"

        encrypted = service.encrypt(raw_national_id)
        assert encrypted != raw_national_id
        assert encrypted.startswith("enc:")

        decrypted = service.decrypt(encrypted)
        assert decrypted == raw_national_id

    def test_encryption_handles_null_empty_and_legacy_unencrypted(self):
        """Verify encryption service handles nulls, empties, and legacy plaintexts gracefully."""
        service = get_encryption_service()

        assert service.encrypt(None) is None
        assert service.encrypt("") == ""
        assert service.decrypt(None) is None
        assert service.decrypt("") == ""

        # Legacy unencrypted database text (does not start with enc:)
        assert service.decrypt("PLAIN_TEXT_UNENCRYPTED") == "PLAIN_TEXT_UNENCRYPTED"

    def test_deterministic_blind_indexing_for_search(self):
        """Verify blind indexing produces consistent HMAC digests for exact matching without decryption."""
        service = get_encryption_service()
        ssn1 = "123-45-6789"
        ssn2 = "123-45-6789"
        ssn3 = "999-99-9999"

        b_idx1 = service.generate_blind_index(ssn1)
        b_idx2 = service.generate_blind_index(ssn2)
        b_idx3 = service.generate_blind_index(ssn3)

        assert b_idx1 is not None
        assert b_idx1 == b_idx2
        assert b_idx1 != b_idx3
        assert len(b_idx1) == 64

    def test_hipaa_minimum_necessary_masking(self):
        """Verify mask_sensitive masks SSN and identifiers while preserving last 4 characters."""
        service = get_encryption_service()

        # SSN standard format
        masked_ssn = service.mask_sensitive("123-45-6789")
        assert masked_ssn == "***-**-6789"

        # Alphanumeric national ID
        masked_nat = service.mask_sensitive("US987654321")
        assert masked_nat == "*******4321"

        # Short values
        assert service.mask_sensitive("123") == "***"

    def test_sqlalchemy_encrypted_string_type_decorator(self):
        """Verify EncryptedString processes bind params and result values correctly."""
        enc_type = EncryptedString()

        bound = enc_type.process_bind_param("SECRET_PHI_VALUE", None)
        assert bound.startswith("enc:")

        result = enc_type.process_result_value(bound, None)
        assert result == "SECRET_PHI_VALUE"

    @pytest.mark.asyncio
    async def test_security_headers_and_phi_cache_control(self, client):
        """Verify CSP, HSTS, and PHI Cache-Control no-store headers on sensitive routes."""
        resp = await client.get("/api/v1/patients")
        headers = resp.headers

        # Enterprise security headers
        assert "Content-Security-Policy" in headers
        assert "default-src 'self'" in headers["Content-Security-Policy"]
        assert headers["X-Frame-Options"] == "DENY"
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert "Strict-Transport-Security" in headers

        # HIPAA Privacy Cache-Control protection
        assert "no-store" in headers.get("Cache-Control", "")
        assert "no-cache" in headers.get("Cache-Control", "")
        assert headers.get("Pragma") == "no-cache"


# ─────────────────────────────────────────────────────────────────────────────
# 4. Audit Logging: Patient PHI Access Tracking and Accounting of Disclosures
# ─────────────────────────────────────────────────────────────────────────────
class TestAuditLoggingSecurity:
    """Test comprehensive audit trail of patient PHI access and audit log endpoints."""

    @pytest.mark.asyncio
    async def test_log_patient_access_audit_records_phi_access(self):
        """Verify log_patient_access_audit captures actor, patient, client IP, and action."""
        mock_db = AsyncMock()
        mock_db.add = MagicMock()

        user_id = uuid.uuid4()
        patient_id = uuid.uuid4()

        mock_request = MagicMock()
        mock_request.client.host = "192.168.1.100"
        mock_request.headers.get.return_value = "Mozilla/5.0 MedicalPortal/1.0"
        mock_request.state.correlation_id = "corr-test-audit-123"

        audit_entry = await log_patient_access_audit(
            db=mock_db,
            user_id=user_id,
            patient_id=patient_id,
            action="patient.view_profile",
            request=mock_request,
            details={"department": "Cardiology"},
        )

        assert isinstance(audit_entry, AuditLog)
        assert audit_entry.action == "patient.view_profile"
        assert audit_entry.resource_type == "patient"
        assert audit_entry.resource_id == patient_id
        assert audit_entry.user_id == user_id
        assert audit_entry.ip_address == "192.168.1.100"
        assert audit_entry.user_agent == "Mozilla/5.0 MedicalPortal/1.0"
        assert audit_entry.metadata_json["correlation_id"] == "corr-test-audit-123"
        assert audit_entry.metadata_json["department"] == "Cardiology"
        assert mock_db.add.called

    @pytest.mark.asyncio
    async def test_audit_logs_endpoint_restricted_to_admin(self, client, auth_headers, sample_user):
        """Verify GET /api/v1/audit/logs allows admins and rejects unauthorized roles."""
        admin_role = Role(id=uuid.uuid4(), name="super_admin", is_deleted=False)
        sample_user.roles = [admin_role]

        mock_session = AsyncMock()
        mock_res = MagicMock()
        mock_res.scalar.return_value = 0
        mock_res.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_res

        client.app.dependency_overrides[get_current_user] = lambda: sample_user
        client.app.dependency_overrides[get_current_active_user] = lambda: sample_user
        client.app.dependency_overrides[get_db] = lambda: mock_session

        try:
            resp = await client.get("/api/v1/audit/logs", headers=auth_headers)
            assert resp.status_code == 200
            data = resp.json()
            assert "items" in data
            assert data["total"] == 0

            # Test non-admin user is rejected
            doctor_role = Role(id=uuid.uuid4(), name="doctor", is_deleted=False)
            sample_user.roles = [doctor_role]
            resp_forbidden = await client.get("/api/v1/audit/logs", headers=auth_headers)
            assert resp_forbidden.status_code == 403
        finally:
            client.app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_patient_accounting_of_disclosures_endpoint(self, client, auth_headers, sample_user):
        """Verify GET /api/v1/audit/patient/{id} returns disclosures trail to clinical staff."""
        doctor_role = Role(id=uuid.uuid4(), name="doctor", is_deleted=False)
        sample_user.roles = [doctor_role]

        patient_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        sample_audit = AuditLog(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            action="patient.read",
            resource_type="patient",
            resource_id=patient_id,
            module="core",
            ip_address="127.0.0.1",
            user_agent="PytestClient",
            severity="info",
            created_at=now,
        )

        mock_session = AsyncMock()
        mock_res_count = MagicMock()
        mock_res_count.scalar.return_value = 1

        mock_res_logs = MagicMock()
        mock_res_logs.scalars.return_value.all.return_value = [sample_audit]

        mock_session.execute.side_effect = [mock_res_count, mock_res_logs]

        client.app.dependency_overrides[get_current_user] = lambda: sample_user
        client.app.dependency_overrides[get_current_active_user] = lambda: sample_user
        client.app.dependency_overrides[get_db] = lambda: mock_session

        try:
            resp = await client.get(f"/api/v1/audit/patient/{patient_id}", headers=auth_headers)
            assert resp.status_code == 200
            data = resp.json()
            assert data["total"] == 1
            assert len(data["items"]) == 1
            assert data["items"][0]["action"] == "patient.read"
            assert data["items"][0]["resource_id"] == str(patient_id)
        finally:
            client.app.dependency_overrides.clear()


# ─────────────────────────────────────────────────────────────────────────────
# 5. Rate Limiting: Tiered Protection & Brute Force Prevention
# ─────────────────────────────────────────────────────────────────────────────
class TestRateLimitingSecurity:
    """Test sliding window rate limits on general and sensitive auth routes."""

    @pytest.mark.asyncio
    async def test_rate_limiting_enforcement_and_headers(self, client):
        """Verify RateLimitMiddleware includes X-RateLimit headers on responses."""
        resp = await client.post("/api/v1/auth/logout", json={})
        assert resp.status_code in (200, 422)
        assert "X-RateLimit-Limit" in resp.headers
        assert "X-RateLimit-Remaining" in resp.headers
        assert "X-RateLimit-Reset" in resp.headers

    @pytest.mark.asyncio
    async def test_auth_route_strict_threshold_exceeded(self):
        """Verify hitting auth tier limits returns 429 Too Many Requests with Retry-After header."""
        from app.middleware.rate_limit import RateLimitMiddleware

        test_app = FastAPI()
        test_app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=100,
            route_limits={"/sensitive-auth": 3},
        )

        @test_app.get("/sensitive-auth")
        def sensitive_endpoint():
            return {"status": "ok"}

        async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://testserver") as test_client:
            # 3 requests succeed
            for _ in range(3):
                r = await test_client.get("/sensitive-auth")
                assert r.status_code == 200

            # 4th request triggers rate limit 429
            r_blocked = await test_client.get("/sensitive-auth")
            assert r_blocked.status_code == 429
            data = r_blocked.json()
            assert "TOO_MANY_REQUESTS" in data["error"]["code"]
            assert "Retry-After" in r_blocked.headers


# ─────────────────────────────────────────────────────────────────────────────
# 6. Input Validation & Privacy Standards
# ─────────────────────────────────────────────────────────────────────────────
class TestInputValidationAndPrivacyStandards:
    """Test strict Pydantic validations against malicious inputs and privacy schemas."""

    def test_future_date_of_birth_rejected(self):
        """Verify date of birth cannot be in the future."""
        tomorrow = date.today() + timedelta(days=1)
        with pytest.raises(ValueError) as exc:
            PatientCreate(
                hospital_id=uuid.uuid4(),
                first_name="John",
                last_name="Doe",
                date_of_birth=tomorrow,
            )
        assert "cannot be in the future" in str(exc.value)

    def test_historical_date_of_birth_range_enforced(self):
        """Verify date of birth cannot be unrealistically far in the past (< 1880)."""
        ancient_date = date(1850, 1, 1)
        with pytest.raises(ValueError) as exc:
            PatientCreate(
                hospital_id=uuid.uuid4(),
                first_name="Ancient",
                last_name="User",
                date_of_birth=ancient_date,
            )
        assert "must be after 1880" in str(exc.value)

    def test_xss_script_injection_in_names_rejected(self):
        """Verify patient name fields reject <script> tags."""
        with pytest.raises(ValueError) as exc:
            PatientCreate(
                hospital_id=uuid.uuid4(),
                first_name="<script>alert('XSS')</script>",
                last_name="Doe",
                date_of_birth=date(1995, 6, 15),
            )
        assert "potential script tag detected" in str(exc.value)

    def test_sql_or_script_injection_in_national_id_rejected(self):
        """Verify national_id field rejects SQL injection / script payloads."""
        with pytest.raises(ValueError) as exc:
            PatientCreate(
                hospital_id=uuid.uuid4(),
                first_name="Alice",
                last_name="Smith",
                date_of_birth=date(1992, 3, 20),
                national_id="US-123; DROP TABLE patients;--",
            )
        assert "potential injection string detected" in str(exc.value)

    def test_patient_read_masked_national_id_property(self):
        """Verify PatientRead provides HIPAA compliant masked_national_id property."""
        now = datetime.now(timezone.utc)
        patient_dto = PatientRead(
            id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            first_name="Bob",
            last_name="Builder",
            date_of_birth=date(1988, 11, 23),
            national_id="123-45-6789",
            email="bob.builder@hospital.org",
            phone="555-123-4567",
            created_at=now,
            updated_at=now,
        )

        assert patient_dto.national_id == "123-45-6789"
        assert patient_dto.masked_national_id == "***-**-6789"
        assert patient_dto.masked_email == "b*********r@hospital.org"
        assert patient_dto.masked_phone == "******4567"

    def test_user_base_xss_script_injection_rejected(self):
        """Verify UserCreate schema rejects malicious script tags in name fields."""
        from app.schemas.security import UserCreate

        with pytest.raises(ValueError) as exc:
            UserCreate(
                email="admin@healthcare.org",
                password="SecurePassword123!",
                first_name="<script>alert(1)</script>",
                last_name="User",
            )
        assert "potential script tag detected" in str(exc.value)

    def test_user_base_phone_injection_rejected(self):
        """Verify UserCreate schema rejects injection payloads in phone field."""
        from app.schemas.security import UserCreate

        with pytest.raises(ValueError) as exc:
            UserCreate(
                email="admin@healthcare.org",
                password="SecurePassword123!",
                first_name="Admin",
                last_name="User",
                phone="123; DROP;--",
            )
        assert "potential injection string detected" in str(exc.value)

    def test_jwt_rejects_non_access_token_type(self):
        """Verify decode_jwt_token rejects tokens with non-access type."""
        import jwt as pyjwt
        from app.config import get_settings

        settings = get_settings()
        payload = {
            "sub": str(uuid.uuid4()),
            "type": "refresh",
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
        }
        token = pyjwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

        with pytest.raises(HTTPException) as exc:
            decode_jwt_token(token)
        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert "Invalid token type" in exc.value.detail

    @pytest.mark.asyncio
    async def test_proxy_forwarded_for_client_ip_rate_limiting(self):
        """Verify RateLimitMiddleware correctly resolves client IP from X-Forwarded-For."""
        from app.middleware.rate_limit import RateLimitMiddleware

        test_app = FastAPI()
        test_app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=2,
            route_limits={"/proxy-test": 2},
        )

        @test_app.get("/proxy-test")
        def proxy_endpoint():
            return {"status": "ok"}

        async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://testserver") as test_client:
            headers = {"X-Forwarded-For": "203.0.113.195, 10.0.0.1"}
            r1 = await test_client.get("/proxy-test", headers=headers)
            assert r1.status_code == 200

            r2 = await test_client.get("/proxy-test", headers=headers)
            assert r2.status_code == 200

            # 3rd request from same forwarded IP is rate-limited
            r3 = await test_client.get("/proxy-test", headers=headers)
            assert r3.status_code == 429
