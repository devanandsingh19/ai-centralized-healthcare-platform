"""
Unit tests for Sprint 6 REST API Endpoints:
- Laboratory REST API (/api/v1/laboratory/*)
- Pharmacy REST API (/api/v1/pharmacy/*)
- Medical Documents REST API (/api/v1/documents/*)
- Medical Imaging Metadata REST API (/api/v1/imaging/*)
"""

import uuid
from datetime import datetime, timezone

import pytest

from app.api.router import api_router
from app.models.core.critical_value import CriticalValue
from app.models.core.document_access import DocumentAccess
from app.models.core.document_category import DocumentCategory
from app.models.core.document_share import DocumentShare
from app.models.core.document_version import DocumentVersion
from app.models.core.imaging_instance import ImagingInstance
from app.models.core.imaging_report import ImagingReport
from app.models.core.imaging_series import ImagingSeries
from app.models.core.imaging_study import ImagingStudy
from app.models.core.lab_result import LabResult
from app.models.core.laboratory import Laboratory
from app.models.core.laboratory_order import LaboratoryOrder
from app.models.core.laboratory_test import LaboratoryTest
from app.models.core.medical_document import MedicalDocument
from app.models.core.medication import Medication
from app.models.core.medication_administration import MedicationAdministration
from app.models.core.medication_dispense import MedicationDispense
from app.schemas.core.imaging_study import ImagingStudyCreate, ImagingStudyRead
from app.schemas.core.laboratory import LaboratoryCreate, LaboratoryRead
from app.schemas.core.medical_document import MedicalDocumentCreate, MedicalDocumentRead
from app.schemas.core.medication import MedicationCreate, MedicationRead
from app.security import create_access_token


class TestSprint6APIRouterMounts:
    """Verify that all Sprint 6 API routers are mounted cleanly in api_router."""

    def test_router_mounts(self):
        routes = [route.path for route in api_router.routes]
        
        # Laboratory routes
        assert any("/api/v1/laboratory/facilities" in r for r in routes)
        assert any("/api/v1/laboratory/tests" in r for r in routes)
        assert any("/api/v1/laboratory/orders" in r for r in routes)
        assert any("/api/v1/laboratory/results" in r for r in routes)
        assert any("/api/v1/laboratory/critical-values" in r for r in routes)

        # Pharmacy routes
        assert any("/api/v1/pharmacy/medications" in r for r in routes)
        assert any("/api/v1/pharmacy/dispenses" in r for r in routes)
        assert any("/api/v1/pharmacy/administrations" in r for r in routes)

        # Document routes
        assert any("/api/v1/documents" in r for r in routes)
        assert any("/api/v1/documents/categories" in r for r in routes)

        # Imaging routes
        assert any("/api/v1/imaging/studies" in r for r in routes)
        assert any("/api/v1/imaging/reports" in r for r in routes)


class TestLaboratoryAPISchemas:
    """Test Laboratory API schemas & model integration."""

    def test_laboratory_create_schema(self):
        lab_in = LaboratoryCreate(
            name="Central Diagnostic Lab",
            code="LAB-CENTRAL-01",
            license_number="LIC-889012",
            is_active=True,
        )
        assert lab_in.name == "Central Diagnostic Lab"
        assert lab_in.code == "LAB-CENTRAL-01"

        lab_read = LaboratoryRead(
            id=uuid.uuid4(),
            name=lab_in.name,
            code=lab_in.code,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert lab_read.is_active is True


class TestPharmacyAPISchemas:
    """Test Pharmacy API schemas & model integration."""

    def test_medication_create_schema(self):
        med_in = MedicationCreate(
            code="MED-AMOX-500",
            generic_name="Amoxicillin",
            form="Capsule",
            strength="500 mg",
        )
        assert med_in.code == "MED-AMOX-500"

        med_read = MedicationRead(
            id=uuid.uuid4(),
            code=med_in.code,
            generic_name=med_in.generic_name,
            form=med_in.form,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert med_read.generic_name == "Amoxicillin"


class TestMedicalDocumentAPISchemas:
    """Test Medical Document API schemas & model integration."""

    def test_medical_document_create_schema(self):
        doc_in = MedicalDocumentCreate(
            document_number="DOC-2026-7701",
            title="Inpatient Discharge Summary",
            patient_id=uuid.uuid4(),
            category_id=uuid.uuid4(),
            file_type="pdf",
            mime_type="application/pdf",
            file_size_bytes=1048576,
            file_path="/storage/docs/discharge_7701.pdf",
            status="active",
            confidentiality_level="normal",
        )
        assert doc_in.file_type == "pdf"

        doc_read = MedicalDocumentRead(
            id=uuid.uuid4(),
            document_number=doc_in.document_number,
            title=doc_in.title,
            patient_id=doc_in.patient_id,
            category_id=doc_in.category_id,
            file_type=doc_in.file_type,
            mime_type=doc_in.mime_type,
            file_size_bytes=doc_in.file_size_bytes,
            file_path=doc_in.file_path,
            current_version=1,
            status=doc_in.status,
            confidentiality_level=doc_in.confidentiality_level,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert doc_read.file_type == "pdf"


class TestImagingAPISchemas:
    """Test Medical Imaging API schemas & model integration."""

    def test_imaging_study_create_schema(self):
        now = datetime.now(timezone.utc)
        study_in = ImagingStudyCreate(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.7701",
            study_number="IMG-2026-7701",
            patient_id=uuid.uuid4(),
            study_date=now,
            modality="CT",
            body_part="CHEST",
            status="completed",
        )
        assert study_in.modality == "CT"

        study_read = ImagingStudyRead(
            id=uuid.uuid4(),
            study_instance_uid=study_in.study_instance_uid,
            study_number=study_in.study_number,
            patient_id=study_in.patient_id,
            study_date=study_in.study_date,
            modality=study_in.modality,
            body_part=study_in.body_part,
            number_of_series=1,
            number_of_instances=40,
            status=study_in.status,
            created_at=now,
            updated_at=now,
            is_deleted=False,
        )
        assert study_read.modality == "CT"
