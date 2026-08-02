"""
Unit tests for Sprint 5 Encounter and Visit Management domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import datetime, timezone

import pytest

from app.models.core import (
    Encounter,
    EncounterParticipant,
    EncounterStatus,
    Patient,
    Visit,
    VisitType,
)
from app.schemas.core import (
    EncounterCreate,
    EncounterParticipantCreate,
    EncounterParticipantRead,
    EncounterRead,
    EncounterStatusCreate,
    EncounterStatusRead,
    EncounterUpdate,
    VisitCreate,
    VisitRead,
    VisitTypeCreate,
    VisitTypeRead,
    VisitUpdate,
)


def test_visit_type_and_encounter_status_models():
    """Verify VisitType and EncounterStatus ORM models."""
    vt_id = uuid.uuid4()
    visit_type = VisitType(
        id=vt_id,
        code="telemedicine",
        name="Telemedicine Consultation",
        description="Remote video or audio consultation",
        is_active=True,
    )
    assert visit_type.code == "telemedicine"
    assert visit_type.name == "Telemedicine Consultation"
    assert visit_type.is_active is True

    es_id = uuid.uuid4()
    encounter_status = EncounterStatus(
        id=es_id,
        code="in_progress",
        name="In Progress",
        description="Encounter currently underway",
        is_active=True,
    )
    assert encounter_status.code == "in_progress"
    assert encounter_status.name == "In Progress"


def test_visit_model():
    """Verify Visit ORM model attributes and defaults."""
    v_id = uuid.uuid4()
    p_id = uuid.uuid4()
    h_id = uuid.uuid4()
    vt_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    visit = Visit(
        id=v_id,
        patient_id=p_id,
        hospital_id=h_id,
        visit_type_id=vt_id,
        visit_number="VIS-2026-0001",
        start_date=now,
        reason_for_visit="Routine Annual Checkup",
        status="planned",
    )

    assert visit.id == v_id
    assert visit.patient_id == p_id
    assert visit.hospital_id == h_id
    assert visit.visit_type_id == vt_id
    assert visit.visit_number == "VIS-2026-0001"
    assert visit.start_date == now
    assert visit.status == "planned"


@pytest.mark.parametrize(
    "encounter_type",
    ["outpatient", "inpatient", "emergency", "telemedicine", "home_visit"],
)
def test_encounter_model_supported_types(encounter_type: str):
    """Verify Encounter ORM model supports Outpatient, Inpatient, Emergency, Telemedicine, and Home Visit."""
    enc_id = uuid.uuid4()
    p_id = uuid.uuid4()
    h_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    v_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    encounter = Encounter(
        id=enc_id,
        patient_id=p_id,
        hospital_id=h_id,
        doctor_id=doc_id,
        visit_id=v_id,
        encounter_type=encounter_type,
        status="planned",
        priority="urgent",
        admission_date=now,
        chief_complaint="Patient reports shortness of breath and fever",
    )

    assert encounter.id == enc_id
    assert encounter.patient_id == p_id
    assert encounter.hospital_id == h_id
    assert encounter.doctor_id == doc_id
    assert encounter.encounter_type == encounter_type
    assert encounter.status == "planned"
    assert encounter.priority == "urgent"
    assert encounter.chief_complaint == "Patient reports shortness of breath and fever"


def test_encounter_participant_model():
    """Verify EncounterParticipant ORM model attributes."""
    part_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    user_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    participant = EncounterParticipant(
        id=part_id,
        encounter_id=enc_id,
        user_id=user_id,
        participant_type="primary_provider",
        status="active",
        start_time=now,
        notes="Lead attending physician during consultation",
    )

    assert participant.id == part_id
    assert participant.encounter_id == enc_id
    assert participant.user_id == user_id
    assert participant.participant_type == "primary_provider"
    assert participant.status == "active"


def test_encounter_and_visit_pydantic_schemas():
    """Verify Pydantic Create and Read schemas for Visit and Encounter."""
    p_id = uuid.uuid4()
    h_id = uuid.uuid4()
    vt_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    # Visit schemas
    visit_create = VisitCreate(
        patient_id=p_id,
        hospital_id=h_id,
        visit_type_id=vt_id,
        visit_number="V-101",
        start_date=now,
        reason_for_visit="Consultation",
        status="planned",
    )
    assert visit_create.patient_id == p_id
    assert visit_create.hospital_id == h_id

    visit_read = VisitRead(
        id=uuid.uuid4(),
        patient_id=p_id,
        hospital_id=h_id,
        visit_type_id=vt_id,
        visit_number="V-101",
        start_date=now,
        end_date=None,
        reason_for_visit="Consultation",
        status="planned",
        created_at=now,
        updated_at=now,
        created_by=None,
        updated_by=None,
        is_deleted=False,
    )
    assert visit_read.status == "planned"

    # Encounter schemas
    enc_create = EncounterCreate(
        patient_id=p_id,
        hospital_id=h_id,
        encounter_type="telemedicine",
        status="in_progress",
        priority="routine",
        chief_complaint="Follow-up consultation",
    )
    assert enc_create.encounter_type == "telemedicine"
    assert enc_create.status == "in_progress"

    enc_read = EncounterRead(
        id=uuid.uuid4(),
        patient_id=p_id,
        hospital_id=h_id,
        doctor_id=None,
        department_id=None,
        visit_id=None,
        visit_type_id=None,
        status_id=None,
        encounter_type="home_visit",
        status="completed",
        priority="routine",
        admission_date=now,
        discharge_date=now,
        chief_complaint="Home care evaluation",
        discharge_summary="Patient stable",
        discharge_disposition="Discharged home",
        length_of_stay_days=0,
        source_system_id="EXT-8891",
        source_hospital_id=None,
        created_at=now,
        updated_at=now,
        created_by=None,
        updated_by=None,
        is_deleted=False,
    )
    assert enc_read.encounter_type == "home_visit"
    assert enc_read.status == "completed"
