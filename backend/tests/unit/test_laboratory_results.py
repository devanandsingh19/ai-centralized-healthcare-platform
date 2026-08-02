"""
Unit tests for Laboratory Results ORM models and Pydantic DTO schemas.

Tests:
1. ORM Model Instantiation & Schema Attributes (LabResult, LabResultItem, ReferenceRange, ResultAttachment, CriticalValue, ResultVerification)
2. Numeric, Text, Positive/Negative, Abnormal Flags, Critical Alert, & Verification Workflows
3. Pydantic DTO Serialization & Validation
"""

import uuid
from datetime import datetime, timezone

import pytest

from app.models.core.critical_value import CriticalValue
from app.models.core.lab_result import LabResult
from app.models.core.lab_result_item import LabResultItem
from app.models.core.reference_range import ReferenceRange
from app.models.core.result_attachment import ResultAttachment
from app.models.core.result_verification import ResultVerification
from app.schemas.core.critical_value import CriticalValueCreate, CriticalValueRead
from app.schemas.core.lab_result import LabResultCreate, LabResultRead
from app.schemas.core.lab_result_item import LabResultItemCreate, LabResultItemRead
from app.schemas.core.reference_range import ReferenceRangeCreate, ReferenceRangeRead
from app.schemas.core.result_attachment import ResultAttachmentCreate, ResultAttachmentRead
from app.schemas.core.result_verification import ResultVerificationCreate, ResultVerificationRead


class TestLaboratoryResultModels:
    """Unit tests for Laboratory Results domain ORM models."""

    def test_lab_result_model_attributes(self):
        order_id = uuid.uuid4()
        patient_id = uuid.uuid4()
        hospital_id = uuid.uuid4()
        doc_id = uuid.uuid4()
        lab_id = uuid.uuid4()

        result = LabResult(
            order_id=order_id,
            patient_id=patient_id,
            hospital_id=hospital_id,
            doctor_id=doc_id,
            laboratory_id=lab_id,
            report_number="REP-2026-8801",
            status="final",
            overall_interpretation="Complete Blood Count within normal physiological limits.",
        )
        assert result.__tablename__ == "lab_results"
        assert result.report_number == "REP-2026-8801"
        assert result.status == "final"
        assert result.order_id == order_id
        assert result.patient_id == patient_id

    def test_lab_result_item_numeric_text_boolean_outcomes(self):
        result_id = uuid.uuid4()
        test_id = uuid.uuid4()

        # Numeric Result Item with Abnormal Flag & Critical Alert
        item_num = LabResultItem(
            result_id=result_id,
            test_id=test_id,
            test_name="Serum Potassium",
            loinc_code="2823-3",
            result_type="numeric",
            result_value="6.8",
            result_numeric=6.8,
            unit="mmol/L",
            abnormal_flag="critical_high",
            is_critical=True,
            notes="Repeated and verified on secondary analyzer.",
        )
        assert item_num.__tablename__ == "lab_result_items"
        assert item_num.result_numeric == 6.8
        assert item_num.unit == "mmol/L"
        assert item_num.abnormal_flag == "critical_high"
        assert item_num.is_critical is True

        # Text / Qualitative Result Item
        item_text = LabResultItem(
            result_id=result_id,
            test_id=test_id,
            test_name="Urine Culture",
            loinc_code="630-0",
            result_type="qualitative",
            result_value="Heavy growth of Escherichia coli (>100,000 CFU/mL)",
            abnormal_flag="abnormal",
            is_critical=False,
        )
        assert item_text.result_type == "qualitative"
        assert "Escherichia coli" in item_text.result_value

        # Positive / Negative Boolean Outcome
        item_bool = LabResultItem(
            result_id=result_id,
            test_id=test_id,
            test_name="COVID-19 Rapid Antigen Test",
            loinc_code="94558-4",
            result_type="boolean",
            result_value="Positive",
            result_boolean=True,
            abnormal_flag="positive",
            is_critical=False,
        )
        assert item_bool.result_type == "boolean"
        assert item_bool.result_boolean is True
        assert item_bool.abnormal_flag == "positive"

    def test_reference_range_model_attributes(self):
        item_id = uuid.uuid4()
        ref = ReferenceRange(
            result_item_id=item_id,
            range_type="normal",
            low_value=3.5,
            high_value=5.1,
            text_range="3.5 - 5.1 mmol/L",
            unit="mmol/L",
            gender="all",
        )
        assert ref.__tablename__ == "lab_reference_ranges"
        assert ref.low_value == 3.5
        assert ref.high_value == 5.1
        assert ref.text_range == "3.5 - 5.1 mmol/L"

    def test_result_attachment_model_attributes(self):
        result_id = uuid.uuid4()
        attachment = ResultAttachment(
            result_id=result_id,
            file_name="LabReport_REP20268801.pdf",
            file_type="application/pdf",
            file_path="/storage/lab_reports/2026/REP20268801.pdf",
            file_size_bytes=1048576,
            description="Signed Pathology Laboratory Official PDF Report",
        )
        assert attachment.__tablename__ == "lab_result_attachments"
        assert attachment.file_name == "LabReport_REP20268801.pdf"
        assert attachment.file_size_bytes == 1048576

    def test_critical_value_alert_model_attributes(self):
        result_id = uuid.uuid4()
        doc_id = uuid.uuid4()
        crit = CriticalValue(
            result_id=result_id,
            critical_value_text="Serum Potassium 6.8 mmol/L - Critical High",
            notified_to_doctor_id=doc_id,
            notification_method="phone",
            comments="Phoned directly to Dr. Sarah Jenkins at 14:15 UTC.",
        )
        assert crit.__tablename__ == "lab_critical_values"
        assert crit.notified_to_doctor_id == doc_id
        assert crit.notification_method == "phone"

    def test_result_verification_model_attributes(self):
        result_id = uuid.uuid4()
        verifier_id = uuid.uuid4()
        verif = ResultVerification(
            result_id=result_id,
            verified_by=verifier_id,
            verification_type="pathologist",
            notes="Final pathologist sign-off after quality control review.",
        )
        assert verif.__tablename__ == "lab_result_verifications"
        assert verif.verified_by == verifier_id
        assert verif.verification_type == "pathologist"


class TestLaboratoryResultSchemas:
    """Unit tests for Laboratory Results Pydantic DTO schemas."""

    def test_lab_result_schema_nested_creation(self):
        ref_in = ReferenceRangeCreate(
            range_type="normal",
            low_value=70.0,
            high_value=99.0,
            text_range="70-99 mg/dL",
            unit="mg/dL",
        )
        item_in = LabResultItemCreate(
            test_id=uuid.uuid4(),
            test_name="Fasting Fasting Glucose",
            loinc_code="1558-6",
            result_type="numeric",
            result_value="92",
            result_numeric=92.0,
            unit="mg/dL",
            abnormal_flag="normal",
            reference_ranges=[ref_in],
        )
        attach_in = ResultAttachmentCreate(
            file_name="Report.pdf",
            file_type="pdf",
            file_path="/reports/Report.pdf",
        )
        crit_in = CriticalValueCreate(
            critical_value_text="Sample alert",
        )
        verif_in = ResultVerificationCreate(
            verified_by=uuid.uuid4(),
            verification_type="technician",
        )

        result_in = LabResultCreate(
            order_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            report_number="REP-2026-00999",
            status="final",
            items=[item_in],
            attachments=[attach_in],
            critical_values=[crit_in],
            verifications=[verif_in],
        )

        assert result_in.report_number == "REP-2026-00999"
        assert len(result_in.items) == 1
        assert result_in.items[0].result_numeric == 92.0
        assert len(result_in.items[0].reference_ranges) == 1
        assert result_in.items[0].reference_ranges[0].low_value == 70.0

    def test_lab_result_read_schema_serialization(self):
        now = datetime.now(timezone.utc)
        result_id = uuid.uuid4()
        read_dto = LabResultRead(
            id=result_id,
            order_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            report_number="REP-2026-00888",
            status="final",
            result_date=now,
            created_at=now,
            updated_at=now,
            is_deleted=False,
            items=[],
            attachments=[],
            critical_values=[],
            verifications=[],
        )
        assert read_dto.id == result_id
        assert read_dto.report_number == "REP-2026-00888"
