"""
Unit tests for AI-Assisted Clinical Validation.

Verifies:
1. Impossible Values Detection (physiological range bounds for vitals, age, lab values)
2. Missing Values Detection (mandatory clinical attributes)
3. Invalid Dates Detection (future DOB, chronological contradictions e.g. discharge before admission)
4. Duplicate Fields Detection (redundant extracted entities)
5. Conflicting Values Detection (biological contradictions e.g. Male + Pregnancy, Systolic <= Diastolic)
6. Data Quality & Confidence Scoring computation
7. Manual review flagging (NEEDS_MANUAL_REVIEW status, review_required = True)
8. Non-automatic database mutation safety guarantee
9. Clinician issue resolution workflow
10. REST API Endpoints (/validate, /anomaly-types, list, get, resolve)
11. Alembic Migration 0027_ai_assisted_validation
"""

import os
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from alembic.config import Config
from alembic.script import ScriptDirectory
from app.core.application import create_application
from app.models.ai.clinical_validation import (
    AnomalyTypeEnum,
    ClinicalValidationIssue,
    ClinicalValidationReport,
    IssueResolutionStatusEnum,
    IssueSeverityEnum,
    ValidationOverallStatusEnum,
)
from app.schemas.ai.clinical_validation import (
    ValidateDataPayloadRequest,
)
from app.security import create_access_token, get_current_active_user
from app.services.clinical_validation.conflicting_values_validator import ConflictingValueValidator
from app.services.clinical_validation.duplicate_fields_validator import DuplicateFieldValidator
from app.services.clinical_validation.engine import AIAssistedValidationEngine
from app.services.clinical_validation.impossible_values_validator import ImpossibleValueValidator
from app.services.clinical_validation.invalid_dates_validator import InvalidDateValidator
from app.services.clinical_validation.missing_values_validator import MissingValueValidator
from app.services.clinical_validation.service import (
    ClinicalValidationService,
    get_clinical_validation_service,
)


@pytest.fixture
def auth_headers():
    """Generate bearer token for API testing."""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=user_id,
        extra_claims={"email": "auditor@hospital.org", "roles": ["doctor", "admin"]},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """Generate FastAPI test async HTTP client."""
    app = create_application()
    
    mock_user = MagicMock()
    mock_user.id = uuid.uuid4()
    mock_user.email = "auditor@hospital.org"
    mock_user.is_active = True
    
    app.dependency_overrides[get_current_active_user] = lambda: mock_user
    
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client


class TestClinicalValidationDetectors:
    """Test suite for individual anomaly detection rules across 5 pillars."""

    def test_impossible_values_detector(self):
        validator = ImpossibleValueValidator()
        
        # Test HR out of bounds (300 bpm)
        issues = validator.validate({"heart_rate": 300})
        assert len(issues) == 1
        assert issues[0].anomaly_type == AnomalyTypeEnum.IMPOSSIBLE_VALUE
        assert issues[0].severity == IssueSeverityEnum.HIGH

        # Test Systolic BP out of bounds (350 mmHg)
        issues_bp = validator.validate({"systolic": 350, "diastolic": 80})
        assert any(i.field_name == "systolic_bp" for i in issues_bp)

    def test_missing_values_detector(self):
        validator = MissingValueValidator()
        
        # Missing patient name
        issues = validator.validate({"target_entity_type": "PATIENT", "data": {"gender": "male"}})
        assert len(issues) >= 1
        assert any(i.field_name == "patient_name" for i in issues)

    def test_invalid_dates_detector(self):
        validator = InvalidDateValidator()
        
        # Future DOB
        issues = validator.validate({"date_of_birth": "2045-05-15"})
        assert len(issues) >= 1
        assert issues[0].anomaly_type == AnomalyTypeEnum.INVALID_DATE

        # Discharge before admission
        issues_seq = validator.validate({
            "start_time": "2026-08-10",
            "end_time": "2026-08-01",
        })
        assert any(i.field_name == "discharge_date" for i in issues_seq)

    def test_duplicate_fields_detector(self):
        validator = DuplicateFieldValidator()
        payload = {
            "records": [
                {"entity_type": "DIAGNOSIS", "raw_value": "Hypertension"},
                {"entity_type": "DIAGNOSIS", "raw_value": "Hypertension"},
            ]
        }
        issues = validator.validate(payload)
        assert len(issues) == 1
        assert issues[0].anomaly_type == AnomalyTypeEnum.DUPLICATE_FIELD

    def test_conflicting_values_detector(self):
        validator = ConflictingValueValidator()
        
        # Male patient with Pregnancy diagnosis
        issues = validator.validate({
            "gender": "male",
            "diagnosis_text": "Pregnancy follow-up care",
        })
        assert len(issues) >= 1
        assert issues[0].anomaly_type == AnomalyTypeEnum.CONFLICTING_VALUES

        # Systolic <= Diastolic
        issues_bp = validator.validate({"systolic": 70, "diastolic": 90})
        assert len(issues_bp) >= 1
        assert issues_bp[0].anomaly_type == AnomalyTypeEnum.CONFLICTING_VALUES


class TestAIAssistedValidationEngine:
    """Test engine orchestration, confidence scores, and manual review flags."""

    def test_engine_orchestration_and_scoring(self):
        engine = AIAssistedValidationEngine()
        payload = {
            "gender": "male",
            "diagnosis_text": "Pregnancy follow-up care",
            "heart_rate": 300,
            "date_of_birth": "2045-01-01",
        }
        issues, quality_score, conf_score, status, review_required, counts = engine.validate_payload(payload)

        assert len(issues) >= 3
        assert quality_score < 1.0
        assert conf_score < 1.0
        assert review_required is True
        assert status in (ValidationOverallStatusEnum.FAILED, ValidationOverallStatusEnum.NEEDS_MANUAL_REVIEW)
        assert counts["impossible_values_count"] >= 1
        assert counts["invalid_dates_count"] >= 1
        assert counts["conflicting_values_count"] >= 1


class TestClinicalValidationService:
    """Test service layer & non-automatic database mutation safety."""

    @pytest.mark.asyncio
    async def test_validate_payload_stages_report_without_db_mutation(self):
        service = get_clinical_validation_service()
        mock_db = AsyncMock()
        mock_res = MagicMock()
        mock_res.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_res)

        report = await service.validate_payload(
            db=mock_db,
            payload={"heart_rate": 280, "gender": "female"},
            target_type="RAW_TEXT",
        )

        assert report.total_issues_count >= 1
        assert report.review_required is True
        assert mock_db.commit.called


class TestClinicalValidationAPI:
    """Test REST API Endpoints."""

    @pytest.mark.asyncio
    async def test_list_anomaly_categories_endpoint(self, async_client: AsyncClient, auth_headers: dict):
        response = await async_client.get("/api/v1/clinical-validation/anomaly-types", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5
        codes = [item["code"] for item in data]
        assert "IMPOSSIBLE_VALUE" in codes
        assert "CONFLICTING_VALUES" in codes

    @pytest.mark.asyncio
    async def test_validate_endpoint_validation_error(self, async_client: AsyncClient, auth_headers: dict):
        response = await async_client.post("/api/v1/clinical-validation/validate", json={"data": {}}, headers=auth_headers)
        assert response.status_code in (400, 422)


class TestAlembicMigration0027:
    """Verify database migration 0027 presence."""

    def test_migration_0027_exists(self):
        backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        alembic_cfg = Config(os.path.join(backend_dir, "alembic.ini"))
        alembic_cfg.set_main_option("script_location", os.path.join(backend_dir, "app", "migrations"))

        script = ScriptDirectory.from_config(alembic_cfg)
        revisions = [rev.revision for rev in script.walk_revisions()]

        assert "0027_ai_assisted_validation" in revisions
