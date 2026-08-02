"""
Unit tests for Sprint 6 Laboratory Management ORM models and Pydantic DTO schemas.

Tests:
1. ORM Model Instantiation & Schema Attributes (Laboratory, LaboratoryDepartment, LaboratoryCategory, LaboratoryTest, LaboratoryOrder, LaboratoryOrderItem)
2. Pydantic DTO Serialization & Validation
"""

import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.core.laboratory import Laboratory
from app.models.core.laboratory_category import LaboratoryCategory
from app.models.core.laboratory_department import LaboratoryDepartment
from app.models.core.laboratory_order import LaboratoryOrder
from app.models.core.laboratory_order_item import LaboratoryOrderItem
from app.models.core.laboratory_test import LaboratoryTest
from app.schemas.core.laboratory import LaboratoryCreate, LaboratoryRead
from app.schemas.core.laboratory_category import LaboratoryCategoryCreate, LaboratoryCategoryRead
from app.schemas.core.laboratory_department import LaboratoryDepartmentCreate, LaboratoryDepartmentRead
from app.schemas.core.laboratory_order import LaboratoryOrderCreate, LaboratoryOrderRead
from app.schemas.core.laboratory_order_item import LaboratoryOrderItemCreate, LaboratoryOrderItemRead
from app.schemas.core.laboratory_test import LaboratoryTestCreate, LaboratoryTestRead


class TestLaboratoryModels:
    """Unit tests for Laboratory domain ORM models."""

    def test_laboratory_model_attributes(self):
        hosp_id = uuid.uuid4()
        lab = Laboratory(
            name="Main Central Clinical Laboratory",
            code="LAB-CENTRAL-01",
            lab_type="hospital",
            hospital_id=hosp_id,
            license_number="LIC-LAB-9921",
            clia_number="10D9988221",
            phone="555-0192",
            email="lab@hospital.org",
        )
        assert lab.__tablename__ == "laboratories"
        assert lab.name == "Main Central Clinical Laboratory"
        assert lab.code == "LAB-CENTRAL-01"
        assert lab.lab_type == "hospital"
        assert lab.hospital_id == hosp_id

    def test_external_laboratory_model_attributes(self):
        lab = Laboratory(
            name="Quest Diagnostics Reference Lab",
            code="LAB-QUEST-REF",
            lab_type="external",
            hospital_id=None,
            clia_number="05D2019827",
        )
        assert lab.lab_type == "external"
        assert lab.hospital_id is None

    def test_laboratory_department_model_attributes(self):
        lab_id = uuid.uuid4()
        dept = LaboratoryDepartment(
            laboratory_id=lab_id,
            name="Hematology Division",
            code="HEM",
            description="Blood cell counts and coagulation studies",
            head_of_dept="Dr. Robert Chen",
        )
        assert dept.__tablename__ == "laboratory_departments"
        assert dept.laboratory_id == lab_id
        assert dept.code == "HEM"

    def test_laboratory_category_model_attributes(self):
        dept_id = uuid.uuid4()
        cat = LaboratoryCategory(
            department_id=dept_id,
            name="Coagulation Cascade",
            code="COAG",
            description="Prothrombin time and clotting factors",
        )
        assert cat.__tablename__ == "laboratory_categories"
        assert cat.department_id == dept_id
        assert cat.code == "COAG"

    def test_laboratory_test_individual_and_panel_attributes(self):
        lab_id = uuid.uuid4()
        cat_id = uuid.uuid4()

        # Individual Test
        test_ind = LaboratoryTest(
            laboratory_id=lab_id,
            category_id=cat_id,
            test_code="CBC-W-DIFF",
            test_name="Complete Blood Count with Differential",
            loinc_code="57021-8",
            specimen_type="Whole Blood",
            container_type="Lavender Top (EDTA)",
            is_panel=False,
            turnaround_time_hours=4,
            price=45.00,
        )
        assert test_ind.__tablename__ == "laboratory_tests"
        assert test_ind.test_code == "CBC-W-DIFF"
        assert test_ind.loinc_code == "57021-8"
        assert test_ind.is_panel is False

        # Test Panel
        test_panel = LaboratoryTest(
            laboratory_id=lab_id,
            category_id=cat_id,
            test_code="CMP-PANEL",
            test_name="Comprehensive Metabolic Panel",
            loinc_code="24323-8",
            is_panel=True,
        )
        assert test_panel.is_panel is True

    def test_laboratory_order_model_attributes(self):
        patient_id = uuid.uuid4()
        hospital_id = uuid.uuid4()
        doc_id = uuid.uuid4()
        lab_id = uuid.uuid4()

        order = LaboratoryOrder(
            order_number="ORD-2026-9901",
            patient_id=patient_id,
            hospital_id=hospital_id,
            doctor_id=doc_id,
            laboratory_id=lab_id,
            order_type="blood_work",
            status="ordered",
            priority="stat",
            clinical_notes="Rule out acute electrolyte imbalance",
            diagnosis_code="E11.9",
        )
        assert order.__tablename__ == "laboratory_orders"
        assert order.order_number == "ORD-2026-9901"
        assert order.status == "ordered"
        assert order.priority == "stat"

    def test_laboratory_order_item_model_attributes(self):
        order_id = uuid.uuid4()
        test_id = uuid.uuid4()

        item = LaboratoryOrderItem(
            order_id=order_id,
            test_id=test_id,
            test_name="Basic Metabolic Panel",
            loinc_code="51990-0",
            status="pending",
            specimen_id="BARCODE-99210",
        )
        assert item.__tablename__ == "laboratory_order_items"
        assert item.order_id == order_id
        assert item.test_id == test_id
        assert item.specimen_id == "BARCODE-99210"


class TestLaboratorySchemas:
    """Unit tests for Laboratory Pydantic DTO schemas."""

    def test_laboratory_create_and_read_schema(self):
        dto_in = LaboratoryCreate(
            name="Saint Jude Pathology Lab",
            code="LAB-STJUDE",
            lab_type="hospital",
            hospital_id=uuid.uuid4(),
            clia_number="99D1029384",
        )
        assert dto_in.name == "Saint Jude Pathology Lab"
        assert dto_in.lab_type == "hospital"

        now = datetime.now(timezone.utc)
        lab_id = uuid.uuid4()
        dto_read = LaboratoryRead(
            id=lab_id,
            name=dto_in.name,
            code=dto_in.code,
            lab_type=dto_in.lab_type,
            hospital_id=dto_in.hospital_id,
            created_at=now,
            updated_at=now,
            is_deleted=False,
        )
        assert dto_read.id == lab_id

    def test_laboratory_department_schema(self):
        dept_in = LaboratoryDepartmentCreate(
            laboratory_id=uuid.uuid4(),
            name="Microbiology Lab",
            code="MICRO",
            head_of_dept="Dr. Vance",
        )
        assert dept_in.code == "MICRO"

    def test_laboratory_category_schema(self):
        cat_in = LaboratoryCategoryCreate(
            name="Urinalysis & Kidney Function",
            code="URIN",
        )
        assert cat_in.code == "URIN"

    def test_laboratory_test_schema(self):
        test_in = LaboratoryTestCreate(
            test_code="HBA1C",
            test_name="Hemoglobin A1c",
            loinc_code="4548-4",
            is_panel=False,
            price=32.50,
        )
        assert test_in.test_code == "HBA1C"
        assert test_in.price == 32.50

    def test_laboratory_order_schema_with_items(self):
        item_in = LaboratoryOrderItemCreate(
            test_id=uuid.uuid4(),
            test_name="Serum Potassium",
            loinc_code="2823-3",
            specimen_id="SPEC-001",
        )
        order_in = LaboratoryOrderCreate(
            order_number="ORD-2026-00100",
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            order_type="blood_work",
            status="draft",
            priority="urgent",
            items=[item_in],
        )
        assert order_in.order_number == "ORD-2026-00100"
        assert len(order_in.items) == 1
        assert order_in.items[0].test_name == "Serum Potassium"
