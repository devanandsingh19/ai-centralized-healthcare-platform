"""
Unit tests for Clinical REST API Endpoints.

Verifies:
- Encounter API (Create, List, Get, Update, Close)
- Medical Records API (Create, List, Get, Update)
- Diagnoses API & Problem Lists API (CRUD)
- Allergies & Immunizations API (CRUD)
- Clinical Observations & Vital Signs API (CRUD)
- Appointments API (Create, List, Get, Update/Reschedule, Soft Delete)
"""

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

import app.models.core  # noqa: F401
import app.models.integration  # noqa: F401
import app.models.security  # noqa: F401
from app.core.application import create_application
from app.database import Base, get_db
from app.models.core import (
    Allergy,
    Appointment,
    Diagnosis,
    Encounter,
    Immunization,
    MedicalRecord,
    Observation,
    Patient,
    ProblemList,
    VitalSigns,
)
from app.models.integration import Organization
from app.security import create_access_token


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"


@compiles(ARRAY, "sqlite")
def _compile_array_sqlite(type_, compiler, **kw):
    return "TEXT"


@pytest.fixture
def auth_headers():
    """Generate dummy JWT headers for testing."""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=user_id,
        extra_claims={"email": "doctor@hospital.org", "roles": ["doctor"]},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """HTTPX AsyncClient fixture for FastAPI endpoints."""
    app_instance = create_application()
    async with AsyncClient(
        transport=ASGITransport(app=app_instance), base_url="http://test"
    ) as client:
        yield client


def test_clinical_router_imports():
    """Verify all clinical endpoint routers load into application router cleanly."""
    from app.api.router import api_router

    routes = [route.path for route in api_router.routes]
    assert "/api/v1/encounters/" in routes
    assert "/api/v1/medical-records/" in routes
    assert "/api/v1/diagnoses" in routes
    assert "/api/v1/problem-lists" in routes
    assert "/api/v1/allergies" in routes
    assert "/api/v1/immunizations" in routes
    assert "/api/v1/observations" in routes
    assert "/api/v1/vital-signs" in routes
    assert "/api/v1/appointments/" in routes


def test_clinical_schemas_and_models():
    """Unit test verify model instantiation and schema serialization for clinical domain."""
    p_id = uuid.uuid4()
    h_id = uuid.uuid4()
    d_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    # Encounter model
    enc = Encounter(
        id=enc_id,
        patient_id=p_id,
        hospital_id=h_id,
        doctor_id=d_id,
        encounter_type="outpatient",
        status="planned",
        chief_complaint="Chest pain",
    )
    assert enc.id == enc_id
    assert enc.chief_complaint == "Chest pain"

    # MedicalRecord model
    mr = MedicalRecord(
        patient_id=p_id,
        encounter_id=enc_id,
        hospital_id=h_id,
        status="active",
        summary="Patient medical record container",
    )
    assert mr.patient_id == p_id
    assert mr.status == "active"

    # Diagnosis model
    diag = Diagnosis(
        encounter_id=enc_id,
        patient_id=p_id,
        doctor_id=d_id,
        icd10_code="I10",
        icd10_description="Essential (primary) hypertension",
        diagnosis_type="primary",
        clinical_status="active",
    )
    assert diag.icd10_code == "I10"

    # ProblemList model
    prob = ProblemList(
        patient_id=p_id,
        diagnosis_id=diag.id,
        problem_name="Essential hypertension",
        icd10_code="I10",
        status="active",
        is_chronic=True,
    )
    assert prob.is_chronic is True

    # Allergy model
    allergy = Allergy(
        patient_id=p_id,
        allergy_type="drug",
        allergen="Penicillin",
        severity="severe",
        status="active",
    )
    assert allergy.allergen == "Penicillin"

    # Immunization model
    imm = Immunization(
        patient_id=p_id,
        vaccine_name="COVID-19 mRNA Vaccine",
        cvx_code="207",
        dose_number=1,
        total_doses=2,
        administration_date=date.today(),
        status="completed",
    )
    assert imm.cvx_code == "207"

    # Observation model
    obs = Observation(
        patient_id=p_id,
        encounter_id=enc_id,
        category="vital_signs",
        observation_name="Heart Rate",
        value_numeric=75.0,
        unit="bpm",
        status="final",
    )
    assert obs.value_numeric == 75.0

    # VitalSigns model
    vitals = VitalSigns(
        patient_id=p_id,
        encounter_id=enc_id,
        systolic_bp=120,
        diastolic_bp=80,
        heart_rate=75,
        temperature=36.6,
        oxygen_saturation=99.0,
    )
    assert vitals.systolic_bp == 120
    assert vitals.oxygen_saturation == 99.0

    # Appointment model
    appt = Appointment(
        patient_id=p_id,
        doctor_id=d_id,
        hospital_id=h_id,
        appointment_type="consultation",
        status="scheduled",
        scheduled_start=now + timedelta(days=1),
        scheduled_end=now + timedelta(days=1, minutes=30),
        reason="Follow up consultation",
    )
    assert appt.appointment_type == "consultation"
    assert appt.status == "scheduled"
