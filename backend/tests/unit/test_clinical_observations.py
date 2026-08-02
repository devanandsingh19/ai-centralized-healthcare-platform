"""
Unit tests for Clinical Observations domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import datetime, timezone

import pytest

from app.models.core import (
    Observation,
    ObservationCategory,
    ObservationReferenceRange,
    VitalSigns,
)
from app.schemas.core import (
    ObservationCategoryCreate,
    ObservationCategoryRead,
    ObservationCreate,
    ObservationRead,
    ObservationReferenceRangeCreate,
    ObservationReferenceRangeRead,
    VitalSignsCreate,
    VitalSignsRead,
)


def test_observation_category_model_and_schemas():
    """Verify ObservationCategory ORM model and Pydantic DTO schemas."""
    cat_id = uuid.uuid4()
    category = ObservationCategory(
        id=cat_id,
        code="vital_signs",
        name="Vital Signs Measurements",
        description="Clinical physical measurement observations",
        is_active=True,
    )

    assert category.id == cat_id
    assert category.code == "vital_signs"
    assert category.is_active is True

    create_dto = ObservationCategoryCreate(
        code="vital_signs",
        name="Vital Signs Measurements",
        is_active=True,
    )
    assert create_dto.code == "vital_signs"

    read_dto = ObservationCategoryRead(
        id=cat_id,
        code="vital_signs",
        name="Vital Signs Measurements",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert read_dto.id == cat_id


def test_observation_reference_range_model_and_schemas():
    """Verify ObservationReferenceRange ORM model and Pydantic DTO schemas."""
    ref_id = uuid.uuid4()
    ref_range = ObservationReferenceRange(
        id=ref_id,
        observation_code="8867-4",
        observation_name="Heart Rate",
        unit="bpm",
        low_val=60.0,
        high_val=100.0,
        critical_low_val=40.0,
        critical_high_val=140.0,
        gender="all",
        age_min=18,
        age_max=120,
        range_text="60 - 100 bpm (Adult)",
    )

    assert ref_range.id == ref_id
    assert ref_range.observation_code == "8867-4"
    assert ref_range.low_val == 60.0
    assert ref_range.high_val == 100.0

    create_dto = ObservationReferenceRangeCreate(
        observation_code="8867-4",
        observation_name="Heart Rate",
        unit="bpm",
        low_val=60.0,
        high_val=100.0,
    )
    assert create_dto.observation_code == "8867-4"

    read_dto = ObservationReferenceRangeRead(
        id=ref_id,
        observation_code="8867-4",
        observation_name="Heart Rate",
        unit="bpm",
        low_val=60.0,
        high_val=100.0,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert read_dto.id == ref_id


def test_vital_signs_model_and_schemas():
    """Verify VitalSigns ORM model with BP, HR, RR, Temp, Weight, Height, BMI, Blood Sugar, and SpO2."""
    vitals_id = uuid.uuid4()
    p_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    rec_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    vitals = VitalSigns(
        id=vitals_id,
        patient_id=p_id,
        encounter_id=enc_id,
        recorded_by=rec_id,
        recorded_at=now,
        systolic_bp=120,
        diastolic_bp=80,
        heart_rate=72,
        respiratory_rate=16,
        temperature=36.8,
        temperature_unit="C",
        weight=70.5,
        weight_unit="kg",
        height=175.0,
        height_unit="cm",
        bmi=23.02,
        blood_sugar=95.0,
        blood_sugar_context="fasting",
        oxygen_saturation=98.5,
        notes="All vital signs within normal limits",
    )

    assert vitals.id == vitals_id
    assert vitals.systolic_bp == 120
    assert vitals.diastolic_bp == 80
    assert vitals.heart_rate == 72
    assert vitals.respiratory_rate == 16
    assert vitals.temperature == 36.8
    assert vitals.weight == 70.5
    assert vitals.height == 175.0
    assert vitals.bmi == 23.02
    assert vitals.blood_sugar == 95.0
    assert vitals.oxygen_saturation == 98.5

    # Pydantic schema validation
    vs_create = VitalSignsCreate(
        patient_id=p_id,
        encounter_id=enc_id,
        systolic_bp=120,
        diastolic_bp=80,
        heart_rate=72,
        blood_sugar=95.0,
        blood_sugar_context="fasting",
    )
    assert vs_create.systolic_bp == 120

    vs_read = VitalSignsRead(
        id=vitals_id,
        patient_id=p_id,
        encounter_id=enc_id,
        recorded_by=rec_id,
        recorded_at=now,
        systolic_bp=120,
        diastolic_bp=80,
        heart_rate=72,
        respiratory_rate=16,
        temperature=36.8,
        temperature_unit="C",
        weight=70.5,
        weight_unit="kg",
        height=175.0,
        height_unit="cm",
        bmi=23.02,
        blood_sugar=95.0,
        blood_sugar_context="fasting",
        oxygen_saturation=98.5,
        created_at=now,
        updated_at=now,
        is_deleted=False,
    )
    assert vs_read.id == vitals_id


def test_observation_model_and_schemas():
    """Verify general Observation ORM model and Pydantic DTO schemas."""
    obs_id = uuid.uuid4()
    p_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    cat_id = uuid.uuid4()
    vs_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    obs = Observation(
        id=obs_id,
        patient_id=p_id,
        encounter_id=enc_id,
        doctor_id=doc_id,
        category_id=cat_id,
        vital_signs_id=vs_id,
        category="vital_signs",
        observation_code="8480-6",
        observation_name="Systolic Blood Pressure",
        value_numeric=120.0,
        unit="mmHg",
        reference_range="90 - 120 mmHg",
        interpretation="normal",
        observed_at=now,
        body_site="Left Brachial Artery",
        method="Auscultation",
        status="final",
        notes="Automated cuff measurement",
    )

    assert obs.id == obs_id
    assert obs.patient_id == p_id
    assert obs.observation_name == "Systolic Blood Pressure"
    assert obs.value_numeric == 120.0
    assert obs.interpretation == "normal"

    # Schema checks
    obs_create = ObservationCreate(
        patient_id=p_id,
        observation_name="Systolic Blood Pressure",
        value_numeric=120.0,
        unit="mmHg",
        status="final",
    )
    assert obs_create.observation_name == "Systolic Blood Pressure"

    obs_read = ObservationRead(
        id=obs_id,
        patient_id=p_id,
        encounter_id=enc_id,
        observation_name="Systolic Blood Pressure",
        value_numeric=120.0,
        unit="mmHg",
        interpretation="normal",
        observed_at=now,
        status="final",
        created_at=now,
        updated_at=now,
        is_deleted=False,
    )
    assert obs_read.id == obs_id
