"""
Unit tests for Medication Management ORM models and Pydantic DTO schemas.

Tests:
1. ORM Model Instantiation & Schema Attributes (MedicationCategory, MedicationRoute, MedicationFrequency, MedicationInstruction, Medication, Prescription, PrescriptionItem)
2. Generic Name, Brand Name, Dosage, Frequency, Duration, Route, Refills, & Prescription Status Workflows
3. Pydantic DTO Serialization & Validation for all 7 entities
"""

import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.core.medication import Medication
from app.models.core.medication_category import MedicationCategory
from app.models.core.medication_frequency import MedicationFrequency
from app.models.core.medication_instruction import MedicationInstruction
from app.models.core.medication_route import MedicationRoute
from app.models.core.prescription import Prescription
from app.models.core.prescription_item import PrescriptionItem
from app.schemas.core.medication import MedicationCreate, MedicationRead
from app.schemas.core.medication_category import MedicationCategoryCreate, MedicationCategoryRead
from app.schemas.core.medication_frequency import MedicationFrequencyCreate, MedicationFrequencyRead
from app.schemas.core.medication_instruction import MedicationInstructionCreate, MedicationInstructionRead
from app.schemas.core.medication_route import MedicationRouteCreate, MedicationRouteRead
from app.schemas.core.prescription import PrescriptionCreate, PrescriptionRead
from app.schemas.core.prescription_item import PrescriptionItemCreate, PrescriptionItemRead


class TestMedicationModels:
    """Unit tests for Medication Management domain ORM models."""

    def test_medication_category_model(self):
        cat = MedicationCategory(
            name="Antibiotics",
            code="ANTIBIOTIC",
            description="Broad-spectrum antimicrobial agents",
            is_active=True,
        )
        assert cat.__tablename__ == "medication_categories"
        assert cat.name == "Antibiotics"
        assert cat.code == "ANTIBIOTIC"

    def test_medication_route_model(self):
        route = MedicationRoute(
            code="oral",
            name="Oral",
            abbreviation="PO",
            description="Oral administration by mouth",
        )
        assert route.__tablename__ == "medication_routes"
        assert route.code == "oral"
        assert route.abbreviation == "PO"

    def test_medication_frequency_model(self):
        freq = MedicationFrequency(
            code="BID",
            name="Twice Daily",
            abbreviation="BID",
            times_per_day=2.0,
            interval_hours=12,
        )
        assert freq.__tablename__ == "medication_frequencies"
        assert freq.code == "BID"
        assert freq.times_per_day == 2.0
        assert freq.interval_hours == 12

    def test_medication_instruction_model(self):
        instr = MedicationInstruction(
            code="WITH_FOOD",
            instruction_text="Take with food or milk to avoid gastric distress",
            language="en",
        )
        assert instr.__tablename__ == "medication_instructions"
        assert instr.code == "WITH_FOOD"
        assert "food or milk" in instr.instruction_text

    def test_medication_model_generic_and_brand_names(self):
        cat_id = uuid.uuid4()
        med = Medication(
            category_id=cat_id,
            generic_name="Amoxicillin",
            brand_name="Amoxil",
            code="MED-AMOX-500",
            rxnorm_code="308182",
            form="Capsule",
            strength="500 mg",
            manufacturer="GlaxoSmithKline",
            is_controlled=False,
        )
        assert med.__tablename__ == "medications"
        assert med.generic_name == "Amoxicillin"
        assert med.brand_name == "Amoxil"
        assert med.code == "MED-AMOX-500"
        assert med.rxnorm_code == "308182"
        assert med.form == "Capsule"
        assert med.strength == "500 mg"

    def test_prescription_header_model_status(self):
        pat_id = uuid.uuid4()
        enc_id = uuid.uuid4()
        doc_id = uuid.uuid4()
        hosp_id = uuid.uuid4()

        rx = Prescription(
            prescription_number="RX-2026-90001",
            patient_id=pat_id,
            encounter_id=enc_id,
            doctor_id=doc_id,
            hospital_id=hosp_id,
            status="active",
            notes="Acute bronchitis treatment course",
        )
        assert rx.__tablename__ == "prescriptions"
        assert rx.prescription_number == "RX-2026-90001"
        assert rx.status == "active"
        assert rx.patient_id == pat_id

    def test_prescription_item_model_dosage_duration_refills(self):
        rx_id = uuid.uuid4()
        med_id = uuid.uuid4()
        route_id = uuid.uuid4()
        freq_id = uuid.uuid4()
        instr_id = uuid.uuid4()

        item = PrescriptionItem(
            prescription_id=rx_id,
            medication_id=med_id,
            route_id=route_id,
            frequency_id=freq_id,
            instruction_id=instr_id,
            dosage="500 mg",
            frequency="Twice daily",
            route="oral",
            duration_days=7,
            quantity=14,
            refills_allowed=2,
            refills_used=0,
            instructions="Take 1 capsule every 12 hours with meals.",
            start_date=date(2026, 8, 2),
            end_date=date(2026, 8, 9),
            status="active",
        )
        assert item.__tablename__ == "prescription_items"
        assert item.dosage == "500 mg"
        assert item.frequency == "Twice daily"
        assert item.route == "oral"
        assert item.duration_days == 7
        assert item.quantity == 14
        assert item.refills_allowed == 2
        assert item.refills_used == 0


class TestMedicationSchemas:
    """Unit tests for Medication Management Pydantic DTO schemas."""

    def test_medication_category_schema(self):
        cat_in = MedicationCategoryCreate(
            name="Analgesics",
            code="ANALGESIC",
            description="Pain relievers",
        )
        assert cat_in.code == "ANALGESIC"

    def test_medication_route_schema(self):
        route_in = MedicationRouteCreate(
            code="intravenous",
            name="Intravenous",
            abbreviation="IV",
        )
        assert route_in.abbreviation == "IV"

    def test_medication_frequency_schema(self):
        freq_in = MedicationFrequencyCreate(
            code="TID",
            name="Three Times Daily",
            abbreviation="TID",
            times_per_day=3.0,
            interval_hours=8,
        )
        assert freq_in.interval_hours == 8

    def test_medication_instruction_schema(self):
        instr_in = MedicationInstructionCreate(
            code="BEFORE_MEALS",
            instruction_text="Take 30 minutes before food",
        )
        assert instr_in.code == "BEFORE_MEALS"

    def test_medication_schema(self):
        med_in = MedicationCreate(
            generic_name="Metformin",
            brand_name="Glucophage",
            code="MED-MET-500",
            rxnorm_code="860975",
            form="Tablet",
            strength="500 mg",
        )
        assert med_in.generic_name == "Metformin"
        assert med_in.brand_name == "Glucophage"

    def test_prescription_and_item_schema(self):
        item_in = PrescriptionItemCreate(
            medication_id=uuid.uuid4(),
            dosage="500 mg",
            frequency="BID",
            route="oral",
            duration_days=30,
            quantity=60,
            refills_allowed=3,
            instructions="Take with meals.",
        )
        rx_in = PrescriptionCreate(
            prescription_number="RX-2026-88001",
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            status="active",
            items=[item_in],
        )

        assert rx_in.prescription_number == "RX-2026-88001"
        assert len(rx_in.items) == 1
        assert rx_in.items[0].dosage == "500 mg"
        assert rx_in.items[0].refills_allowed == 3

    def test_prescription_read_schema_serialization(self):
        now = datetime.now(timezone.utc)
        rx_id = uuid.uuid4()
        read_dto = PrescriptionRead(
            id=rx_id,
            prescription_number="RX-2026-88002",
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            prescribed_date=now,
            status="active",
            created_at=now,
            updated_at=now,
            is_deleted=False,
            items=[],
        )
        assert read_dto.id == rx_id
        assert read_dto.prescription_number == "RX-2026-88002"
