"""
Unit tests for Pharmacy Module ORM models and Pydantic DTO schemas.

Tests:
1. ORM Model Instantiation & Schema Attributes (Pharmacy, InventoryReference, MedicationDispense, MedicationAdministration, DispenseHistory)
2. Dispense statuses (Dispensed, Pending, Cancelled)
3. Medication Administration Records (Administration Time, Administered By, Dose)
4. Pydantic DTO Serialization & Validation
"""

import uuid
from datetime import date, datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.core.dispense_history import DispenseHistory
from app.models.core.inventory_reference import InventoryReference
from app.models.core.medication_administration import MedicationAdministration
from app.models.core.medication_dispense import MedicationDispense
from app.models.core.pharmacy import Pharmacy
from app.schemas.core.dispense_history import DispenseHistoryCreate, DispenseHistoryRead
from app.schemas.core.inventory_reference import InventoryReferenceCreate, InventoryReferenceRead
from app.schemas.core.medication_administration import (
    MedicationAdministrationCreate,
    MedicationAdministrationRead,
)
from app.schemas.core.medication_dispense import (
    MedicationDispenseCreate,
    MedicationDispenseRead,
    MedicationDispenseStatusUpdate,
)
from app.schemas.core.pharmacy import PharmacyCreate, PharmacyRead


class TestPharmacyModels:
    """Unit tests for Pharmacy module ORM models."""

    def test_pharmacy_model_attributes(self):
        hospital_id = uuid.uuid4()
        pharmacy = Pharmacy(
            name="Main Inpatient Pharmacy",
            code="PHARM-MAIN-01",
            pharmacy_type="inpatient",
            hospital_id=hospital_id,
            license_number="LIC-PHARM-9912",
            npi="1982736450",
            phone="555-0188",
            email="pharmacy@hospital.org",
            is_active=True,
        )
        assert pharmacy.__tablename__ == "pharmacies"
        assert pharmacy.name == "Main Inpatient Pharmacy"
        assert pharmacy.code == "PHARM-MAIN-01"
        assert pharmacy.pharmacy_type == "inpatient"
        assert pharmacy.hospital_id == hospital_id
        assert pharmacy.npi == "1982736450"
        assert pharmacy.is_active is True

    def test_inventory_reference_model_attributes(self):
        pharmacy_id = uuid.uuid4()
        medication_id = uuid.uuid4()
        exp_date = date(2027, 12, 31)

        inv_ref = InventoryReference(
            pharmacy_id=pharmacy_id,
            medication_id=medication_id,
            sku="SKU-AMOX-500",
            lot_number="LOT-2026-X99",
            expiration_date=exp_date,
            batch_code="BATCH-0091",
            location_code="Shelf A-3",
        )
        assert inv_ref.__tablename__ == "inventory_references"
        assert inv_ref.pharmacy_id == pharmacy_id
        assert inv_ref.medication_id == medication_id
        assert inv_ref.sku == "SKU-AMOX-500"
        assert inv_ref.lot_number == "LOT-2026-X99"
        assert inv_ref.expiration_date == exp_date
        assert inv_ref.location_code == "Shelf A-3"

    def test_medication_dispense_statuses(self):
        pharmacy_id = uuid.uuid4()
        patient_id = uuid.uuid4()
        medication_id = uuid.uuid4()

        # Pending Dispense
        disp_pending = MedicationDispense(
            dispense_number="DSP-2026-0001",
            pharmacy_id=pharmacy_id,
            patient_id=patient_id,
            medication_id=medication_id,
            status="pending",
            quantity_dispensed=30.0,
            unit_of_measure="tablets",
            days_supply=10,
        )
        assert disp_pending.status == "pending"

        # Dispensed
        now = datetime.now(timezone.utc)
        disp_dispensed = MedicationDispense(
            dispense_number="DSP-2026-0002",
            pharmacy_id=pharmacy_id,
            patient_id=patient_id,
            medication_id=medication_id,
            status="dispensed",
            quantity_dispensed=60.0,
            dispensed_date=now,
        )
        assert disp_dispensed.status == "dispensed"
        assert disp_dispensed.dispensed_date == now

        # Cancelled
        disp_cancelled = MedicationDispense(
            dispense_number="DSP-2026-0003",
            pharmacy_id=pharmacy_id,
            patient_id=patient_id,
            medication_id=medication_id,
            status="cancelled",
            cancellation_reason="Order revoked by physician",
        )
        assert disp_cancelled.status == "cancelled"
        assert disp_cancelled.cancellation_reason == "Order revoked by physician"

    def test_medication_administration_records_attributes(self):
        patient_id = uuid.uuid4()
        medication_id = uuid.uuid4()
        dispense_id = uuid.uuid4()
        nurse_id = uuid.uuid4()
        admin_time = datetime(2026, 8, 5, 14, 30, tzinfo=timezone.utc)

        mar = MedicationAdministration(
            administration_number="MAR-2026-0010",
            patient_id=patient_id,
            medication_id=medication_id,
            dispense_id=dispense_id,
            administered_by_id=nurse_id,
            administered_at=admin_time,
            dose_quantity=500.0,
            dose_unit="mg",
            route="Oral",
            site="N/A",
            status="given",
        )
        assert mar.__tablename__ == "medication_administrations"
        assert mar.administration_number == "MAR-2026-0010"
        assert mar.patient_id == patient_id
        assert mar.medication_id == medication_id
        assert mar.dispense_id == dispense_id
        assert mar.administered_by_id == nurse_id
        assert mar.administered_at == admin_time
        assert mar.dose_quantity == 500.0
        assert mar.dose_unit == "mg"
        assert mar.status == "given"

    def test_dispense_history_model_attributes(self):
        dispense_id = uuid.uuid4()
        user_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        history = DispenseHistory(
            dispense_id=dispense_id,
            previous_status="pending",
            new_status="dispensed",
            changed_by_id=user_id,
            changed_at=now,
            change_reason="Pharmacist verification complete",
        )
        assert history.__tablename__ == "dispense_histories"
        assert history.dispense_id == dispense_id
        assert history.previous_status == "pending"
        assert history.new_status == "dispensed"
        assert history.changed_by_id == user_id


class TestPharmacySchemas:
    """Unit tests for Pharmacy module Pydantic DTO schemas."""

    def test_pharmacy_create_and_read_schema(self):
        dto_in = PharmacyCreate(
            name="Community Health Pharmacy",
            code="PHARM-COMM-01",
            pharmacy_type="retail",
            phone="555-9988",
        )
        assert dto_in.name == "Community Health Pharmacy"
        assert dto_in.pharmacy_type == "retail"

        pharm_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        dto_read = PharmacyRead(
            id=pharm_id,
            name=dto_in.name,
            code=dto_in.code,
            pharmacy_type=dto_in.pharmacy_type,
            phone=dto_in.phone,
            created_at=now,
            updated_at=now,
            is_deleted=False,
        )
        assert dto_read.id == pharm_id

    def test_inventory_reference_schema(self):
        inv_in = InventoryReferenceCreate(
            pharmacy_id=uuid.uuid4(),
            medication_id=uuid.uuid4(),
            sku="SKU-MET-1000",
            lot_number="LOT-MET-01",
            expiration_date=date(2028, 6, 30),
            location_code="Bin-14",
        )
        assert inv_in.sku == "SKU-MET-1000"
        assert inv_in.expiration_date == date(2028, 6, 30)

        read_dto = InventoryReferenceRead(
            id=uuid.uuid4(),
            pharmacy_id=inv_in.pharmacy_id,
            medication_id=inv_in.medication_id,
            sku=inv_in.sku,
            lot_number=inv_in.lot_number,
            expiration_date=inv_in.expiration_date,
            location_code=inv_in.location_code,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert read_dto.sku == "SKU-MET-1000"

    def test_medication_dispense_schema_validation(self):
        # Valid pending status
        disp_in = MedicationDispenseCreate(
            dispense_number="DSP-2026-9001",
            pharmacy_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            medication_id=uuid.uuid4(),
            status="pending",
            quantity_dispensed=30.0,
            unit_of_measure="tablets",
            days_supply=30,
        )
        assert disp_in.status == "pending"
        assert disp_in.quantity_dispensed == 30.0

        # Valid status update to dispensed
        status_up = MedicationDispenseStatusUpdate(
            status="dispensed",
            change_reason="Verified by Pharmacist",
        )
        assert status_up.status == "dispensed"

        # Valid status update to cancelled
        status_cancel = MedicationDispenseStatusUpdate(
            status="cancelled",
            change_reason="Patient requested cancellation",
        )
        assert status_cancel.status == "cancelled"

        # Invalid status should raise ValidationError
        with pytest.raises(ValidationError):
            MedicationDispenseCreate(
                dispense_number="DSP-INVALID",
                pharmacy_id=uuid.uuid4(),
                patient_id=uuid.uuid4(),
                medication_id=uuid.uuid4(),
                status="unknown_status",
            )

        # Invalid negative quantity should raise ValidationError
        with pytest.raises(ValidationError):
            MedicationDispenseCreate(
                dispense_number="DSP-INVALID-QTY",
                pharmacy_id=uuid.uuid4(),
                patient_id=uuid.uuid4(),
                medication_id=uuid.uuid4(),
                quantity_dispensed=-5.0,
            )

    def test_medication_administration_mar_schema(self):
        nurse_id = uuid.uuid4()
        admin_time = datetime.now(timezone.utc)

        mar_in = MedicationAdministrationCreate(
            administration_number="MAR-2026-9001",
            patient_id=uuid.uuid4(),
            medication_id=uuid.uuid4(),
            administered_by_id=nurse_id,
            administered_at=admin_time,
            dose_quantity=2.0,
            dose_unit="tablets",
            route="Oral",
            status="given",
        )
        assert mar_in.administered_by_id == nurse_id
        assert mar_in.administered_at == admin_time
        assert mar_in.dose_quantity == 2.0
        assert mar_in.dose_unit == "tablets"

        # Invalid dose_quantity <= 0 should raise ValidationError
        with pytest.raises(ValidationError):
            MedicationAdministrationCreate(
                administration_number="MAR-INVALID-DOSE",
                patient_id=uuid.uuid4(),
                medication_id=uuid.uuid4(),
                dose_quantity=0.0,
                dose_unit="mg",
            )

        # Invalid status should raise ValidationError
        with pytest.raises(ValidationError):
            MedicationAdministrationCreate(
                administration_number="MAR-INVALID-STATUS",
                patient_id=uuid.uuid4(),
                medication_id=uuid.uuid4(),
                dose_quantity=100.0,
                dose_unit="mg",
                status="invalid_mar_status",
            )

    def test_dispense_history_schema(self):
        hist_in = DispenseHistoryCreate(
            dispense_id=uuid.uuid4(),
            previous_status="pending",
            new_status="dispensed",
            changed_by_id=uuid.uuid4(),
            changed_at=datetime.now(timezone.utc),
            change_reason="Order fulfilled",
        )
        assert hist_in.previous_status == "pending"
        assert hist_in.new_status == "dispensed"
