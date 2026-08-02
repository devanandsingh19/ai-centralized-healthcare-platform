"""
Unit tests for Diagnosis Management domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.core import (
    Diagnosis,
    DiagnosisCategory,
    DiagnosisHistory,
    ProblemList,
)
from app.schemas.core import (
    DiagnosisCategoryCreate,
    DiagnosisCategoryRead,
    DiagnosisCreate,
    DiagnosisHistoryCreate,
    DiagnosisHistoryRead,
    DiagnosisRead,
    ProblemListCreate,
    ProblemListRead,
)


def test_diagnosis_category_model_and_schemas():
    """Verify DiagnosisCategory ORM model and Pydantic DTO schemas."""
    cat_id = uuid.uuid4()
    cat = DiagnosisCategory(
        id=cat_id,
        code="cardiovascular",
        name="Cardiovascular System Disorders",
        description="Conditions affecting heart and blood vessels",
        is_active=True,
    )
    assert cat.id == cat_id
    assert cat.code == "cardiovascular"
    assert cat.is_active is True

    create_dto = DiagnosisCategoryCreate(
        code="cardiovascular",
        name="Cardiovascular System Disorders",
        is_active=True,
    )
    assert create_dto.code == "cardiovascular"

    read_dto = DiagnosisCategoryRead(
        id=cat_id,
        code="cardiovascular",
        name="Cardiovascular System Disorders",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert read_dto.id == cat_id


@pytest.mark.parametrize(
    "diagnosis_type, clinical_status, is_chronic",
    [
        ("primary", "active", True),
        ("secondary", "resolved", False),
        ("admitting", "active", False),
        ("discharge", "resolved", True),
    ],
)
def test_diagnosis_model_and_supported_types(diagnosis_type: str, clinical_status: str, is_chronic: bool):
    """Verify Diagnosis ORM model supports Primary, Secondary, Chronic, and Resolved diagnoses."""
    diag_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    p_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    diag_date = date(2026, 7, 10)

    diagnosis = Diagnosis(
        id=diag_id,
        encounter_id=enc_id,
        patient_id=p_id,
        doctor_id=doc_id,
        icd10_code="I10",
        icd10_description="Essential (primary) hypertension",
        snomed_code="59621000",
        diagnosis_type=diagnosis_type,
        severity="moderate",
        clinical_status=clinical_status,
        is_chronic=is_chronic,
        diagnosis_date=diag_date,
        notes="Patient started on Lisinopril 10mg daily",
    )

    assert diagnosis.id == diag_id
    assert diagnosis.encounter_id == enc_id
    assert diagnosis.patient_id == p_id
    assert diagnosis.doctor_id == doc_id
    assert diagnosis.icd10_code == "I10"
    assert diagnosis.diagnosis_type == diagnosis_type
    assert diagnosis.clinical_status == clinical_status
    assert diagnosis.is_chronic is is_chronic
    assert diagnosis.diagnosis_date == diag_date


def test_problem_list_model_and_schemas():
    """Verify ProblemList ORM model and Pydantic DTO schemas."""
    prob_id = uuid.uuid4()
    p_id = uuid.uuid4()
    onset = date(2024, 1, 15)
    resolved = date(2026, 6, 30)

    problem = ProblemList(
        id=prob_id,
        patient_id=p_id,
        problem_name="Type 2 Diabetes Mellitus",
        icd10_code="E11.9",
        snomed_code="44054006",
        status="resolved",
        is_chronic=True,
        onset_date=onset,
        resolved_date=resolved,
        notes="HbA1c normalized under 5.7%",
    )

    assert problem.id == prob_id
    assert problem.patient_id == p_id
    assert problem.problem_name == "Type 2 Diabetes Mellitus"
    assert problem.status == "resolved"
    assert problem.is_chronic is True
    assert problem.resolved_date == resolved

    # Schema checks
    prob_create = ProblemListCreate(
        patient_id=p_id,
        problem_name="Type 2 Diabetes Mellitus",
        icd10_code="E11.9",
        status="active",
        is_chronic=True,
    )
    assert prob_create.is_chronic is True

    prob_read = ProblemListRead(
        id=prob_id,
        patient_id=p_id,
        problem_name="Type 2 Diabetes Mellitus",
        icd10_code="E11.9",
        status="resolved",
        is_chronic=True,
        onset_date=onset,
        resolved_date=resolved,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert prob_read.status == "resolved"


def test_diagnosis_history_model_and_schemas():
    """Verify DiagnosisHistory audit trail model and Pydantic DTO schemas."""
    hist_id = uuid.uuid4()
    diag_id = uuid.uuid4()
    user_id = uuid.uuid4()

    history = DiagnosisHistory(
        id=hist_id,
        diagnosis_id=diag_id,
        changed_by=user_id,
        previous_status="active",
        new_status="resolved",
        previous_diagnosis_type="primary",
        new_diagnosis_type="secondary",
        change_reason="Condition successfully treated and resolved",
    )

    assert history.id == hist_id
    assert history.diagnosis_id == diag_id
    assert history.changed_by == user_id
    assert history.previous_status == "active"
    assert history.new_status == "resolved"
    assert history.change_reason == "Condition successfully treated and resolved"

    # Schema check
    hist_create = DiagnosisHistoryCreate(
        diagnosis_id=diag_id,
        changed_by=user_id,
        previous_status="active",
        new_status="resolved",
    )
    assert hist_create.new_status == "resolved"

    hist_read = DiagnosisHistoryRead(
        id=hist_id,
        diagnosis_id=diag_id,
        changed_by=user_id,
        previous_status="active",
        new_status="resolved",
        changed_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert hist_read.id == hist_id
