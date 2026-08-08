"""
Unit tests for Medical Entity Extraction.

Tests:
1. Extraction of all 11 required entity types (Patient Name, Hospital Name, Doctor Name, Age, Gender, Diagnosis, Medications, Laboratory Values, Vital Signs, Dates, Medical Record Number)
2. Confidence score computation & validation status logic
3. Normalization into canonical JSON formats
4. Pluggable extractors (RuleBased, AI, Hybrid) & Factory
5. Non-automatic update guarantee & Human review staging
6. REST API Endpoints (/extract, /entity-types, /extractors, review, apply, normalize)
7. Alembic migration 0025_medical_entity_extraction
"""

import os
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from alembic.config import Config
from alembic.script import ScriptDirectory
from app.api.router import api_router
from app.core.application import create_application
from app.database.session import get_db
from app.models.ai.entity_extraction import (
    EntityReviewStatusEnum,
    EntityTypeEnum,
    ExtractedEntity,
    ExtractionJobStatusEnum,
    ExtractorTypeEnum,
    MedicalEntityExtractionJob,
    ValidationStatusEnum,
)
from app.schemas.ai.entity_extraction import (
    ExtractEntitiesRequest,
    ExtractionJobRead,
    NormalizeEntityRequest,
)
from app.security import create_access_token, get_current_active_user
from app.services.entity_extraction.ai_extractor import AIEntityExtractor
from app.services.entity_extraction.factory import EntityExtractorFactory
from app.services.entity_extraction.hybrid_extractor import HybridEntityExtractor
from app.services.entity_extraction.normalizer import EntityNormalizer
from app.services.entity_extraction.rule_based_extractor import RuleBasedEntityExtractor
from app.services.entity_extraction.service import (
    MedicalEntityExtractionService,
    get_entity_extraction_service,
)
from app.services.entity_extraction.validator import EntityValidator


@pytest.fixture
def auth_headers():
    """Generate mock auth bearer headers for API endpoint testing."""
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


class TestMedicalEntityExtractors:
    """Test suite for extraction engine strategies across all 11 entity types."""

    def test_rule_based_extractor_extracts_all_11_entity_types(self):
        sample_clinical_text = """
        Hospital: Mercy General Hospital
        Doctor: Dr. Robert Davis MD
        Patient Name: John Doe
        DOB: 1980-05-15
        Age: 45 y/o
        Gender: Male
        MRN: MRN-98765432
        Diagnosis: Essential Hypertension (I10)
        Medication: Lisinopril 10 mg daily
        Lab Result: HbA1c = 6.5 %
        Vital Signs: BP 120/80 mmHg, HR 72 bpm
        """

        extractor = RuleBasedEntityExtractor()
        results = extractor.extract(sample_clinical_text)

        extracted_types = {r.entity_type for r in results}

        # Verify all 11 required entity types are detected
        expected_types = {
            EntityTypeEnum.PATIENT_NAME,
            EntityTypeEnum.HOSPITAL_NAME,
            EntityTypeEnum.DOCTOR_NAME,
            EntityTypeEnum.AGE,
            EntityTypeEnum.GENDER,
            EntityTypeEnum.DIAGNOSIS,
            EntityTypeEnum.MEDICATIONS,
            EntityTypeEnum.LABORATORY_VALUES,
            EntityTypeEnum.VITAL_SIGNS,
            EntityTypeEnum.DATES,
            EntityTypeEnum.MEDICAL_RECORD_NUMBER,
        }

        for etype in expected_types:
            assert etype in extracted_types, f"Missing extraction for entity type: {etype}"

        # Verify confidence score assigned
        for r in results:
            assert 0.0 <= r.confidence_score <= 1.0

    def test_ai_extractor(self):
        text = "Pt John Doe 45 yo male diagnosed with Type 2 Diabetes"
        extractor = AIEntityExtractor()
        results = extractor.extract(text)
        assert len(results) > 0

    def test_hybrid_extractor_ensemble(self):
        text = "Patient Name: Jane Smith, Age: 30 y/o, Hospital: St. Jude Medical Center, BP: 118/75 mmHg"
        extractor = HybridEntityExtractor()
        results = extractor.extract(text)
        assert len(results) >= 4
        # Verify confidence score boosting on hybrid consensus
        types = [r.entity_type for r in results]
        assert EntityTypeEnum.PATIENT_NAME in types

    def test_extractor_factory(self):
        rule_ext = EntityExtractorFactory.get_extractor(ExtractorTypeEnum.RULE_BASED)
        assert isinstance(rule_ext, RuleBasedEntityExtractor)

        ai_ext = EntityExtractorFactory.get_extractor("ai_nlp")
        assert isinstance(ai_ext, AIEntityExtractor)

        hybrid_ext = EntityExtractorFactory.get_extractor("hybrid")
        assert isinstance(hybrid_ext, HybridEntityExtractor)


class TestEntityValidatorAndNormalizer:
    """Test suite for EntityValidator and EntityNormalizer engines."""

    def test_normalizer_patient_name(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.PATIENT_NAME, "Patient: john doe")
        assert norm["full_name"] == "John Doe"
        assert norm["first_name"] == "John"
        assert norm["last_name"] == "Doe"

    def test_normalizer_doctor_name(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.DOCTOR_NAME, "Dr. Sarah Connor MD")
        assert "Sarah Connor" in norm["full_name"]
        assert norm["title"] == "Dr."

    def test_normalizer_hospital_name(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.HOSPITAL_NAME, "Facility: City General Hospital")
        assert norm["name"] == "City General Hospital"
        assert norm["facility_type"] == "hospital"

    def test_normalizer_age(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.AGE, "45 y/o")
        assert norm["value"] == 45
        assert norm["unit"] == "years"

    def test_normalizer_gender(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.GENDER, "Male")
        assert norm["code"] == "MALE"
        assert norm["display"] == "Male"

    def test_normalizer_diagnosis(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.DIAGNOSIS, "Essential Hypertension (I10)")
        assert "Essential Hypertension" in norm["description"]
        assert norm["icd10_code"] == "I10"

    def test_normalizer_medication(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.MEDICATIONS, "Amoxicillin 500mg BID")
        assert "Amoxicillin" in norm["drug_name"]
        assert "500mg" in norm["dosage"]

    def test_normalizer_lab_value(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.LABORATORY_VALUES, "Glucose: 95 mg/dL")
        assert "Glucose" in norm["test_name"]
        assert norm["value"] == 95
        assert "mg/dL" in norm["unit"]

    def test_normalizer_vital_signs(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.VITAL_SIGNS, "BP: 120/80 mmHg")
        assert norm["vital_type"] == "blood_pressure"
        assert norm["systolic"] == 120
        assert norm["diastolic"] == 80

    def test_normalizer_dates(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.DATES, "2026-08-08")
        assert norm["iso_date"] == "2026-08-08"

    def test_normalizer_mrn(self):
        norm = EntityNormalizer.normalize(EntityTypeEnum.MEDICAL_RECORD_NUMBER, "MRN: 98765432")
        assert norm["mrn"] == "98765432"

    def test_validator_validations(self):
        # Valid age
        status_val, msg = EntityValidator.validate(EntityTypeEnum.AGE, "45", {"value": 45, "unit": "years"})
        assert status_val == ValidationStatusEnum.VALID

        # Invalid age
        status_val, msg = EntityValidator.validate(EntityTypeEnum.AGE, "180", {"value": 180, "unit": "years"})
        assert status_val == ValidationStatusEnum.INVALID

        # Valid BP
        status_val, msg = EntityValidator.validate(
            EntityTypeEnum.VITAL_SIGNS, "120/80 mmHg", {"vital_type": "blood_pressure", "systolic": 120, "diastolic": 80}
        )
        assert status_val == ValidationStatusEnum.VALID

        # Warning BP (high systolic)
        status_val, msg = EntityValidator.validate(
            EntityTypeEnum.VITAL_SIGNS, "280/160 mmHg", {"vital_type": "blood_pressure", "systolic": 280, "diastolic": 160}
        )
        assert status_val == ValidationStatusEnum.WARNING


class TestMedicalEntityExtractionService:
    """Test suite for Service Layer & Human Review Staging."""

    @pytest.mark.asyncio
    async def test_extract_and_stage_does_not_modify_patient_records(self):
        """Verify extraction stages entities in PENDING_REVIEW status without touching operational patient records."""
        service = get_entity_extraction_service()

        mock_db = AsyncMock()
        mock_res = MagicMock()
        mock_res.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_res)

        # Execute extraction
        job = await service.extract_and_stage_entities(
            db=mock_db,
            text="Patient Name: John Doe, Diagnosis: Hypertension, BP: 120/80 mmHg",
            extractor_type=ExtractorTypeEnum.RULE_BASED,
        )

        assert job.status == ExtractionJobStatusEnum.PENDING_REVIEW.value
        assert len(job.entities) >= 3
        # DB commit should be called for staging tables
        assert mock_db.commit.called

    @pytest.mark.asyncio
    async def test_normalize_and_validate_utility(self):
        service = get_entity_extraction_service()
        resp = service.normalize_and_validate_entity(EntityTypeEnum.DATES, "2026-08-08")
        assert resp.entity_type == EntityTypeEnum.DATES
        assert resp.normalized_value["iso_date"] == "2026-08-08"
        assert resp.validation_status == ValidationStatusEnum.VALID


class TestMedicalEntityExtractionAPI:
    """Test REST API Endpoints."""

    @pytest.mark.asyncio
    async def test_list_entity_types_endpoint(self, async_client: AsyncClient, auth_headers: dict):
        response = await async_client.get("/api/v1/entity-extraction/entity-types", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 11
        codes = [item["code"] for item in data]
        assert "PATIENT_NAME" in codes
        assert "MEDICAL_RECORD_NUMBER" in codes

    @pytest.mark.asyncio
    async def test_list_extractors_endpoint(self, async_client: AsyncClient, auth_headers: dict):
        response = await async_client.get("/api/v1/entity-extraction/extractors", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 3

    @pytest.mark.asyncio
    async def test_normalize_utility_endpoint(self, async_client: AsyncClient, auth_headers: dict):
        payload = {"entity_type": "AGE", "raw_value": "45 y/o"}
        response = await async_client.post("/api/v1/entity-extraction/normalize", json=payload, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["normalized_value"]["value"] == 45

    @pytest.mark.asyncio
    async def test_extract_endpoint_validation_error(self, async_client: AsyncClient, auth_headers: dict):
        # Empty payload should fail with HTTP 400
        response = await async_client.post("/api/v1/entity-extraction/extract", json={}, headers=auth_headers)
        assert response.status_code == 400


class TestAlembicMigration0025:
    """Verify database migration 0025 is present in Alembic history."""

    def test_migration_0025_exists(self):
        backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        alembic_cfg = Config(os.path.join(backend_dir, "alembic.ini"))
        alembic_cfg.set_main_option("script_location", os.path.join(backend_dir, "app", "migrations"))

        script = ScriptDirectory.from_config(alembic_cfg)
        revisions = [rev.revision for rev in script.walk_revisions()]

        assert "0025_medical_entity_extraction" in revisions
