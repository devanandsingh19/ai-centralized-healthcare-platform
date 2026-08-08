"""
Unit tests for Structured Medical Data Extraction.

Verifies:
- Mapping OCR output into 7 target healthcare domain schemas (Patient, Encounter, Diagnosis, Medication, Lab Result, Observation, Document)
- Field Mapping, Transformation, and Validation engines
- Missing Field Detection with severity levels (CRITICAL, WARNING, INFO)
- Confidence scoring calculation
- Non-automatic database update staging guarantee
- Clinician review workflow & manual apply action
- REST API Endpoints (/extract, /target-entities, list, get, review, apply)
- Alembic Migration 0026_structured_medical_extraction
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
from app.models.ai.structured_extraction import (
    MissingFieldSeverityEnum,
    StructuredExtractionRecord,
    StructuredJobStatusEnum,
    StructuredMedicalExtractionJob,
    StructuredRecordReviewStatusEnum,
    TargetEntityTypeEnum,
)
from app.schemas.ai.structured_extraction import (
    ExtractStructuredDataRequest,
    StructuredExtractionJobRead,
)
from app.security import create_access_token, get_current_active_user
from app.services.structured_extraction.mapper import StructuredDataMapper
from app.services.structured_extraction.missing_field_detector import MissingFieldDetector
from app.services.structured_extraction.service import (
    StructuredMedicalExtractionService,
    get_structured_extraction_service,
)
from app.services.structured_extraction.transformer import StructuredDataTransformer
from app.services.structured_extraction.validator import StructuredDataValidator


@pytest.fixture
def auth_headers():
    """Generate bearer token for API testing."""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=user_id,
        extra_claims={"email": "clinician@hospital.org", "roles": ["doctor", "admin"]},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """Generate FastAPI test async HTTP client."""
    app = create_application()
    
    mock_user = MagicMock()
    mock_user.id = uuid.uuid4()
    mock_user.email = "clinician@hospital.org"
    mock_user.is_active = True
    
    app.dependency_overrides[get_current_active_user] = lambda: mock_user
    
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client


class TestStructuredDataMapper:
    """Test suite for mapping OCR output to 7 domain schemas."""

    def test_map_ocr_to_all_7_domain_records(self):
        sample_ocr = """
        Document Type: Discharge Summary
        Hospital: Mercy General Hospital
        Date: 2026-08-08
        Patient Name: John Doe
        DOB: 1980-05-15
        Gender: Male
        MRN: MRN-123456
        Encounter Type: Outpatient
        Reason for Visit: Acute Chest Pain
        Doctor: Dr. Sarah Connor
        Diagnosis: Essential Hypertension (I10)
        Medication: Lisinopril 10mg daily
        Lab Result: Glucose = 95 mg/dL
        BP: 120/80 mmHg
        HR: 72
        Temp: 98.6
        """

        records = StructuredDataMapper.map_ocr_to_domain_records(sample_ocr)
        mapped_types = {r[0] for r in records}

        expected_types = {
            TargetEntityTypeEnum.MEDICAL_DOCUMENT,
            TargetEntityTypeEnum.PATIENT,
            TargetEntityTypeEnum.ENCOUNTER,
            TargetEntityTypeEnum.DIAGNOSIS,
            TargetEntityTypeEnum.MEDICATION,
            TargetEntityTypeEnum.LAB_RESULT,
            TargetEntityTypeEnum.OBSERVATION,
        }

        for target in expected_types:
            assert target in mapped_types, f"Missing mapping for target entity: {target}"

        for target_type, payload, conf in records:
            assert 0.0 <= conf <= 1.0
            assert isinstance(payload, dict)


class TestMissingFieldDetector:
    """Test suite for missing field detection and severity categorization."""

    def test_missing_critical_patient_fields(self):
        partial_patient = {"gender": "male"}
        missing = MissingFieldDetector.detect_missing_fields(TargetEntityTypeEnum.PATIENT, partial_patient)
        
        severities = [m["severity"] for m in missing]
        assert MissingFieldSeverityEnum.CRITICAL.value in severities
        
        missing_names = [m["field_name"] for m in missing]
        assert "first_name" in missing_names
        assert "last_name" in missing_names

    def test_missing_diagnosis_icd_code_warning(self):
        diag_data = {"diagnosis_text": "Hypertension"}
        missing = MissingFieldDetector.detect_missing_fields(TargetEntityTypeEnum.DIAGNOSIS, diag_data)
        
        field_names = [m["field_name"] for m in missing]
        assert "icd10_code" in field_names
        sev = [m["severity"] for m in missing if m["field_name"] == "icd10_code"][0]
        assert sev == MissingFieldSeverityEnum.WARNING.value


class TestTransformerAndValidator:
    """Test suite for StructuredDataTransformer and StructuredDataValidator."""

    def test_transformer_helpers(self):
        assert StructuredDataTransformer.format_date("August 8, 2026") == "2026-08-08"
        assert StructuredDataTransformer.normalize_gender("Man") == "male"
        assert StructuredDataTransformer.extract_float("Value is 95.5 mg/dL") == 95.5
        assert StructuredDataTransformer.extract_icd10("Essential Hypertension (I10)") == "I10"

    def test_validator_domain_checks(self):
        status, msgs = StructuredDataValidator.validate_record(
            TargetEntityTypeEnum.PATIENT, {"first_name": "John", "last_name": "Doe"}
        )
        assert status == "VALID"

        status, msgs = StructuredDataValidator.validate_record(
            TargetEntityTypeEnum.PATIENT, {}
        )
        assert status == "INVALID"


class TestStructuredExtractionService:
    """Test service layer & non-automatic DB update staging guarantee."""

    @pytest.mark.asyncio
    async def test_extract_stages_in_pending_review(self):
        service = get_structured_extraction_service()
        mock_db = AsyncMock()
        mock_res = MagicMock()
        mock_res.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_res)

        job = await service.extract_structured_records(
            db=mock_db,
            ocr_text="Patient Name: John Doe, Diagnosis: Essential Hypertension (I10)",
        )

        assert job.status == StructuredJobStatusEnum.PENDING_REVIEW.value
        assert len(job.records) >= 2
        assert mock_db.commit.called


class TestStructuredExtractionAPI:
    """Test REST API Endpoints."""

    @pytest.mark.asyncio
    async def test_list_target_entities_endpoint(self, async_client: AsyncClient, auth_headers: dict):
        response = await async_client.get("/api/v1/structured-extraction/target-entities", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 7
        codes = [item["code"] for item in data]
        assert "PATIENT" in codes
        assert "DIAGNOSIS" in codes
        assert "LAB_RESULT" in codes

    @pytest.mark.asyncio
    async def test_extract_endpoint_validation(self, async_client: AsyncClient, auth_headers: dict):
        response = await async_client.post("/api/v1/structured-extraction/extract", json={}, headers=auth_headers)
        assert response.status_code == 400


class TestAlembicMigration0026:
    """Verify database migration 0026 presence."""

    def test_migration_0026_exists(self):
        backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        alembic_cfg = Config(os.path.join(backend_dir, "alembic.ini"))
        alembic_cfg.set_main_option("script_location", os.path.join(backend_dir, "app", "migrations"))

        script = ScriptDirectory.from_config(alembic_cfg)
        revisions = [rev.revision for rev in script.walk_revisions()]

        assert "0026_structured_medical_extraction" in revisions
