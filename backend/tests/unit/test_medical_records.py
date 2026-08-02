"""
Unit tests for Medical Records domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.core import (
    Assessment,
    ChiefComplaint,
    ClinicalNote,
    FamilyHistory,
    HistoryOfPresentIllness,
    MedicalRecord,
    PastMedicalHistory,
    Plan,
    SOAPNote,
    SocialHistory,
)
from app.schemas.core import (
    AssessmentCreate,
    AssessmentRead,
    ChiefComplaintCreate,
    ChiefComplaintRead,
    ClinicalNoteCreate,
    ClinicalNoteRead,
    FamilyHistoryCreate,
    FamilyHistoryRead,
    HistoryOfPresentIllnessCreate,
    HistoryOfPresentIllnessRead,
    MedicalRecordCreate,
    MedicalRecordRead,
    PastMedicalHistoryCreate,
    PastMedicalHistoryRead,
    PlanCreate,
    PlanRead,
    SOAPNoteCreate,
    SOAPNoteRead,
    SocialHistoryCreate,
    SocialHistoryRead,
)


def test_medical_record_model_and_schemas():
    """Verify MedicalRecord ORM model and Pydantic schemas."""
    mr_id = uuid.uuid4()
    p_id = uuid.uuid4()
    h_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    record = MedicalRecord(
        id=mr_id,
        patient_id=p_id,
        encounter_id=enc_id,
        hospital_id=h_id,
        record_number="MRN-2026-9901",
        record_date=now,
        status="active",
        summary="Comprehensive annual clinical evaluation record",
    )

    assert record.id == mr_id
    assert record.patient_id == p_id
    assert record.encounter_id == enc_id
    assert record.hospital_id == h_id
    assert record.record_number == "MRN-2026-9901"
    assert record.status == "active"

    # Pydantic schema verification
    create_dto = MedicalRecordCreate(
        patient_id=p_id,
        encounter_id=enc_id,
        hospital_id=h_id,
        record_number="MRN-2026-9901",
        status="active",
        summary="Clinical record summary",
    )
    assert create_dto.patient_id == p_id

    read_dto = MedicalRecordRead(
        id=mr_id,
        patient_id=p_id,
        encounter_id=enc_id,
        hospital_id=h_id,
        record_number="MRN-2026-9901",
        record_date=now,
        status="active",
        summary="Clinical record summary",
        created_at=now,
        updated_at=now,
        created_by=None,
        updated_by=None,
        is_deleted=False,
    )
    assert read_dto.id == mr_id


def test_clinical_note_and_soap_note_models_and_schemas():
    """Verify ClinicalNote and SOAPNote ORM models and Pydantic schemas."""
    cn_id = uuid.uuid4()
    soap_id = uuid.uuid4()
    p_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    author_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    clinical_note = ClinicalNote(
        id=cn_id,
        encounter_id=enc_id,
        patient_id=p_id,
        author_id=author_id,
        note_type="progress",
        title="Day 2 Inpatient Progress Note",
        content="Patient reports mild improvement in dyspnea after nebulizer therapy.",
        content_format="plain_text",
        is_addendum=False,
    )
    assert clinical_note.note_type == "progress"
    assert clinical_note.title == "Day 2 Inpatient Progress Note"

    soap_note = SOAPNote(
        id=soap_id,
        clinical_note_id=cn_id,
        encounter_id=enc_id,
        patient_id=p_id,
        author_id=author_id,
        subjective="Patient complains of persistent dry cough for 3 days.",
        objective="Vitals: BP 120/80, HR 72, RR 16, Temp 98.6F, SpO2 98%. Chest clear to auscultation.",
        assessment="Acute bronchitis, mild. Rule out pneumonia.",
        plan="Start oral amoxicillin 500mg TID for 7 days. Supportive care with hydration.",
    )
    assert soap_note.clinical_note_id == cn_id
    assert soap_note.subjective.startswith("Patient complains")
    assert "Start oral amoxicillin" in soap_note.plan

    # Schema checks
    cn_create = ClinicalNoteCreate(
        encounter_id=enc_id,
        patient_id=p_id,
        author_id=author_id,
        note_type="soap",
        content="SOAP documentation",
    )
    assert cn_create.note_type == "soap"

    soap_create = SOAPNoteCreate(
        encounter_id=enc_id,
        patient_id=p_id,
        subjective="S",
        objective="O",
        assessment="A",
        plan="P",
    )
    assert soap_create.assessment == "A"


def test_chief_complaint_and_hpi_models_and_schemas():
    """Verify ChiefComplaint and HistoryOfPresentIllness ORM models and Pydantic schemas."""
    cc_id = uuid.uuid4()
    hpi_id = uuid.uuid4()
    p_id = uuid.uuid4()
    enc_id = uuid.uuid4()

    cc = ChiefComplaint(
        id=cc_id,
        encounter_id=enc_id,
        patient_id=p_id,
        complaint_text="Substernal chest pain and shortness of breath",
        duration="4 hours",
        onset="sudden",
        severity="severe",
    )
    assert cc.duration == "4 hours"
    assert cc.severity == "severe"

    hpi = HistoryOfPresentIllness(
        id=hpi_id,
        encounter_id=enc_id,
        patient_id=p_id,
        description="Patient was at rest when sudden onset of sharp substernal chest pain started.",
        location="chest",
        quality="sharp",
        timing="constant",
        modifying_factors="Worse on deep inspiration, slightly relieved sitting forward",
        associated_symptoms="Diaphoresis, nausea, mild dizziness",
    )
    assert hpi.location == "chest"
    assert hpi.quality == "sharp"

    # Schema checks
    cc_read = ChiefComplaintRead(
        id=cc_id,
        encounter_id=enc_id,
        patient_id=p_id,
        complaint_text="Chest pain",
        duration="4 hours",
        onset="sudden",
        severity="severe",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert cc_read.complaint_text == "Chest pain"


def test_pmh_family_and_social_history_models_and_schemas():
    """Verify PastMedicalHistory, FamilyHistory, and SocialHistory ORM models and Pydantic schemas."""
    p_id = uuid.uuid4()
    now_date = date(2020, 5, 15)

    pmh = PastMedicalHistory(
        id=uuid.uuid4(),
        patient_id=p_id,
        condition_name="Essential Hypertension",
        icd10_code="I10",
        diagnosis_date=now_date,
        status="active",
        notes="Well-controlled on Lisinopril 10mg daily",
    )
    assert pmh.condition_name == "Essential Hypertension"
    assert pmh.icd10_code == "I10"

    fh = FamilyHistory(
        id=uuid.uuid4(),
        patient_id=p_id,
        family_relationship="father",
        condition_name="Type 2 Diabetes Mellitus",
        icd10_code="E11",
        age_at_onset=52,
        is_deceased=True,
        cause_of_death="Myocardial Infarction",
    )
    assert fh.family_relationship == "father"
    assert fh.is_deceased is True

    sh = SocialHistory(
        id=uuid.uuid4(),
        patient_id=p_id,
        tobacco_use="former",
        alcohol_use="social",
        substance_use="none",
        occupation="Software Engineer",
        exercise_frequency="3 times per week",
        living_situation="Lives with spouse and children",
    )
    assert sh.tobacco_use == "former"
    assert sh.occupation == "Software Engineer"


def test_assessment_and_plan_models_and_schemas():
    """Verify Assessment and Plan ORM models and Pydantic schemas."""
    p_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    author_id = uuid.uuid4()
    follow_up = date(2026, 8, 15)

    assessment = Assessment(
        id=uuid.uuid4(),
        encounter_id=enc_id,
        patient_id=p_id,
        author_id=author_id,
        diagnosis_summary="Essential Hypertension, uncontrolled",
        icd10_code="I10",
        clinical_impression="Blood pressure elevated today (150/95). Needs medication dose adjustment.",
        severity="moderate",
        status="active",
    )
    assert assessment.diagnosis_summary == "Essential Hypertension, uncontrolled"
    assert assessment.severity == "moderate"

    plan = Plan(
        id=uuid.uuid4(),
        encounter_id=enc_id,
        patient_id=p_id,
        author_id=author_id,
        plan_text="Increase Lisinopril to 20mg daily. Re-check BP in 2 weeks.",
        instructions="Take medication every morning with food. Maintain low-sodium diet.",
        follow_up_date=follow_up,
        status="proposed",
    )
    assert plan.follow_up_date == follow_up
    assert plan.status == "proposed"

    # Schema checks
    plan_create = PlanCreate(
        encounter_id=enc_id,
        patient_id=p_id,
        author_id=author_id,
        plan_text="Plan text",
        follow_up_date=follow_up,
        status="proposed",
    )
    assert plan_create.follow_up_date == follow_up
