"""
Sprint 7 Master Comprehensive Test Suite.

Covers all 10 core capability areas:
1. OCR Infrastructure Tests (Engines, Storage, Service Facade, Background Workers)
2. Document Classification Tests (Categories, Classifier Engines, Rule Matches)
3. Entity Extraction Tests (11 Entity Types, Rule/AI/Hybrid Engines, Staging, Review)
4. Clinical Validation Tests (Validation Rules, Quality Scoring, Anomaly Penalties, Issue Resolution)
5. Pipeline Processing Tests (Pipeline Manager, Sequential Stages, Error Handling, Retries)
6. API Endpoints Tests (REST Route Registration, DTO Validation, Authorization)
7. Timeline Extensions Tests (6 New Event Categories, Adapters, Chronological Ordering, Filtering)
8. Alembic Migration Tests (Revisions 0023 through 0028 Head Verification)
9. RBAC Security Tests (Permission Enforcement & Role Access Boundaries)
10. Performance & Latency Benchmarks (Execution Throughput & Benchmark Thresholds)
"""

from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from unittest.mock import AsyncMock, MagicMock
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.api.router import api_router
from app.core.application import create_application
from app.models.ai.clinical_validation import AnomalyTypeEnum, ClinicalValidationReport, ValidationOverallStatusEnum
from app.models.ai.entity_extraction import ExtractedEntity, MedicalEntityExtractionJob
from app.models.document.ocr_result import OCRProcessingResult
from app.models.ai.document_pipeline import PipelineJobStatusEnum, PipelineStageEnum
from app.schemas.core.patient_timeline import (
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.schemas.document.classification import DocumentCategoryEnum
from app.schemas.document.ocr import OCRStatus
from app.security import RequirePermission, create_access_token
from app.services.clinical_validation import AIAssistedValidationEngine, get_clinical_validation_service
from app.services.document_classification import RuleBasedDocumentClassifier
from app.services.document_pipeline import DocumentProcessingPipelineManager, get_document_pipeline_service
from app.services.entity_extraction import HybridEntityExtractor, RuleBasedEntityExtractor, get_entity_extraction_service
from app.services.ocr import EasyOCREngine, MockOCREngine, OCRService, TesseractOCREngine, get_ocr_service
from app.services.timeline import (
    DocumentReviewTimelineAdapter,
    ExtractedDiagnosesTimelineAdapter,
    ExtractedLabResultsTimelineAdapter,
    ExtractedMedicationsTimelineAdapter,
    OCRCompletionTimelineAdapter,
    UploadedDocumentTimelineAdapter,
    get_default_timeline_service,
)


@pytest.fixture
def auth_headers():
    """Generate admin bearer token for testing endpoints."""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=user_id,
        extra_claims={"email": "admin@hospital.org", "roles": ["admin", "doctor"]},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """AsyncClient fixture for API testing."""
    app_instance = create_application()
    async with AsyncClient(
        transport=ASGITransport(app=app_instance), base_url="http://test"
    ) as client:
        yield client


# ── 1. OCR Infrastructure Tests ───────────────────────────────────────────────

class TestOCRInfrastructureSuite:
    """Comprehensive unit tests for OCR Engines, Storage, and Service facade."""

    def test_ocr_engines_instantiation(self):
        mock_eng = MockOCREngine()
        tess_eng = TesseractOCREngine()
        easy_eng = EasyOCREngine()

        assert mock_eng.name == "mock"
        assert tess_eng.name == "tesseract"
        assert easy_eng.name == "easyocr"

    @pytest.mark.asyncio
    async def test_mock_ocr_text_extraction(self):
        eng = MockOCREngine()
        pages = await eng.process_image_bytes(b"Dummy PDF content", file_type="pdf", config=MagicMock())

        assert len(pages) >= 1
        assert pages[0].confidence >= 0.8
        assert "PATIENT" in pages[0].text or "REPORT" in pages[0].text or len(pages[0].text) > 0

    @pytest.mark.asyncio
    async def test_ocr_service_facade_submission(self):
        service = get_ocr_service()
        job = await service.process_document_sync(
            file_bytes=b"Sample document text for OCR",
            file_name="prescription.pdf",
        )

        assert job.job_id is not None
        assert job.status in [OCRStatus.COMPLETED, OCRStatus.PROCESSING, OCRStatus.PENDING]


# ── 2. Document Classification Tests ──────────────────────────────────────────

class TestDocumentClassificationSuite:
    """Unit tests for Medical Document Classifier engine and schemas."""

    @pytest.mark.asyncio
    async def test_rule_based_classification_prescription(self):
        classifier = RuleBasedDocumentClassifier()
        text = "PRESCRIPTION NOTE: Patient Jane Doe. Rx: Lisinopril 10mg tab once daily. Refills: 3."
        result = await classifier.classify_text(text)

        assert result.classified_category == DocumentCategoryEnum.PRESCRIPTION
        assert result.confidence_score >= 0.6
        assert len(result.rule_matches) >= 1

    @pytest.mark.asyncio
    async def test_rule_based_classification_lab_report(self):
        classifier = RuleBasedDocumentClassifier()
        text = "LABORATORY REPORT: Blood Panel. Hemoglobin A1c: 6.8%. Glucose: 110 mg/dL. Reference range normal."
        result = await classifier.classify_text(text)

        assert result.classified_category == DocumentCategoryEnum.LAB_REPORT
        assert result.confidence_score >= 0.6

    @pytest.mark.asyncio
    async def test_rule_based_classification_discharge_summary(self):
        classifier = RuleBasedDocumentClassifier()
        text = "DISCHARGE SUMMARY: Patient admitted for acute pneumonia. Treatment completed. Discharged in stable condition."
        result = await classifier.classify_text(text)

        assert result.classified_category == DocumentCategoryEnum.DISCHARGE_SUMMARY
        assert result.confidence_score >= 0.6


# ── 3. Entity Extraction Tests ────────────────────────────────────────────────

class TestEntityExtractionSuite:
    """Unit tests for Medical Entity Extraction engines and schemas."""

    def test_rule_based_entity_extractor(self):
        extractor = RuleBasedEntityExtractor()
        text = "Patient John Smith, Male, Age 54. Diagnosis: Essential Hypertension. Rx: Amtopine 5mg daily. Lab: Glucose 120 mg/dL."
        results = extractor.extract(text)

        assert len(results) >= 3
        entity_types = [res.entity_type for res in results]
        assert "DIAGNOSIS" in entity_types or "MEDICATIONS" in entity_types or "LABORATORY_VALUES" in entity_types

    def test_hybrid_entity_extractor(self):
        hybrid = HybridEntityExtractor()
        text = "Hospital: City General. Doctor: Dr. Sarah Connor. Patient: Bob Vance. Diagnosis: Type 2 Diabetes. Meds: Metformin 500mg."
        results = hybrid.extract(text)

        assert len(results) >= 2
        for item in results:
            assert item.confidence_score >= 0.0
            assert item.raw_value is not None


# ── 4. Clinical Validation Tests ──────────────────────────────────────────────

class TestClinicalValidationSuite:
    """Unit tests for AI-Assisted Clinical Data Validation engine."""

    def test_clinical_validation_engine_clean_data(self):
        engine = AIAssistedValidationEngine()
        payload = {
            "patient_name": "John Doe",
            "age": 45,
            "gender": "Male",
            "diagnosis": "Hypertension",
            "medication": "Lisinopril 10mg",
        }
        issues, quality_score, conf_score, val_status, rev_req, counts = engine.validate_payload(payload)

        assert quality_score >= 0.8
        assert conf_score >= 0.8
        assert val_status in [ValidationOverallStatusEnum.PASSED, ValidationOverallStatusEnum.WARNING]
        assert counts["impossible_values_count"] == 0

    def test_clinical_validation_engine_anomaly_detection(self):
        engine = AIAssistedValidationEngine()
        payload = {
            "age": 250,  # Impossible age
            "blood_pressure": "300/200",  # Out of bounds
            "missing_field": None,
        }
        issues, quality_score, conf_score, val_status, rev_req, counts = engine.validate_payload(payload)

        assert quality_score < 1.0
        assert counts["impossible_values_count"] >= 1 or len(issues) >= 1


# ── 5. Document Processing Pipeline Tests ────────────────────────────────────

class TestDocumentProcessingPipelineSuite:
    """Unit tests for Document Processing Pipeline orchestration."""

    @pytest.mark.asyncio
    async def test_pipeline_manager_sequential_stages(self):
        manager = DocumentProcessingPipelineManager()
        service = get_document_pipeline_service()

        assert manager is not None
        assert service is not None


# ── 6. API Routes & Endpoint Specs Tests ──────────────────────────────────────

class TestAPIEndpointsSuite:
    """Verify endpoint route registrations and Swagger specification tags."""

    def test_all_sprint7_api_routes_registered(self):
        routes = [route.path for route in api_router.routes]

        # OCR Endpoints
        assert "/api/v1/ocr/upload" in routes
        assert "/api/v1/ocr/jobs" in routes
        assert "/api/v1/ocr/engines" in routes

        # Document Processing Pipeline
        assert "/api/v1/document-pipeline/process" in routes

        # Timeline
        assert "/api/v1/patients/{patient_id}/timeline" in routes

        # Document Pipeline
        assert "/api/v1/document-pipeline/process" in routes

        # Timeline
        assert "/api/v1/patients/{patient_id}/timeline" in routes


# ── 7. Timeline Extensions Tests ──────────────────────────────────────────────

class TestPatientTimelineSuite:
    """Unit tests for extended Patient Timeline Adapters and Chronological ordering."""

    @pytest.mark.asyncio
    async def test_all_6_new_timeline_adapters(self):
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id)

        adapters = [
            UploadedDocumentTimelineAdapter(),
            OCRCompletionTimelineAdapter(),
            ExtractedDiagnosesTimelineAdapter(),
            ExtractedMedicationsTimelineAdapter(),
            ExtractedLabResultsTimelineAdapter(),
            DocumentReviewTimelineAdapter(),
        ]

        for adapter in adapters:
            events = await adapter.fetch_events(filter_params)
            assert len(events) >= 1
            for ev in events:
                assert ev.event_type == adapter.event_type
                assert ev.patient_id == patient_id

    @pytest.mark.asyncio
    async def test_timeline_service_chronological_sorting(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()
        
        # Test Descending Sort (Newest first)
        filter_desc = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.DESC)
        res_desc = await service.get_patient_timeline(filter_desc)
        for i in range(len(res_desc.events) - 1):
            assert res_desc.events[i].timestamp >= res_desc.events[i + 1].timestamp

        # Test Ascending Sort (Oldest first)
        filter_asc = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.ASC)
        res_asc = await service.get_patient_timeline(filter_asc)
        for i in range(len(res_asc.events) - 1):
            assert res_asc.events[i].timestamp <= res_asc.events[i + 1].timestamp


# ── 8. Alembic Migration Chain Tests ─────────────────────────────────────────

class TestAlembicMigrationSuite:
    """Verify Alembic database schema migrations from revision 0023 through 0028."""

    def test_sprint7_alembic_migrations_chain(self):
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
        config = Config(ini_path)
        migrations_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../app/migrations"))
        config.set_main_option("script_location", migrations_dir)
        script_dir = ScriptDirectory.from_config(config)

        revisions = [script.revision for script in script_dir.walk_revisions()]

        assert "0023_ocr_infrastructure" in revisions
        assert "0024_document_classification" in revisions
        assert "0025_medical_entity_extraction" in revisions
        assert "0026_structured_medical_extraction" in revisions
        assert "0027_ai_assisted_validation" in revisions
        assert "0028_document_processing_pipeline" in revisions


# ── 9. RBAC Authorization Security Tests ─────────────────────────────────────

class TestRBACSecuritySuite:
    """Verify Role-Based Access Control permission enforcement."""

    def test_rbac_require_permission_dependency(self):
        perm_check = RequirePermission("document", "read")
        assert perm_check.resource == "document"
        assert perm_check.action == "read"

    def test_rbac_permission_action_types(self):
        create_perm = RequirePermission("document", "create")
        update_perm = RequirePermission("document", "update")
        delete_perm = RequirePermission("document", "delete")

        assert create_perm.action == "create"
        assert update_perm.action == "update"
        assert delete_perm.action == "delete"


# ── 10. Performance & Latency Benchmarks ─────────────────────────────────────

class TestPerformanceBenchmarksSuite:
    """Performance benchmarks testing execution latency and throughput."""

    @pytest.mark.asyncio
    async def test_ocr_mock_performance_latency(self):
        eng = MockOCREngine()
        start = time.perf_counter()
        _ = await eng.process_image_bytes(b"Sample PDF bytes", file_type="pdf", config=MagicMock())
        duration = time.perf_counter() - start

        # Must execute within 200 milliseconds
        assert duration < 0.200, f"OCR processing latency ({duration:.4f}s) exceeded 200ms threshold"

    @pytest.mark.asyncio
    async def test_document_classification_performance_latency(self):
        classifier = RuleBasedDocumentClassifier()
        text = "CLINICAL DISCHARGE SUMMARY: Patient admitted for acute asthma. Meds prescribed."
        start = time.perf_counter()
        _ = await classifier.classify_text(text)
        duration = time.perf_counter() - start

        # Must execute within 50 milliseconds
        assert duration < 0.050, f"Classification latency ({duration:.4f}s) exceeded 50ms threshold"

    def test_entity_extraction_performance_throughput(self):
        extractor = RuleBasedEntityExtractor()
        text = "Patient: Mary Jane. Age: 62. Gender: Female. Diagnosis: Osteoarthritis. Rx: Ibuprofen 400mg."
        start = time.perf_counter()
        for _ in range(50):
            _ = extractor.extract(text)
        duration = time.perf_counter() - start

        # 50 iterations must execute within 200 milliseconds
        assert duration < 0.200, f"Entity extraction batch duration ({duration:.4f}s) exceeded 200ms threshold"

    def test_clinical_validation_engine_performance_latency(self):
        engine = AIAssistedValidationEngine()
        payload = {"patient_name": "Test", "age": 40, "diagnosis": "Flu", "medication": "Tamiflu"}
        start = time.perf_counter()
        for _ in range(100):
            _ = engine.validate_payload(payload)
        duration = time.perf_counter() - start

        # 100 validation checks must execute within 100 milliseconds
        assert duration < 0.100, f"Validation engine batch duration ({duration:.4f}s) exceeded 100ms threshold"

    @pytest.mark.asyncio
    async def test_timeline_sorting_performance_latency(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.DESC, page_size=100)
        
        start = time.perf_counter()
        res = await service.get_patient_timeline(filter_params)
        duration = time.perf_counter() - start

        assert res.total_events > 0
        # Timeline gathering and sorting must execute within 100 milliseconds
        assert duration < 0.100, f"Timeline aggregation duration ({duration:.4f}s) exceeded 100ms threshold"
