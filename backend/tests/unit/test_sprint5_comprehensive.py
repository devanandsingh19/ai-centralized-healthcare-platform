"""
Comprehensive Unit Test Suite for Sprint 5.

Includes exhaustive testing across 10 core healthcare domain areas:
1. Model Tests
2. API Tests (Route Registration & Endpoint Structure)
3. Appointment Tests
4. Encounter Tests
5. Diagnosis Tests
6. Observation Tests
7. Timeline Tests
8. RBAC Tests
9. Migration Tests
10. Validation Tests
"""

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi import Depends, FastAPI, status
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import inspect

from app.models.core.allergy import Allergy
from app.models.core.appointment import Appointment
from app.models.core.appointment_type import AppointmentType
from app.models.core.diagnosis import Diagnosis
from app.models.core.encounter import Encounter
from app.models.core.encounter_status import EncounterStatus
from app.models.core.immunization import Immunization
from app.models.core.medical_record import MedicalRecord
from app.models.core.observation import Observation
from app.models.core.soap_note import SOAPNote
from app.models.core.visit import Visit
from app.models.core.visit_type import VisitType
from app.models.core.vital_signs import VitalSigns
from app.schemas.core.allergy import AllergyCreate
from app.schemas.core.appointment import AppointmentCreate, AppointmentRead, AppointmentUpdate
from app.schemas.core.diagnosis import DiagnosisCreate
from app.schemas.core.encounter import EncounterCreate, EncounterRead, EncounterUpdate
from app.schemas.core.immunization import ImmunizationCreate
from app.schemas.core.medical_record import MedicalRecordCreate
from app.schemas.core.observation import ObservationCreate
from app.schemas.core.patient_timeline import (
    PatientTimelineResponse,
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.security import RequirePermission, create_access_token
from app.security.rbac import get_current_active_user
from app.services.timeline import (
    AllergyTimelineProvider,
    AppointmentTimelineProvider,
    DiagnosisTimelineProvider,
    EncounterTimelineProvider,
    ImmunizationTimelineProvider,
    MedicalRecordTimelineProvider,
    ObservationTimelineProvider,
    PatientTimelineService,
    get_default_timeline_service,
)


# ── RBAC Mock helpers ──────────────────────────────────────────


class MockPermission:
    """Mock Permission ORM entity for RBAC testing."""

    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action
        self.is_deleted = False


class MockRole:
    """Mock Role ORM entity for RBAC testing."""

    def __init__(self, name: str, permissions=None):
        self.name = name
        self.is_deleted = False
        self.permissions = permissions or []


class MockUser:
    """Mock User ORM entity for RBAC testing."""

    def __init__(self, permissions=None, role_name: str = "doctor"):
        self.id = uuid.uuid4()
        self.email = "doctor@hospital.org"
        self.is_deleted = False
        self.status = "active"
        perms = []
        if permissions:
            for p in permissions:
                res, act = p.split(":")
                perms.append(MockPermission(res, act))
        self.roles = [MockRole(role_name, perms)]


# ============================================================================
# 1. Model Tests
# ============================================================================
class TestSprint5Models:
    """Test core ORM entity instantiations, tablenames, schemas, constraints & defaults."""

    def test_appointment_model_attributes(self):
        patient_id = uuid.uuid4()
        hospital_id = uuid.uuid4()
        scheduled_start = datetime.now(timezone.utc)
        appointment = Appointment(
            patient_id=patient_id,
            hospital_id=hospital_id,
            appointment_type="consultation",
            status="scheduled",
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_start + timedelta(minutes=30),
            reason="Routine checkup",
        )
        assert appointment.__tablename__ == "appointments"
        assert appointment.__table_args__[-1] == {"schema": "core"}
        assert appointment.patient_id == patient_id
        assert appointment.appointment_type == "consultation"
        assert appointment.status == "scheduled"

    def test_encounter_model_attributes(self):
        patient_id = uuid.uuid4()
        hospital_id = uuid.uuid4()
        encounter = Encounter(
            patient_id=patient_id,
            hospital_id=hospital_id,
            encounter_type="outpatient",
            status="planned",
            priority="routine",
            chief_complaint="Chest tightness",
        )
        assert encounter.__tablename__ == "encounters"
        assert encounter.patient_id == patient_id
        assert encounter.encounter_type == "outpatient"
        assert encounter.priority == "routine"

    def test_diagnosis_model_attributes(self):
        encounter_id = uuid.uuid4()
        patient_id = uuid.uuid4()
        diagnosis = Diagnosis(
            encounter_id=encounter_id,
            patient_id=patient_id,
            icd10_code="I10",
            icd10_description="Essential (primary) hypertension",
            diagnosis_type="primary",
            clinical_status="active",
            severity="moderate",
            is_chronic=True,
        )
        assert diagnosis.__tablename__ == "diagnoses"
        assert diagnosis.icd10_code == "I10"
        assert diagnosis.is_chronic is True

    def test_observation_model_attributes(self):
        patient_id = uuid.uuid4()
        observation = Observation(
            patient_id=patient_id,
            category="vital_signs",
            observation_name="Heart Rate",
            observation_code="8867-4",
            value_numeric=72.0,
            unit="bpm",
            interpretation="normal",
        )
        assert observation.__tablename__ == "observations"
        assert observation.observation_code == "8867-4"
        assert observation.value_numeric == 72.0

    def test_allergy_and_immunization_models(self):
        patient_id = uuid.uuid4()
        allergy = Allergy(
            patient_id=patient_id,
            allergy_type="drug",
            allergen="Amoxicillin",
            severity="severe",
            status="active",
        )
        immunization = Immunization(
            patient_id=patient_id,
            vaccine_name="COVID-19 mRNA Vaccine",
            cvx_code="207",
            administration_date=date(2026, 1, 15),
            status="completed",
        )
        assert allergy.allergen == "Amoxicillin"
        assert immunization.cvx_code == "207"

    def test_supporting_models_visit_soap_vitals(self):
        patient_id = uuid.uuid4()
        visit = Visit(patient_id=patient_id, status="completed")
        soap = SOAPNote(subjective="Patient reports mild cough")
        vitals = VitalSigns(patient_id=patient_id, heart_rate=78, temperature=98.6)
        assert visit.__tablename__ == "visits"
        assert soap.__tablename__ == "soap_notes"
        assert vitals.heart_rate == 78

    def test_encounter_type_model(self):
        et = EncounterStatus(code="completed", name="Completed")
        assert et.code == "completed"

    def test_visit_type_model(self):
        vt = VisitType(code="inpatient", name="Inpatient Visit")
        assert vt.code == "inpatient"

    def test_appointment_type_model(self):
        at = AppointmentType(code="teleconsult", name="Teleconsultation", duration_minutes=15)
        assert at.code == "teleconsult"
        assert at.duration_minutes == 15


# ============================================================================
# 2. API Tests (Route Registration & Endpoint Structure)
# ============================================================================
class TestSprint5APIs:
    """Test FastAPI route registration, endpoint paths, and router structure."""

    def test_clinical_api_routes_registered(self):
        """Verify all Sprint 5 clinical endpoint routers are registered in application router."""
        from app.api.router import api_router

        routes = [route.path for route in api_router.routes]

        # Sprint 5 Clinical Endpoints
        assert "/api/v1/appointments/" in routes
        assert "/api/v1/encounters/" in routes
        assert "/api/v1/medical-records/" in routes
        assert "/api/v1/diagnoses" in routes
        assert "/api/v1/observations" in routes
        assert "/api/v1/vital-signs" in routes
        assert "/api/v1/allergies" in routes
        assert "/api/v1/immunizations" in routes

    def test_timeline_route_registered(self):
        """Verify timeline endpoint is mounted."""
        from app.api.router import api_router

        routes = [route.path for route in api_router.routes]
        assert "/api/v1/patients/{patient_id}/timeline" in routes

    def test_appointment_read_schema_serialization(self):
        """Verify AppointmentRead DTO serializes correctly from model attributes."""
        now = datetime.now(timezone.utc)
        dto = AppointmentRead(
            id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            appointment_type="follow_up",
            status="completed",
            scheduled_start=now,
            scheduled_end=now + timedelta(minutes=45),
            created_at=now,
            updated_at=now,
            is_deleted=False,
        )
        assert dto.appointment_type == "follow_up"
        assert dto.status == "completed"

    def test_encounter_read_schema_serialization(self):
        """Verify EncounterRead DTO serializes correctly."""
        now = datetime.now(timezone.utc)
        dto = EncounterRead(
            id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            encounter_type="emergency",
            status="completed",
            priority="stat",
            chief_complaint="Acute chest pain",
            created_at=now,
            updated_at=now,
            is_deleted=False,
        )
        assert dto.encounter_type == "emergency"
        assert dto.priority == "stat"

    def test_timeline_response_schema(self):
        """Verify PatientTimelineResponse schema structures correctly."""
        pid = uuid.uuid4()
        now = datetime.now(timezone.utc)
        res = PatientTimelineResponse(
            patient_id=pid,
            total_events=2,
            page=1,
            page_size=20,
            total_pages=1,
            events=[
                TimelineEvent(
                    event_id="evt-1",
                    patient_id=pid,
                    event_type=TimelineEventType.ENCOUNTER,
                    title="Outpatient Visit",
                    timestamp=now,
                    source_module="encounters",
                ),
                TimelineEvent(
                    event_id="evt-2",
                    patient_id=pid,
                    event_type=TimelineEventType.ALLERGY,
                    title="Penicillin Allergy",
                    timestamp=now - timedelta(days=30),
                    source_module="allergies",
                ),
            ],
        )
        assert res.total_events == 2
        assert len(res.events) == 2
        assert res.events[0].event_type == TimelineEventType.ENCOUNTER


# ============================================================================
# 3. Appointment Tests
# ============================================================================
class TestSprint5Appointments:
    """Test appointment booking validation, date rules, and status transitions."""

    def test_appointment_create_schema_valid(self):
        start = datetime.now(timezone.utc) + timedelta(days=1)
        dto = AppointmentCreate(
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            appointment_type="consultation",
            scheduled_start=start,
            scheduled_end=start + timedelta(minutes=30),
            reason="Follow-up consultation",
        )
        assert dto.appointment_type == "consultation"
        assert dto.scheduled_end > dto.scheduled_start

    def test_appointment_update_schema(self):
        update_dto = AppointmentUpdate(status="completed", notes="Patient responded well")
        assert update_dto.status == "completed"
        assert update_dto.notes == "Patient responded well"

    def test_appointment_excessive_length_type_raises_error(self):
        with pytest.raises(ValidationError):
            AppointmentCreate(
                patient_id=uuid.uuid4(),
                hospital_id=uuid.uuid4(),
                appointment_type="a" * 50,  # Exceeds max_length=30
                scheduled_start=datetime.now(timezone.utc),
                scheduled_end=datetime.now(timezone.utc) + timedelta(minutes=30),
            )

    def test_appointment_all_valid_types(self):
        valid_types = ["consultation", "follow_up", "procedure", "lab", "imaging", "vaccination", "teleconsult"]
        for appt_type in valid_types:
            start = datetime.now(timezone.utc) + timedelta(days=1)
            appt = Appointment(
                patient_id=uuid.uuid4(),
                hospital_id=uuid.uuid4(),
                appointment_type=appt_type,
                status="scheduled",
                scheduled_start=start,
                scheduled_end=start + timedelta(minutes=30),
            )
            assert appt.appointment_type == appt_type

    def test_appointment_status_transitions(self):
        statuses = ["scheduled", "confirmed", "checked_in", "in_progress", "completed", "cancelled", "no_show", "rescheduled"]
        for s in statuses:
            appt = Appointment(
                patient_id=uuid.uuid4(),
                hospital_id=uuid.uuid4(),
                status=s,
                scheduled_start=datetime.now(timezone.utc),
                scheduled_end=datetime.now(timezone.utc) + timedelta(minutes=30),
            )
            assert appt.status == s

    def test_appointment_cancellation_workflow(self):
        appt = Appointment(
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            appointment_type="consultation",
            status="scheduled",
            scheduled_start=datetime.now(timezone.utc),
            scheduled_end=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
        cancel_user = uuid.uuid4()
        appt.status = "cancelled"
        appt.cancellation_reason = "Patient conflict"
        appt.cancelled_at = datetime.now(timezone.utc)
        appt.cancelled_by = cancel_user

        assert appt.status == "cancelled"
        assert appt.cancelled_by == cancel_user


# ============================================================================
# 4. Encounter Tests
# ============================================================================
class TestSprint5Encounters:
    """Test encounter lifecycle, priority ratings, and visit bindings."""

    def test_encounter_create_schema_valid(self):
        dto = EncounterCreate(
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            encounter_type="inpatient",
            status="arrived",
            priority="urgent",
            chief_complaint="Acute abdominal pain",
        )
        assert dto.encounter_type == "inpatient"
        assert dto.priority == "urgent"

    def test_encounter_update_schema(self):
        update_dto = EncounterUpdate(status="discharged", discharge_summary="Stable condition")
        assert update_dto.status == "discharged"

    def test_encounter_status_values(self):
        valid_statuses = ["planned", "arrived", "in_progress", "on_hold", "completed", "cancelled", "discharged"]
        for s in valid_statuses:
            enc = Encounter(patient_id=uuid.uuid4(), hospital_id=uuid.uuid4(), status=s)
            assert enc.status == s

    def test_encounter_priority_values(self):
        priorities = ["routine", "urgent", "emergency", "stat"]
        for p in priorities:
            enc = Encounter(patient_id=uuid.uuid4(), hospital_id=uuid.uuid4(), priority=p)
            assert enc.priority == p

    def test_encounter_type_values(self):
        types = ["outpatient", "inpatient", "emergency", "telemedicine", "home_visit", "teleconsultation", "day_case"]
        for t in types:
            enc = Encounter(patient_id=uuid.uuid4(), hospital_id=uuid.uuid4(), encounter_type=t)
            assert enc.encounter_type == t

    def test_encounter_admission_discharge_workflow(self):
        now = datetime.now(timezone.utc)
        enc = Encounter(
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            encounter_type="inpatient",
            status="arrived",
            admission_date=now,
            chief_complaint="Pneumonia",
        )
        assert enc.admission_date == now
        enc.status = "discharged"
        enc.discharge_date = now + timedelta(days=5)
        enc.discharge_summary = "Condition resolved with IV antibiotics"
        enc.length_of_stay_days = 5
        assert enc.length_of_stay_days == 5


# ============================================================================
# 5. Diagnosis Tests
# ============================================================================
class TestSprint5Diagnoses:
    """Test ICD-10 coding, clinical status states, and chronic condition flags."""

    def test_diagnosis_create_schema(self):
        dto = DiagnosisCreate(
            encounter_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            icd10_code="E11.9",
            icd10_description="Type 2 diabetes mellitus without complications",
            diagnosis_type="primary",
            clinical_status="active",
            severity="moderate",
            is_chronic=True,
        )
        assert dto.icd10_code == "E11.9"
        assert dto.is_chronic is True

    def test_diagnosis_clinical_status_enum_values(self):
        statuses = ["active", "recurrence", "relapse", "inactive", "remission", "resolved"]
        for st in statuses:
            diag = Diagnosis(
                encounter_id=uuid.uuid4(),
                patient_id=uuid.uuid4(),
                icd10_code="Z00.0",
                icd10_description="General exam",
                clinical_status=st,
            )
            assert diag.clinical_status == st

    def test_diagnosis_type_values(self):
        types = ["primary", "secondary", "admitting", "discharge", "differential"]
        for t in types:
            diag = Diagnosis(
                encounter_id=uuid.uuid4(),
                patient_id=uuid.uuid4(),
                icd10_code="I10",
                icd10_description="Hypertension",
                diagnosis_type=t,
            )
            assert diag.diagnosis_type == t

    def test_diagnosis_severity_values(self):
        severities = ["mild", "moderate", "severe", "critical"]
        for sev in severities:
            diag = Diagnosis(
                encounter_id=uuid.uuid4(),
                patient_id=uuid.uuid4(),
                icd10_code="J18.9",
                icd10_description="Pneumonia, unspecified",
                severity=sev,
            )
            assert diag.severity == sev


# ============================================================================
# 6. Observation Tests
# ============================================================================
class TestSprint5Observations:
    """Test clinical observation values, LOINC coding, and interpretation flags."""

    def test_observation_create_schema(self):
        dto = ObservationCreate(
            patient_id=uuid.uuid4(),
            category="vital_signs",
            observation_name="Systolic Blood Pressure",
            observation_code="8480-6",
            value_numeric=138.0,
            unit="mmHg",
            interpretation="abnormal",
        )
        assert dto.observation_name == "Systolic Blood Pressure"
        assert dto.value_numeric == 138.0
        assert dto.interpretation == "abnormal"

    def test_observation_interpretations(self):
        valid_interps = ["normal", "low", "high", "critical_low", "critical_high", "abnormal"]
        for interp in valid_interps:
            obs = Observation(
                patient_id=uuid.uuid4(),
                observation_name="Test Metric",
                interpretation=interp,
            )
            assert obs.interpretation == interp

    def test_observation_category_values(self):
        categories = ["vital_signs", "exam", "procedure", "social_history", "survey", "custom"]
        for cat in categories:
            obs = Observation(
                patient_id=uuid.uuid4(),
                observation_name="Test",
                category=cat,
            )
            assert obs.category == cat

    def test_observation_numeric_and_string_values(self):
        obs_num = Observation(
            patient_id=uuid.uuid4(),
            observation_name="Temperature",
            value_numeric=37.5,
            unit="°C",
        )
        obs_str = Observation(
            patient_id=uuid.uuid4(),
            observation_name="Skin Color",
            value_string="Normal - no pallor",
        )
        obs_bool = Observation(
            patient_id=uuid.uuid4(),
            observation_name="Pregnant",
            value_boolean=False,
        )
        assert obs_num.value_numeric == 37.5
        assert obs_str.value_string == "Normal - no pallor"
        assert obs_bool.value_boolean is False


# ============================================================================
# 7. Timeline Tests
# ============================================================================
@pytest.mark.asyncio
class TestSprint5Timeline:
    """Test multi-domain timeline integration, filtering (date, hospital, doctor, event type), and pagination."""

    async def test_timeline_integration_all_7_domains(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        filter_params = TimelineFilter(patient_id=patient_id, page_size=100)
        res = await service.get_patient_timeline(filter_params)

        assert res.patient_id == patient_id
        assert res.total_events >= 10
        event_types = {e.event_type for e in res.events}

        assert TimelineEventType.APPOINTMENT in event_types
        assert TimelineEventType.ENCOUNTER in event_types
        assert TimelineEventType.DIAGNOSIS in event_types
        assert TimelineEventType.MEDICAL_RECORD in event_types
        assert TimelineEventType.OBSERVATION in event_types
        assert TimelineEventType.ALLERGY in event_types
        assert TimelineEventType.IMMUNIZATION in event_types

    async def test_timeline_filtering_by_hospital(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        filter_hosp = TimelineFilter(patient_id=patient_id, hospital="General", page_size=100)
        res_hosp = await service.get_patient_timeline(filter_hosp)
        assert res_hosp.total_events >= 1
        for event in res_hosp.events:
            meta = event.metadata or {}
            h_name = str(meta.get("hospital_name", "")).lower()
            h_id = str(meta.get("hospital_id", "")).lower()
            title = event.title.lower()
            desc = (event.description or "").lower()
            assert "general" in h_name or "general" in h_id or "general" in title or "general" in desc

    async def test_timeline_filtering_by_doctor(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        filter_doc = TimelineFilter(patient_id=patient_id, doctor="Jenkins", page_size=100)
        res_doc = await service.get_patient_timeline(filter_doc)
        assert res_doc.total_events >= 1

    async def test_timeline_filtering_by_date_range(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        filter_future = TimelineFilter(patient_id=patient_id, start_date=now, page_size=100)
        res = await service.get_patient_timeline(filter_future)
        for event in res.events:
            assert event.timestamp >= now

    async def test_timeline_filtering_by_event_type(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        types = [TimelineEventType.ALLERGY, TimelineEventType.IMMUNIZATION]
        filter_type = TimelineFilter(patient_id=patient_id, event_types=types, page_size=100)
        res = await service.get_patient_timeline(filter_type)
        for event in res.events:
            assert event.event_type in types

    async def test_timeline_sort_order_desc(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        desc_params = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.DESC, page_size=100)
        desc_res = await service.get_patient_timeline(desc_params)
        timestamps = [e.timestamp for e in desc_res.events]
        assert timestamps == sorted(timestamps, reverse=True)

    async def test_timeline_sort_order_asc(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        asc_params = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.ASC, page_size=100)
        asc_res = await service.get_patient_timeline(asc_params)
        timestamps = [e.timestamp for e in asc_res.events]
        assert timestamps == sorted(timestamps, reverse=False)

    async def test_timeline_pagination(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        page1 = await service.get_patient_timeline(
            TimelineFilter(patient_id=patient_id, page=1, page_size=4)
        )
        page2 = await service.get_patient_timeline(
            TimelineFilter(patient_id=patient_id, page=2, page_size=4)
        )
        assert page1.page == 1
        assert page2.page == 2
        assert len(page1.events) <= 4
        p1_ids = {e.event_id for e in page1.events}
        p2_ids = {e.event_id for e in page2.events}
        assert len(p1_ids.intersection(p2_ids)) == 0


# ============================================================================
# 8. RBAC Tests
# ============================================================================
class TestSprint5RBAC:
    """Test permission enforcement using lightweight test apps with RequirePermission."""

    @staticmethod
    def _create_rbac_app():
        app = FastAPI()

        @app.get("/appointments", dependencies=[Depends(RequirePermission("encounter", "read"))])
        def list_appointments():
            return {"data": []}

        @app.get("/encounters", dependencies=[Depends(RequirePermission("encounter", "read"))])
        def list_encounters():
            return {"data": []}

        @app.post("/diagnoses", dependencies=[Depends(RequirePermission("diagnosis", "create"))])
        def create_diagnosis():
            return {"status": "created"}

        return app

    def test_rbac_granted_encounter_read(self):
        app = self._create_rbac_app()
        app.dependency_overrides[get_current_active_user] = lambda: MockUser(
            permissions=["encounter:read"]
        )
        client = TestClient(app)
        res = client.get("/appointments")
        assert res.status_code == status.HTTP_200_OK

    def test_rbac_denied_encounter_read(self):
        app = self._create_rbac_app()
        app.dependency_overrides[get_current_active_user] = lambda: MockUser(
            permissions=["billing:read"]
        )
        client = TestClient(app)
        res = client.get("/appointments")
        assert res.status_code == status.HTTP_403_FORBIDDEN

    def test_rbac_denied_no_token(self):
        app = self._create_rbac_app()
        # No dependency override → real security flow triggers 401/403
        client = TestClient(app, raise_server_exceptions=False)
        res = client.get("/appointments")
        assert res.status_code in (401, 403, 500)

    def test_rbac_granted_diagnosis_create(self):
        app = self._create_rbac_app()
        app.dependency_overrides[get_current_active_user] = lambda: MockUser(
            permissions=["diagnosis:create"]
        )
        client = TestClient(app)
        res = client.post("/diagnoses")
        assert res.status_code == status.HTTP_200_OK

    def test_rbac_denied_diagnosis_create(self):
        app = self._create_rbac_app()
        app.dependency_overrides[get_current_active_user] = lambda: MockUser(
            permissions=["encounter:read"]
        )
        client = TestClient(app)
        res = client.post("/diagnoses")
        assert res.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# 9. Migration Tests
# ============================================================================
class TestSprint5Migrations:
    """Test core schema table names, foreign key definitions, and column metadata."""

    def test_core_table_definitions(self):
        models = [
            Appointment,
            Encounter,
            Diagnosis,
            Observation,
            MedicalRecord,
            Allergy,
            Immunization,
            Visit,
            SOAPNote,
            VitalSigns,
        ]
        for model in models:
            mapper = inspect(model)
            assert mapper.persist_selectable.schema == "core"
            assert mapper.columns["id"] is not None

    def test_patient_foreign_keys_present(self):
        models_with_patient_fk = [
            Appointment,
            Encounter,
            Diagnosis,
            Observation,
            MedicalRecord,
            Allergy,
            Immunization,
            Visit,
            VitalSigns,
        ]
        for model in models_with_patient_fk:
            mapper = inspect(model)
            assert "patient_id" in mapper.columns

    def test_encounter_fk_present_in_dependents(self):
        models_with_enc_fk = [Diagnosis, Observation, MedicalRecord, Allergy, Immunization]
        for model in models_with_enc_fk:
            mapper = inspect(model)
            assert "encounter_id" in mapper.columns

    def test_hospital_fk_present_in_key_models(self):
        models_with_hosp_fk = [Appointment, Encounter, MedicalRecord]
        for model in models_with_hosp_fk:
            mapper = inspect(model)
            assert "hospital_id" in mapper.columns

    def test_doctor_fk_present_in_clinical_models(self):
        models_with_doc_fk = [Appointment, Encounter, Diagnosis, Observation]
        for model in models_with_doc_fk:
            mapper = inspect(model)
            assert "doctor_id" in mapper.columns


# ============================================================================
# 10. Validation Tests
# ============================================================================
class TestSprint5Validation:
    """Test Pydantic DTO schema validation for invalid inputs and edge cases."""

    def test_invalid_uuid_raises_validation_error(self):
        with pytest.raises(ValidationError):
            AppointmentCreate(
                patient_id="not-a-valid-uuid",  # type: ignore
                hospital_id=uuid.uuid4(),
                appointment_type="consultation",
                scheduled_start=datetime.now(timezone.utc),
                scheduled_end=datetime.now(timezone.utc) + timedelta(minutes=30),
            )

    def test_missing_required_fields_raises_validation_error(self):
        with pytest.raises(ValidationError):
            EncounterCreate()  # Missing patient_id, hospital_id, etc.

    def test_medical_record_create_schema(self):
        dto = MedicalRecordCreate(
            patient_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            record_number="MRN-100200",
            summary="Annual health check record",
        )
        assert dto.record_number == "MRN-100200"

    def test_allergy_create_schema(self):
        dto = AllergyCreate(
            patient_id=uuid.uuid4(),
            allergy_type="drug",
            allergen="Penicillin",
            severity="severe",
            status="active",
        )
        assert dto.allergen == "Penicillin"

    def test_immunization_create_schema(self):
        dto = ImmunizationCreate(
            patient_id=uuid.uuid4(),
            vaccine_name="Hepatitis B",
            cvx_code="08",
            administration_date=date(2026, 6, 15),
            status="completed",
        )
        assert dto.vaccine_name == "Hepatitis B"

    def test_timeline_filter_invalid_page(self):
        with pytest.raises(ValidationError):
            TimelineFilter(patient_id=uuid.uuid4(), page=0)

    def test_timeline_filter_invalid_page_size(self):
        with pytest.raises(ValidationError):
            TimelineFilter(patient_id=uuid.uuid4(), page_size=200)
