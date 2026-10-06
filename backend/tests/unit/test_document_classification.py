"""
Unit tests for Medical Document Classification.

Verifies:
- Rule-Based Classification across 8 categories (Prescription, Lab Report, Discharge Summary, Referral Letter, Radiology Report, Clinical Note, Insurance Document, Unknown Document)
- Confidence Score calculation & normalization
- Extracted Header Metadata (Title, Date, Facility, Author, Patient ID)
- Pluggable AI Classifier architecture stub & Factory
- Database Audit History persistence (DocumentClassificationHistory)
- REST API Endpoint router mounts and endpoints
- Alembic Migration Head Revision 0024_document_classification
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
from app.models.document.classification_history import DocumentClassificationHistory
from app.schemas.document.classification import (
    ClassificationResult,
    ClassifierEngineType,
    DocumentCategoryEnum,
)
from app.security import create_access_token, get_current_active_user
from app.services.document_classification.ai_classifier import AIDocumentClassifier
from app.services.document_classification.factory import (
    DocumentClassifierFactory,
    get_classifier_factory,
)
from app.services.document_classification.rule_based_classifier import (
    RuleBasedDocumentClassifier,
)
from app.services.document_classification.service import (
    DocumentClassificationService,
    get_document_classification_service,
)


@pytest.fixture
def auth_headers():
    """Generate bearer token for testing."""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=user_id,
        extra_claims={"email": "physician@hospital.org", "roles": ["doctor", "admin"]},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """HTTPX AsyncClient fixture with mocked DB session and auth dependencies."""
    app_instance = create_application()

    async def mock_get_db():
        session = AsyncMock()
        yield session

    async def mock_get_current_active_user():
        user_mock = MagicMock()
        user_mock.id = uuid.uuid4()
        user_mock.email = "physician@hospital.org"
        user_mock.status = "active"
        return user_mock

    app_instance.dependency_overrides[get_db] = mock_get_db
    app_instance.dependency_overrides[get_current_active_user] = mock_get_current_active_user

    async with AsyncClient(
        transport=ASGITransport(app=app_instance), base_url="http://test"
    ) as client:
        yield client


class TestRuleBasedClassifierCategories:
    """Unit tests verifying classification accuracy across all 8 document categories."""

    @pytest.mark.asyncio
    async def test_prescription_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = (
            "PRESCRIPTION ORDER\n"
            "St. Jude Pharmacy\n"
            "Rx: Metformin 500mg\n"
            "Sig: Take 1 tablet orally twice daily with meals\n"
            "Dispense: 60 tablets\n"
            "Refills: 3\n"
            "Prescriber: Dr. Sarah Jenkins, MD\n"
            "Date: 2026-08-05"
        )
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.PRESCRIPTION
        assert res.confidence_score > 0.5
        assert res.extracted_metadata.author_name == "Dr. Sarah Jenkins"
        assert res.extracted_metadata.document_date == "2026-08-05"

    @pytest.mark.asyncio
    async def test_lab_report_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = (
            "LABORATORY TEST REPORT\n"
            "Metro Health Laboratory\n"
            "Specimen: Blood\n"
            "Complete Blood Count (CBC) Panel:\n"
            "Fast Glucose: 110 mg/dL (High, Ref Range: 70-99)\n"
            "HbA1c: 6.8% (Elevated)\n"
            "Date: 2026-08-01"
        )
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.LAB_REPORT
        assert res.confidence_score > 0.5
        assert res.extracted_metadata.facility_name == "Metro Health Laboratory"

    @pytest.mark.asyncio
    async def test_discharge_summary_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = (
            "DISCHARGE SUMMARY\n"
            "City Memorial Hospital\n"
            "Admission Date: 2026-07-20\n"
            "Discharge Date: 2026-07-25\n"
            "Discharge Diagnosis: Acute Appendicitis\n"
            "Hospital Course: Patient underwent successful laparoscopic appendectomy.\n"
            "Condition at Discharge: Stable\n"
            "Admitting Physician: Dr. Michael Ross, MD"
        )
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.DISCHARGE_SUMMARY
        assert res.confidence_score > 0.6

    @pytest.mark.asyncio
    async def test_referral_letter_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = (
            "REFERRAL LETTER\n"
            "Dear Dr. Watson,\n"
            "Reason for Referral: Evaluation of persistent hypertension.\n"
            "Referring Physician: Dr. Sarah Jenkins\n"
            "Thank you for seeing this patient for a specialist consultation."
        )
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.REFERRAL_LETTER
        assert res.confidence_score > 0.5

    @pytest.mark.asyncio
    async def test_radiology_report_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = (
            "RADIOLOGY REPORT - CHEST X-RAY\n"
            "Imaging Study: PA and Lateral Chest Radiograph\n"
            "Technique: Standard 2-view chest X-Ray\n"
            "Findings: Lungs are clear. Heart size normal. No pleural effusion.\n"
            "Impression: Normal 2-view chest radiograph.\n"
            "Radiologist: Dr. Alan Turing, MD"
        )
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.RADIOLOGY_REPORT
        assert res.confidence_score > 0.6

    @pytest.mark.asyncio
    async def test_clinical_note_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = (
            "CLINICAL PROGRESS NOTE\n"
            "Subjective: Patient reports mild headache.\n"
            "Chief Complaint: Recurrent migraine\n"
            "History of Present Illness: Started 2 days ago.\n"
            "Objective: BP 120/80 mmHg, HR 72 bpm.\n"
            "Assessment & Plan: Tension headache, continue current regimen."
        )
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.CLINICAL_NOTE
        assert res.confidence_score > 0.4

    @pytest.mark.asyncio
    async def test_insurance_document_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = (
            "INSURANCE EXPLANATION OF BENEFITS (EOB)\n"
            "Payer: Blue Cross Blue Shield\n"
            "Subscriber ID: SUB-99210\n"
            "Policy Number: POL-882190\n"
            "Claim Number: CLM-10293\n"
            "Coverage: In-network provider. Copay $20, Deductible met."
        )
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.INSURANCE_DOCUMENT
        assert res.confidence_score > 0.5

    @pytest.mark.asyncio
    async def test_unknown_document_classification(self):
        classifier = RuleBasedDocumentClassifier()
        text = "Random generic unstructured text without any medical keywords or clinical headers."
        res = await classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.UNKNOWN
        assert res.confidence_score == 0.0


class TestClassifierFactoryAndAIStub:
    """Unit tests for Classifier Factory and AI stub architecture."""

    def test_factory_instantiation(self):
        factory = get_classifier_factory()
        rule_classifier = factory.get_classifier(ClassifierEngineType.RULE_BASED)
        assert rule_classifier.name == "rule_based"

        ai_classifier = factory.get_classifier(ClassifierEngineType.AI_CLASSIFIER)
        assert ai_classifier.name == "ai_classifier"

    @pytest.mark.asyncio
    async def test_ai_stub_fallback(self):
        ai_classifier = AIDocumentClassifier()
        assert not ai_classifier.is_available
        text = "Prescription: Lisinopril 10mg. Dispense: 30. Refills: 2."
        res = await ai_classifier.classify_text(text)
        assert res.classified_category == DocumentCategoryEnum.PRESCRIPTION
        assert "fallback" in res.classifier_used


class TestClassificationServiceAndStorage:
    """Unit tests for DocumentClassificationService facade and DB audit logging."""

    @pytest.mark.asyncio
    async def test_classification_service_persistence(self):
        service = get_document_classification_service()
        doc_id = uuid.uuid4()
        text = "DISCHARGE SUMMARY\nAdmission Date: 2026-08-01\nDischarge Date: 2026-08-04"
        mock_db = AsyncMock()
        mock_db.add = MagicMock()

        res = await service.classify_document(
            text=text,
            document_id=doc_id,
            db=mock_db,
        )
        assert res.classified_category == DocumentCategoryEnum.DISCHARGE_SUMMARY
        assert mock_db.add.called
        assert mock_db.commit.called

    @pytest.mark.asyncio
    async def test_get_classification_history(self):
        service = get_document_classification_service()
        doc_id = uuid.uuid4()
        mock_db = AsyncMock()

        dummy_hist = DocumentClassificationHistory(
            document_id=doc_id,
            classified_category="lab_report",
            confidence_score=0.92,
            classifier_used="rule_based",
        )
        mock_res = MagicMock()
        mock_res.scalars().all.return_value = [dummy_hist]
        mock_db.execute.return_value = mock_res

        history = await service.get_classification_history(mock_db, doc_id)
        assert len(history) == 1
        assert history[0].classified_category == "lab_report"


class TestDocumentClassificationRESTAPIs:
    """Unit tests for Document Classification REST endpoints."""

    def test_routes_registered_in_router(self):
        routes = [route.path for route in api_router.routes]
        assert "/api/v1/documents/classify" in routes
        assert "/api/v1/documents/{document_id}/classification-history" in routes
        assert "/api/v1/documents/classification/categories" in routes

    @pytest.mark.asyncio
    async def test_list_classification_categories_endpoint(self, async_client, auth_headers):
        response = await async_client.get("/api/v1/documents/classification/categories", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        codes = [c["code"] for c in data]
        assert "prescription" in codes
        assert "lab_report" in codes
        assert "discharge_summary" in codes

    @pytest.mark.asyncio
    async def test_classify_document_endpoint(self, async_client, auth_headers):
        payload = {
            "text": "RADIOLOGY REPORT\nChest X-Ray\nFindings: Lungs clear.",
            "classifier": "rule_based",
        }
        response = await async_client.post("/api/v1/documents/classify", json=payload, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["classified_category"] == "radiology_report"
        assert data["confidence_score"] > 0.0


class TestDocumentClassificationMigrations:
    """Verify Alembic migration revision 0024_document_classification."""

    def test_migration_0024_exists(self):
        ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
        config = Config(ini_path)
        migrations_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../app/migrations"))
        config.set_main_option("script_location", migrations_dir)
        script_dir = ScriptDirectory.from_config(config)

        revisions = [script.revision for script in script_dir.walk_revisions()]
        assert "0024_document_classification" in revisions

        head_rev = script_dir.get_current_head()
        assert head_rev in (
            "0024_document_classification",
            "0025_medical_entity_extraction",
            "0026_structured_medical_extraction",
            "0027_ai_assisted_validation",
            "0028_document_processing_pipeline",
            "0029_sprint8_performance_indexes",
        )
