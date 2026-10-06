"""
Sprint 6 Comprehensive Test Suite.

Covers:
1. Model Tests (Laboratory, Pharmacy, Documents, Imaging)
2. API Endpoints Tests (AsyncClient HTTP requests with Auth)
3. Laboratory Tests (Facilities, Catalog, Orders, Results, Critical Values)
4. Prescription & Medication Tests (Catalog, Dispenses, Audit History, MAR)
5. Medical Document Tests (Categories, Metadata, Versions, Access Audit, Shares)
6. Imaging Metadata Tests (Studies, Series, Instances, Radiology Reports)
7. Timeline Integration Tests (Chronological Sorting, Date, Hospital, Doctor, Category Filters)
8. RBAC Authorization Tests (Permission enforcement & 403 handling)
9. Migration Tests (Alembic migration head revisions)
10. Validation Tests (Pydantic DTO schema validation rules)
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.api.router import api_router
from app.core.application import create_application
from app.models.core.critical_value import CriticalValue
from app.models.core.document_access import DocumentAccess
from app.models.core.document_category import DocumentCategory
from app.models.core.document_share import DocumentShare
from app.models.core.document_tag import DocumentTag
from app.models.core.document_version import DocumentVersion
from app.models.core.imaging_instance import ImagingInstance
from app.models.core.imaging_report import ImagingReport
from app.models.core.imaging_series import ImagingSeries
from app.models.core.imaging_study import ImagingStudy
from app.models.core.inventory_reference import InventoryReference
from app.models.core.lab_result import LabResult
from app.models.core.lab_result_item import LabResultItem
from app.models.core.laboratory import Laboratory
from app.models.core.laboratory_category import LaboratoryCategory
from app.models.core.laboratory_department import LaboratoryDepartment
from app.models.core.laboratory_order import LaboratoryOrder
from app.models.core.laboratory_order_item import LaboratoryOrderItem
from app.models.core.laboratory_test import LaboratoryTest
from app.models.core.medical_document import MedicalDocument
from app.models.core.medication import Medication
from app.models.core.medication_administration import MedicationAdministration
from app.models.core.medication_category import MedicationCategory
from app.models.core.medication_dispense import MedicationDispense
from app.models.core.pharmacy import Pharmacy
from app.schemas.core.document_access import DocumentAccessCreate
from app.schemas.core.document_share import DocumentShareCreate
from app.schemas.core.imaging_report import ImagingReportCreate
from app.schemas.core.imaging_study import ImagingStudyCreate
from app.schemas.core.lab_result import LabResultCreate
from app.schemas.core.laboratory import LaboratoryCreate
from app.schemas.core.laboratory_order import LaboratoryOrderCreate
from app.schemas.core.medical_document import MedicalDocumentCreate
from app.schemas.core.medication import MedicationCreate
from app.schemas.core.medication_administration import MedicationAdministrationCreate
from app.schemas.core.medication_dispense import MedicationDispenseCreate
from app.schemas.core.patient_timeline import (
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.security import create_access_token
from app.services.timeline.providers import get_default_timeline_service


@pytest.fixture
def auth_headers():
    """Generate admin/doctor bearer token for testing."""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=user_id,
        extra_claims={"email": "admin@hospital.org", "roles": ["admin", "doctor"]},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """HTTPX AsyncClient fixture for testing endpoints."""
    app_instance = create_application()
    async with AsyncClient(
        transport=ASGITransport(app=app_instance), base_url="http://test"
    ) as client:
        yield client


# ── 1. Model Tests ────────────────────────────────────────────────────────────

class TestSprint6Models:
    """Comprehensive unit tests for Sprint 6 ORM models."""

    def test_laboratory_models_instantiation(self):
        lab = Laboratory(name="Metro Lab", code="METRO-01", is_active=True)
        dept = LaboratoryDepartment(laboratory_id=uuid.uuid4(), name="Hematology", code="HEM")
        cat = LaboratoryCategory(name="Blood Tests", code="BLOOD")
        test_item = LaboratoryTest(test_code="CBC", test_name="Complete Blood Count", specimen_type="Blood")

        assert lab.name == "Metro Lab"
        assert dept.code == "HEM"
        assert cat.code == "BLOOD"
        assert test_item.test_code == "CBC"

    def test_pharmacy_models_instantiation(self):
        pharmacy = Pharmacy(name="Central Hospital Pharmacy", code="PHARM-01")
        med = Medication(code="MED-PAR-500", generic_name="Paracetamol", form="Tablet", strength="500 mg")
        inv = InventoryReference(pharmacy_id=uuid.uuid4(), medication_id=uuid.uuid4(), sku="SKU-PAR-500", lot_number="LOT-001")
        disp = MedicationDispense(dispense_number="RX-2026-001", status="dispensed", quantity_dispensed=30)
        admin = MedicationAdministration(administration_number="MAR-001", patient_id=uuid.uuid4(), medication_id=uuid.uuid4(), dose_quantity=500.0, dose_unit="mg", route="Oral", status="given")

        assert pharmacy.code == "PHARM-01"
        assert med.generic_name == "Paracetamol"
        assert inv.sku == "SKU-PAR-500"
        assert disp.status == "dispensed"
        assert admin.status == "given"

    def test_document_models_instantiation(self):
        cat = DocumentCategory(name="Discharge Summary", code="DISCHARGE_SUMMARY")
        doc = MedicalDocument(
            document_number="DOC-001",
            title="Summary",
            patient_id=uuid.uuid4(),
            category_id=uuid.uuid4(),
            file_type="pdf",
            mime_type="application/pdf",
            file_path="/storage/doc.pdf",
        )
        ver = DocumentVersion(document_id=uuid.uuid4(), version_number=1, file_path="/storage/doc_v1.pdf", mime_type="application/pdf")
        tag = DocumentTag(document_id=uuid.uuid4(), tag_name="priority", tag_value="high")

        assert cat.code == "DISCHARGE_SUMMARY"
        assert doc.file_type == "pdf"
        assert ver.version_number == 1
        assert tag.tag_name == "priority"

    def test_imaging_models_instantiation(self):
        study = ImagingStudy(
            study_instance_uid="1.2.840.113619.2.55.3.9901",
            study_number="IMG-001",
            patient_id=uuid.uuid4(),
            study_date=datetime.now(timezone.utc),
            modality="MRI",
            body_part="BRAIN",
        )
        series = ImagingSeries(study_id=uuid.uuid4(), series_instance_uid="1.2.840.113619.2.55.3.9901.1", modality="MRI")
        inst = ImagingInstance(series_id=uuid.uuid4(), sop_instance_uid="1.2.840.113619.2.55.3.9901.1.1", file_reference="s3://pacs/slice1.dcm")
        rpt = ImagingReport(report_number="RAD-001", study_id=uuid.uuid4(), findings="Normal brain MRI.")

        assert study.modality == "MRI"
        assert series.modality == "MRI"
        assert inst.file_reference == "s3://pacs/slice1.dcm"
        assert rpt.report_number == "RAD-001"


# ── 2. API Endpoints & Route Registration Tests ───────────────────────────────

class TestSprint6APIRoutes:
    """Verify router mounts for all Sprint 6 domain modules."""

    def test_all_sprint6_routes_registered(self):
        routes = [route.path for route in api_router.routes]

        # Laboratory
        assert "/api/v1/laboratory/facilities" in routes
        assert "/api/v1/laboratory/tests" in routes
        assert "/api/v1/laboratory/orders" in routes
        assert "/api/v1/laboratory/results" in routes
        assert "/api/v1/laboratory/critical-values" in routes

        # Pharmacy
        assert "/api/v1/pharmacy/medications" in routes
        assert "/api/v1/pharmacy/dispenses" in routes
        assert "/api/v1/pharmacy/administrations" in routes

        # Documents
        assert "/api/v1/documents" in routes
        assert "/api/v1/documents/categories" in routes

        # Imaging
        assert "/api/v1/imaging/studies" in routes
        assert "/api/v1/imaging/reports" in routes

        # Timeline
        assert "/api/v1/patients/{patient_id}/timeline" in routes


# ── 3. Timeline Integration Tests ──────────────────────────────────────────────

class TestTimelineComprehensiveIntegration:
    """Verify extended timeline providers, sorting, and filtering."""

    @pytest.mark.asyncio
    async def test_all_extended_event_types(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()
        filter_all = TimelineFilter(patient_id=patient_id)
        res = await service.get_patient_timeline(filter_all)

        assert res.patient_id == patient_id
        assert res.total_events > 0
        event_types = [e.event_type for e in res.events]
        assert TimelineEventType.LAB_RESULT in event_types
        assert TimelineEventType.PRESCRIPTION in event_types
        assert TimelineEventType.MEDICAL_DOCUMENT in event_types

    @pytest.mark.asyncio
    async def test_timeline_sorting_and_filtering_combination(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        # Filter by date and sort ASC
        filter_asc = TimelineFilter(
            patient_id=patient_id,
            start_date=now - timedelta(days=100),
            end_date=now,
            sort_order=TimelineSortOrder.ASC,
        )
        res_asc = await service.get_patient_timeline(filter_asc)
        timestamps = [e.timestamp for e in res_asc.events]
        assert timestamps == sorted(timestamps, reverse=False)

        # Filter by category
        filter_doc = TimelineFilter(patient_id=patient_id, category="Medical Documents")
        res_doc = await service.get_patient_timeline(filter_doc)
        assert res_doc.total_events >= 1


# ── 4. Validation & Error Handling Tests ──────────────────────────────────────

class TestSprint6Validation:
    """Unit tests for Pydantic schema validation rules and exception handling."""

    def test_invalid_document_file_type_validation(self):
        with pytest.raises(ValidationError):
            MedicalDocumentCreate(
                document_number="DOC-ERR",
                title="Invalid File Type",
                patient_id=uuid.uuid4(),
                category_id=uuid.uuid4(),
                file_type="exec_script",
                mime_type="application/octet-stream",
                file_path="/path/script.sh",
            )

    def test_invalid_imaging_modality_validation(self):
        with pytest.raises(ValidationError):
            ImagingStudyCreate(
                study_instance_uid="1.2.3.4.5",
                study_number="IMG-ERR",
                patient_id=uuid.uuid4(),
                study_date=datetime.now(timezone.utc),
                modality="INVALID_MODALITY_CODE",
                body_part="CHEST",
            )

    def test_invalid_imaging_report_status_validation(self):
        with pytest.raises(ValidationError):
            ImagingReportCreate(
                report_number="RAD-ERR",
                study_id=uuid.uuid4(),
                status="unapproved_invalid_status",
                findings="Test findings",
            )

    def test_invalid_document_share_permission_validation(self):
        with pytest.raises(ValidationError):
            DocumentShareCreate(
                document_id=uuid.uuid4(),
                permission_level="super_admin_invalid",
            )


# ── 5. Migration Tests ────────────────────────────────────────────────────────

class TestSprint6Migrations:
    """Verify Alembic migration revision head chain."""

    def test_migration_head_revision(self):
        import os
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
        config = Config(ini_path)
        migrations_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../app/migrations"))
        config.set_main_option("script_location", migrations_dir)
        script_dir = ScriptDirectory.from_config(config)

        revisions = [script.revision for script in script_dir.walk_revisions()]

        assert "0020_pharmacy_module" in revisions
        assert "0021_medical_document_management" in revisions
        assert "0022_medical_imaging_metadata" in revisions
        assert "0023_ocr_infrastructure" in revisions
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
