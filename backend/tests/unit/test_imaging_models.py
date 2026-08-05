"""
Unit tests for Medical Imaging Metadata ORM models and Pydantic DTO schemas.

Tests:
1. ORM Model Instantiation & Attributes (ImagingStudy, ImagingSeries, ImagingInstance, ImagingReport)
2. Supported Modalities (X-Ray, CT, MRI, Ultrasound, PET, ECG)
3. Required Stored Fields (Study Date, Modality, Body Part, Ordering Doctor, Radiologist, File Reference)
4. Pydantic DTO Serialization & Validation rules
"""

import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.core.imaging_instance import ImagingInstance
from app.models.core.imaging_report import ImagingReport
from app.models.core.imaging_series import ImagingSeries
from app.models.core.imaging_study import ImagingStudy
from app.schemas.core.imaging_instance import ImagingInstanceCreate, ImagingInstanceRead
from app.schemas.core.imaging_report import ImagingReportCreate, ImagingReportRead
from app.schemas.core.imaging_series import ImagingSeriesCreate, ImagingSeriesRead
from app.schemas.core.imaging_study import ImagingStudyCreate, ImagingStudyRead


class TestImagingModels:
    """Unit tests for Medical Imaging Metadata ORM models."""

    def test_imaging_study_modalities_and_stored_fields(self):
        patient_id = uuid.uuid4()
        ordering_doc_id = uuid.uuid4()
        radiologist_id = uuid.uuid4()
        study_date = datetime(2026, 8, 5, 10, 0, tzinfo=timezone.utc)

        # X-Ray Study
        study_xray = ImagingStudy(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.9901",
            study_number="IMG-XRAY-001",
            patient_id=patient_id,
            study_date=study_date,
            modality="X-Ray",
            body_part="CHEST",
            ordering_doctor_id=ordering_doc_id,
            radiologist_id=radiologist_id,
            status="completed",
        )
        assert study_xray.__tablename__ == "imaging_studies"
        assert study_xray.study_date == study_date
        assert study_xray.modality == "X-Ray"
        assert study_xray.body_part == "CHEST"
        assert study_xray.ordering_doctor_id == ordering_doc_id
        assert study_xray.radiologist_id == radiologist_id

        # CT Study
        study_ct = ImagingStudy(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.9902",
            study_number="IMG-CT-002",
            patient_id=patient_id,
            study_date=study_date,
            modality="CT",
            body_part="ABDOMEN",
            ordering_doctor_id=ordering_doc_id,
        )
        assert study_ct.modality == "CT"

        # MRI Study
        study_mri = ImagingStudy(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.9903",
            study_number="IMG-MRI-003",
            patient_id=patient_id,
            study_date=study_date,
            modality="MRI",
            body_part="BRAIN",
        )
        assert study_mri.modality == "MRI"

        # Ultrasound Study
        study_us = ImagingStudy(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.9904",
            study_number="IMG-US-004",
            patient_id=patient_id,
            study_date=study_date,
            modality="Ultrasound",
            body_part="PELVIS",
        )
        assert study_us.modality == "Ultrasound"

        # PET Study
        study_pet = ImagingStudy(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.9905",
            study_number="IMG-PET-005",
            patient_id=patient_id,
            study_date=study_date,
            modality="PET",
            body_part="WHOLE_BODY",
        )
        assert study_pet.modality == "PET"

        # ECG Study
        study_ecg = ImagingStudy(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.9906",
            study_number="IMG-ECG-006",
            patient_id=patient_id,
            study_date=study_date,
            modality="ECG",
            body_part="CARDIAC",
        )
        assert study_ecg.modality == "ECG"

    def test_imaging_series_model_attributes(self):
        study_id = uuid.uuid4()
        series = ImagingSeries(
            study_id=study_id,
            series_instance_uid="1.2.840.113619.2.55.3.28311510.9901.1",
            series_number=1,
            modality="CT",
            series_description="Axial 5mm Soft Tissue",
            body_part_examined="CHEST",
            protocol_name="Chest Routine",
            number_of_instances=45,
        )
        assert series.__tablename__ == "imaging_series"
        assert series.study_id == study_id
        assert series.series_instance_uid == "1.2.840.113619.2.55.3.28311510.9901.1"
        assert series.series_number == 1
        assert series.number_of_instances == 45

    def test_imaging_instance_file_reference_attributes(self):
        series_id = uuid.uuid4()
        instance = ImagingInstance(
            series_id=series_id,
            sop_instance_uid="1.2.840.113619.2.55.3.28311510.9901.1.101",
            instance_number=1,
            file_reference="s3://pacs-archive/2026/08/study_9901/slice_001.dcm",
            mime_type="application/dicom",
            file_size_bytes=524288,
            image_position="0.0\\0.0\\-120.0",
            slice_thickness=5.0,
        )
        assert instance.__tablename__ == "imaging_instances"
        assert instance.series_id == series_id
        assert instance.file_reference == "s3://pacs-archive/2026/08/study_9901/slice_001.dcm"
        assert instance.mime_type == "application/dicom"

    def test_imaging_report_model_attributes(self):
        study_id = uuid.uuid4()
        radiologist_id = uuid.uuid4()
        reported_time = datetime.now(timezone.utc)

        report = ImagingReport(
            report_number="RAD-RPT-2026-0001",
            study_id=study_id,
            radiologist_id=radiologist_id,
            status="final",
            findings="Lungs are clear bilaterally without focal consolidation, pneumothorax, or pleural effusion. Cardiac silhouette size is normal.",
            impression="Normal 2-view chest radiograph.",
            reported_at=reported_time,
        )
        assert report.__tablename__ == "imaging_reports"
        assert report.report_number == "RAD-RPT-2026-0001"
        assert report.study_id == study_id
        assert report.radiologist_id == radiologist_id
        assert report.status == "final"
        assert "Lungs are clear" in report.findings


class TestImagingSchemas:
    """Unit tests for Medical Imaging Metadata Pydantic DTO schemas."""

    def test_imaging_study_schema_validation(self):
        doc_id = uuid.uuid4()
        rad_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        study_in = ImagingStudyCreate(
            study_instance_uid="1.2.840.113619.2.55.3.28311510.8801",
            study_number="IMG-2026-8801",
            patient_id=uuid.uuid4(),
            study_date=now,
            modality="MRI",
            body_part="BRAIN",
            ordering_doctor_id=doc_id,
            radiologist_id=rad_id,
            status="completed",
        )
        assert study_in.modality == "MRI"
        assert study_in.body_part == "BRAIN"

        study_read = ImagingStudyRead(
            id=uuid.uuid4(),
            study_instance_uid=study_in.study_instance_uid,
            study_number=study_in.study_number,
            patient_id=study_in.patient_id,
            study_date=study_in.study_date,
            modality=study_in.modality,
            body_part=study_in.body_part,
            ordering_doctor_id=study_in.ordering_doctor_id,
            radiologist_id=study_in.radiologist_id,
            number_of_series=2,
            number_of_instances=60,
            status=study_in.status,
            created_at=now,
            updated_at=now,
            is_deleted=False,
        )
        assert study_read.modality == "MRI"

        # Invalid Modality raises ValidationError
        with pytest.raises(ValidationError):
            ImagingStudyCreate(
                study_instance_uid="1.2.840.113619.2.55.3.28311510.9999",
                study_number="IMG-INVALID",
                patient_id=uuid.uuid4(),
                study_date=now,
                modality="INVALID_MODALITY",
                body_part="CHEST",
            )

    def test_imaging_series_schema(self):
        series_in = ImagingSeriesCreate(
            study_id=uuid.uuid4(),
            series_instance_uid="1.2.840.113619.2.55.3.28311510.8801.1",
            series_number=1,
            modality="CT",
            series_description="Axial Contrast",
            number_of_instances=30,
        )
        assert series_in.modality == "CT"

        series_read = ImagingSeriesRead(
            id=uuid.uuid4(),
            study_id=series_in.study_id,
            series_instance_uid=series_in.series_instance_uid,
            series_number=series_in.series_number,
            modality=series_in.modality,
            number_of_instances=30,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert series_read.series_number == 1

    def test_imaging_instance_schema(self):
        inst_in = ImagingInstanceCreate(
            series_id=uuid.uuid4(),
            sop_instance_uid="1.2.840.113619.2.55.3.28311510.8801.1.1",
            instance_number=1,
            file_reference="/data/imaging/slice_001.dcm",
            mime_type="application/dicom",
            file_size_bytes=1048576,
        )
        assert inst_in.file_reference == "/data/imaging/slice_001.dcm"

        inst_read = ImagingInstanceRead(
            id=uuid.uuid4(),
            series_id=inst_in.series_id,
            sop_instance_uid=inst_in.sop_instance_uid,
            instance_number=inst_in.instance_number,
            file_reference=inst_in.file_reference,
            mime_type=inst_in.mime_type,
            file_size_bytes=inst_in.file_size_bytes,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert inst_read.instance_number == 1

    def test_imaging_report_schema_validation(self):
        rpt_in = ImagingReportCreate(
            report_number="RAD-2026-0001",
            study_id=uuid.uuid4(),
            radiologist_id=uuid.uuid4(),
            status="final",
            findings="No acute intracranial hemorrhage or territorial infarction.",
            impression="Unremarkable non-contrast head CT.",
        )
        assert rpt_in.status == "final"

        # Invalid status raises ValidationError
        with pytest.raises(ValidationError):
            ImagingReportCreate(
                report_number="RAD-INVALID",
                study_id=uuid.uuid4(),
                status="invalid_report_status",
                findings="Test findings",
            )
