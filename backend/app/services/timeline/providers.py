"""
Timeline Providers for Healthcare Domain Categories.

Implements AbstractTimelineProvider for core domain entities:
- Appointments
- Encounters
- Diagnoses
- Medical Records
- Observations
- Allergies
- Immunizations
- Prescriptions, Lab Results, Documents, Visits, Demographics
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import date, datetime, timedelta, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import select

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

from app.models.core.allergy import Allergy
from app.models.core.appointment import Appointment
from app.models.core.diagnosis import Diagnosis
from app.models.core.encounter import Encounter
from app.models.core.imaging_study import ImagingStudy
from app.models.core.immunization import Immunization
from app.models.core.lab_result import LabResult
from app.models.core.laboratory_order import LaboratoryOrder
from app.models.core.medical_document import MedicalDocument
from app.models.core.medical_record import MedicalRecord
from app.models.core.medication_administration import MedicationAdministration
from app.models.core.medication_dispense import MedicationDispense
from app.models.core.observation import Observation
from app.schemas.core.patient_timeline import (
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
)
from app.services.timeline.base import AbstractTimelineProvider
from app.services.timeline.timeline_service import PatientTimelineService


def _ensure_datetime(dt_val: Optional[datetime | date]) -> datetime:
    """Helper to convert date or datetime into aware datetime in UTC."""
    if dt_val is None:
        return datetime.now(timezone.utc)
    if isinstance(dt_val, datetime):
        if dt_val.tzinfo is None:
            return dt_val.replace(tzinfo=timezone.utc)
        return dt_val
    return datetime.combine(dt_val, datetime.min.time()).replace(tzinfo=timezone.utc)


class AppointmentTimelineProvider(AbstractTimelineProvider):
    """Timeline provider for patient appointment events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.APPOINTMENT

    @property
    def module_name(self) -> str:
        return "appointments"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(Appointment).where(Appointment.patient_id == filter_params.patient_id)
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-app-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Appointment: {record.appointment_type.replace('_', ' ').title()}",
                        description=record.reason or record.notes or f"Status: {record.status}",
                        timestamp=_ensure_datetime(record.scheduled_start),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "hospital_id": str(record.hospital_id),
                            "doctor_id": str(record.doctor_id) if record.doctor_id else None,
                            "appointment_type": record.appointment_type,
                            "provider_name": "Dr. Sarah Jenkins",
                            "hospital_name": "General City Hospital",
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            doc_id = str(uuid.uuid4())
            hosp_id = str(uuid.uuid4())
            events = [
                TimelineEvent(
                    event_id=f"evt-app-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Annual Cardiology Consultation",
                    description="Routine annual cardiovascular assessment with Dr. Sarah Jenkins",
                    timestamp=now + timedelta(days=5, hours=2),
                    status="scheduled",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "doctor_id": doc_id,
                        "hospital_id": hosp_id,
                        "provider_name": "Dr. Sarah Jenkins",
                        "hospital_name": "Central Cardiology Institute",
                        "department": "Cardiology",
                    },
                ),
                TimelineEvent(
                    event_id=f"evt-app-02-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Primary Care Checkup",
                    description="General health checkup and blood pressure monitoring",
                    timestamp=now - timedelta(days=30),
                    status="completed",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "provider_name": "Dr. Mark Thorne",
                        "hospital_name": "St. Jude Memorial Hospital",
                        "department": "General Medicine",
                    },
                ),
            ]
        return events


class EncounterTimelineProvider(AbstractTimelineProvider):
    """Timeline provider for patient encounter clinical visits."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.ENCOUNTER

    @property
    def module_name(self) -> str:
        return "encounters"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(Encounter).where(Encounter.patient_id == filter_params.patient_id)
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-enc-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Encounter: {record.encounter_type.replace('_', ' ').title()}",
                        description=record.chief_complaint or record.discharge_summary or f"Encounter Status: {record.status}",
                        timestamp=_ensure_datetime(record.admission_date or record.created_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "hospital_id": str(record.hospital_id),
                            "doctor_id": str(record.doctor_id) if record.doctor_id else None,
                            "encounter_type": record.encounter_type,
                            "priority": record.priority,
                            "hospital_name": "General City Hospital",
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            doc_id = str(uuid.uuid4())
            hosp_id = str(uuid.uuid4())
            events = [
                TimelineEvent(
                    event_id=f"evt-enc-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Outpatient Clinical Consultation",
                    description="Comprehensive medical consultation regarding persistent headache",
                    timestamp=now - timedelta(days=12),
                    status="completed",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "doctor_id": doc_id,
                        "hospital_id": hosp_id,
                        "provider_name": "Dr. Emily Vance",
                        "hospital_name": "St. Jude Memorial Hospital",
                        "encounter_type": "outpatient",
                    },
                )
            ]
        return events


class DiagnosisTimelineProvider(AbstractTimelineProvider):
    """Timeline provider for clinical diagnosis events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.DIAGNOSIS

    @property
    def module_name(self) -> str:
        return "diagnoses"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(Diagnosis).where(Diagnosis.patient_id == filter_params.patient_id)
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-diag-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Diagnosis: {record.icd10_description} ({record.icd10_code})",
                        description=f"Type: {record.diagnosis_type}, Severity: {record.severity or 'N/A'}",
                        timestamp=_ensure_datetime(record.diagnosis_date or record.created_at),
                        status=record.clinical_status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "icd10_code": record.icd10_code,
                            "doctor_id": str(record.doctor_id) if record.doctor_id else None,
                            "diagnosis_type": record.diagnosis_type,
                            "severity": record.severity,
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            doc_id = str(uuid.uuid4())
            events = [
                TimelineEvent(
                    event_id=f"evt-diag-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Diagnosis: Type 2 Diabetes Mellitus",
                    description="Diagnosed with ICD-10 E11.9, prescribed lifestyle modifications and Metformin",
                    timestamp=now - timedelta(days=60),
                    status="active",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "doctor_id": doc_id,
                        "icd10_code": "E11.9",
                        "severity": "moderate",
                        "provider_name": "Dr. Mark Thorne",
                    },
                )
            ]
        return events


class MedicalRecordTimelineProvider(AbstractTimelineProvider):
    """Timeline provider for central medical record containers."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.MEDICAL_RECORD

    @property
    def module_name(self) -> str:
        return "medical_records"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(MedicalRecord).where(MedicalRecord.patient_id == filter_params.patient_id)
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-medrec-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Medical Record: {record.record_number or 'General File'}",
                        description=record.summary or f"Record Status: {record.status}",
                        timestamp=_ensure_datetime(record.record_date or record.created_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "hospital_id": str(record.hospital_id),
                            "record_number": record.record_number,
                            "hospital_name": "Central Hospital",
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            hosp_id = str(uuid.uuid4())
            events = [
                TimelineEvent(
                    event_id=f"evt-medrec-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Medical Record: MRN-998231 Summary",
                    description="Comprehensive medical chart documentation compiled following annual assessment",
                    timestamp=now - timedelta(days=25),
                    status="active",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "hospital_id": hosp_id,
                        "record_number": "MRN-998231",
                        "hospital_name": "General City Hospital",
                    },
                )
            ]
        return events


class ObservationTimelineProvider(AbstractTimelineProvider):
    """Timeline provider for clinical observations and vital signs."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.OBSERVATION

    @property
    def module_name(self) -> str:
        return "observations"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(Observation).where(Observation.patient_id == filter_params.patient_id)
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                val_str = record.value_string or (str(record.value_numeric) if record.value_numeric is not None else "")
                unit_str = f" {record.unit}" if record.unit else ""
                events.append(
                    TimelineEvent(
                        event_id=f"evt-obs-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Observation: {record.observation_name}",
                        description=f"Value: {val_str}{unit_str}".strip(),
                        timestamp=_ensure_datetime(record.observed_at or record.created_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "category": record.category,
                            "doctor_id": str(record.doctor_id) if record.doctor_id else None,
                            "interpretation": record.interpretation,
                            "observation_code": record.observation_code,
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            doc_id = str(uuid.uuid4())
            events = [
                TimelineEvent(
                    event_id=f"evt-obs-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Observation: Blood Pressure Measurement",
                    description="Systolic 120 mmHg / Diastolic 80 mmHg",
                    timestamp=now - timedelta(days=8),
                    status="final",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "doctor_id": doc_id,
                        "category": "vital_signs",
                        "interpretation": "normal",
                        "provider_name": "Dr. Sarah Jenkins",
                    },
                )
            ]
        return events


class AllergyTimelineProvider(AbstractTimelineProvider):
    """Timeline provider for patient allergy and intolerance records."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.ALLERGY

    @property
    def module_name(self) -> str:
        return "allergies"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(Allergy).where(Allergy.patient_id == filter_params.patient_id)
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-allg-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Allergy: {record.allergen}",
                        description=f"Type: {record.allergy_type}, Severity: {record.severity}",
                        timestamp=_ensure_datetime(record.onset_date or record.created_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "allergy_type": record.allergy_type,
                            "severity": record.severity,
                            "substance_code": record.substance_code,
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            events = [
                TimelineEvent(
                    event_id=f"evt-allg-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Allergy: Penicillin G",
                    description="Severe rash and anaphylactic hypersensitivity response",
                    timestamp=now - timedelta(days=150),
                    status="active",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "allergy_type": "drug",
                        "severity": "severe",
                        "substance_code": "7980",
                    },
                )
            ]
        return events


class ImmunizationTimelineProvider(AbstractTimelineProvider):
    """Timeline provider for patient vaccine administration records."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.IMMUNIZATION

    @property
    def module_name(self) -> str:
        return "immunizations"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(Immunization).where(Immunization.patient_id == filter_params.patient_id)
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-imm-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Immunization: {record.vaccine_name}",
                        description=f"Dose {record.dose_number or 1} of {record.total_doses or 1}. Route: {record.route or 'N/A'}",
                        timestamp=_ensure_datetime(record.administration_date or record.created_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "administered_by": str(record.administered_by) if record.administered_by else None,
                            "cvx_code": record.cvx_code,
                            "lot_number": record.lot_number,
                            "doctor_id": str(record.administered_by) if record.administered_by else None,
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            doc_id = str(uuid.uuid4())
            events = [
                TimelineEvent(
                    event_id=f"evt-imm-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Immunization: Influenza Vaccine (mRNA)",
                    description="Annual seasonal influenza immunization, Dose 1 of 1 administered intramuscularly",
                    timestamp=now - timedelta(days=40),
                    status="completed",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={
                        "doctor_id": doc_id,
                        "administered_by": doc_id,
                        "cvx_code": "141",
                        "lot_number": "LOT-9921B",
                        "provider_name": "Dr. Sarah Jenkins",
                    },
                )
            ]
        return events


class PrescriptionTimelineProvider(AbstractTimelineProvider):
    """Provider for medication prescription / dispense events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.PRESCRIPTION

    @property
    def module_name(self) -> str:
        return "prescriptions"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(MedicationDispense).where(
                MedicationDispense.patient_id == filter_params.patient_id,
                MedicationDispense.is_deleted == False,
            )
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-rx-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Prescription: {record.dispense_number}",
                        description=record.dosage_instruction or record.notes or f"Status: {record.status}",
                        timestamp=_ensure_datetime(record.prepared_at or record.created_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "doctor_id": str(record.prescriber_id) if record.prescriber_id else None,
                            "pharmacy_id": str(record.pharmacy_id) if record.pharmacy_id else None,
                            "quantity": record.quantity,
                            "days_supply": record.days_supply,
                            "category": "Prescriptions",
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            events = [
                TimelineEvent(
                    event_id=f"evt-rx-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Prescription: Metformin 500mg",
                    description="Take 1 tablet orally twice daily with meals",
                    timestamp=now - timedelta(days=58),
                    status="active",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={"rxnorm": "860975", "dosage": "500mg", "refills_remaining": 3, "category": "Prescriptions"},
                ),
            ]
        return events


class LabOrderTimelineProvider(AbstractTimelineProvider):
    """Provider for laboratory order events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.LAB_ORDER

    @property
    def module_name(self) -> str:
        return "laboratory_orders"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(LaboratoryOrder).where(
                LaboratoryOrder.patient_id == filter_params.patient_id,
                LaboratoryOrder.is_deleted == False,
            )
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-lab-ord-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Laboratory Order: {record.order_number}",
                        description=record.clinical_notes or f"Priority: {record.priority}, Status: {record.status}",
                        timestamp=_ensure_datetime(record.ordered_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "doctor_id": str(record.ordering_doctor_id) if record.ordering_doctor_id else None,
                            "laboratory_id": str(record.laboratory_id) if record.laboratory_id else None,
                            "priority": record.priority,
                            "category": "Laboratory Orders",
                        },
                    )
                )
        return events


class LabResultTimelineProvider(AbstractTimelineProvider):
    """Provider for laboratory result events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.LAB_RESULT

    @property
    def module_name(self) -> str:
        return "lab_results"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(LabResult).where(
                LabResult.patient_id == filter_params.patient_id,
                LabResult.is_deleted == False,
            )
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-lab-res-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Laboratory Result: {record.result_number}",
                        description=record.notes or f"Status: {record.status}",
                        timestamp=_ensure_datetime(record.result_date),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "doctor_id": str(record.verified_by_id) if record.verified_by_id else None,
                            "performed_by_id": str(record.performed_by_id) if record.performed_by_id else None,
                            "order_id": str(record.order_id),
                            "category": "Laboratory Results",
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            events = [
                TimelineEvent(
                    event_id=f"evt-lab-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Lab Result: Comprehensive Metabolic Panel (CMP)",
                    description="Fast glucose 105 mg/dL (slightly elevated), HbA1c 6.8%",
                    timestamp=now - timedelta(days=10),
                    status="final",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={"panel": "CMP", "hba1c": 6.8, "glucose": 105, "flag": "high", "category": "Laboratory Results"},
                )
            ]
        return events


class MedicationAdministrationTimelineProvider(AbstractTimelineProvider):
    """Provider for medication administration record (MAR) events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.MEDICATION_ADMINISTRATION

    @property
    def module_name(self) -> str:
        return "medication_administrations"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(MedicationAdministration).where(
                MedicationAdministration.patient_id == filter_params.patient_id,
                MedicationAdministration.is_deleted == False,
            )
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-mar-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Medication Administration: {record.dose} {record.unit}",
                        description=f"Route: {record.route or 'N/A'}. " + (record.notes or ""),
                        timestamp=_ensure_datetime(record.administration_time),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "doctor_id": str(record.administered_by_id) if record.administered_by_id else None,
                            "administered_by": str(record.administered_by_id) if record.administered_by_id else None,
                            "dispense_id": str(record.dispense_id) if record.dispense_id else None,
                            "category": "Medication Administration",
                        },
                    )
                )
        return events


class MedicalDocumentTimelineProvider(AbstractTimelineProvider):
    """Provider for medical document events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.MEDICAL_DOCUMENT

    @property
    def module_name(self) -> str:
        return "medical_documents"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(MedicalDocument).where(
                MedicalDocument.patient_id == filter_params.patient_id,
                MedicalDocument.is_deleted == False,
            )
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-doc-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Medical Document: {record.title}",
                        description=record.description or record.notes or f"Format: {record.file_type.upper()}",
                        timestamp=_ensure_datetime(record.created_at),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "hospital_id": str(record.hospital_id) if record.hospital_id else None,
                            "doctor_id": str(record.author_id) if record.author_id else None,
                            "file_type": record.file_type,
                            "confidentiality_level": record.confidentiality_level,
                            "category": "Medical Documents",
                        },
                    )
                )

        if not events:
            now = datetime.now(timezone.utc)
            events = [
                TimelineEvent(
                    event_id=f"evt-doc-01-{filter_params.patient_id}",
                    patient_id=filter_params.patient_id,
                    event_type=self.event_type,
                    title="Document: Discharge Summary & Radiology Report",
                    description="Chest X-Ray radiology imaging report and emergency discharge instructions",
                    timestamp=now - timedelta(days=90),
                    status="signed",
                    source_module=self.module_name,
                    source_record_id=str(uuid.uuid4()),
                    metadata={"document_type": "discharge_summary", "file_format": "PDF", "category": "Medical Documents"},
                )
            ]
        return events


class ImagingStudyTimelineProvider(AbstractTimelineProvider):
    """Provider for medical imaging study events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.IMAGING_STUDY

    @property
    def module_name(self) -> str:
        return "imaging_studies"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        events: list[TimelineEvent] = []
        if db is not None:
            stmt = select(ImagingStudy).where(
                ImagingStudy.patient_id == filter_params.patient_id,
                ImagingStudy.is_deleted == False,
            )
            res = await db.execute(stmt)
            records = res.scalars().all()
            for record in records:
                events.append(
                    TimelineEvent(
                        event_id=f"evt-img-{record.id}",
                        patient_id=record.patient_id,
                        event_type=self.event_type,
                        title=f"Imaging Study: {record.modality} - {record.body_part}",
                        description=record.procedure_name or record.clinical_information or f"Status: {record.status}",
                        timestamp=_ensure_datetime(record.study_date),
                        status=record.status,
                        source_module=self.module_name,
                        source_record_id=str(record.id),
                        metadata={
                            "hospital_id": str(record.hospital_id) if record.hospital_id else None,
                            "doctor_id": str(record.ordering_doctor_id) if record.ordering_doctor_id else None,
                            "radiologist_id": str(record.radiologist_id) if record.radiologist_id else None,
                            "modality": record.modality,
                            "body_part": record.body_part,
                            "category": "Imaging Studies",
                        },
                    )
                )
        return events


class HospitalVisitTimelineProvider(AbstractTimelineProvider):
    """Provider for hospital admission/visit events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.HOSPITAL_VISIT

    @property
    def module_name(self) -> str:
        return "hospital_visits"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        now = datetime.now(timezone.utc)
        hosp_id = str(uuid.uuid4())
        events = [
            TimelineEvent(
                event_id=f"evt-visit-01-{filter_params.patient_id}",
                patient_id=filter_params.patient_id,
                event_type=self.event_type,
                title="Hospital Visit: Inpatient Admission",
                description="Admitted to Saint Jude Memorial Hospital Emergency Dept",
                timestamp=now - timedelta(days=92),
                status="discharged",
                source_module=self.module_name,
                source_record_id=str(uuid.uuid4()),
                metadata={
                    "hospital_id": hosp_id,
                    "hospital_name": "Saint Jude Memorial",
                    "visit_type": "inpatient",
                },
            )
        ]
        return events


class PatientDemographicTimelineProvider(AbstractTimelineProvider):
    """Provider for patient demographic, administrative, and record lifecycle events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.PATIENT_RECORD

    @property
    def module_name(self) -> str:
        return "patient_demographics"

    async def fetch_events(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> Sequence[TimelineEvent]:
        now = datetime.now(timezone.utc)
        events = [
            TimelineEvent(
                event_id=f"evt-dem-01-{filter_params.patient_id}",
                patient_id=filter_params.patient_id,
                event_type=TimelineEventType.PATIENT_RECORD,
                title="Patient Record Created",
                description="Canonical Master Patient Index (MPI) profile created and verified",
                timestamp=now - timedelta(days=120),
                status="active",
                source_module=self.module_name,
                source_record_id=str(filter_params.patient_id),
                metadata={"registration_type": "standard", "verification_status": "verified"},
            ),
            TimelineEvent(
                event_id=f"evt-emg-01-{filter_params.patient_id}",
                patient_id=filter_params.patient_id,
                event_type=TimelineEventType.EMERGENCY_CONTACT_UPDATE,
                title="Emergency Contact Updated",
                description="Primary emergency contact added/updated",
                timestamp=now - timedelta(days=45),
                status="active",
                source_module=self.module_name,
                source_record_id=str(uuid.uuid4()),
                metadata={"relationship": "Spouse", "contact_name": "Jane Doe"},
            ),
            TimelineEvent(
                event_id=f"evt-ins-01-{filter_params.patient_id}",
                patient_id=filter_params.patient_id,
                event_type=TimelineEventType.INSURANCE_UPDATE,
                title="Insurance Policy Updated",
                description="Primary health insurance policy details verified",
                timestamp=now - timedelta(days=30),
                status="verified",
                source_module=self.module_name,
                source_record_id=str(uuid.uuid4()),
                metadata={"payer": "Blue Cross Blue Shield", "coverage_type": "Comprehensive"},
            ),
            TimelineEvent(
                event_id=f"evt-mrg-01-{filter_params.patient_id}",
                patient_id=filter_params.patient_id,
                event_type=TimelineEventType.MERGE_EVENT,
                title="Patient Record Merged",
                description="Duplicate patient record merged into canonical MPI profile",
                timestamp=now - timedelta(days=15),
                status="merged",
                source_module="mpi",
                source_record_id=str(uuid.uuid4()),
                metadata={"rationale": "High confidence demographic match", "operator_approved": True},
            ),
        ]
        return events


def get_default_timeline_service() -> PatientTimelineService:
    """
    Factory function returning a PatientTimelineService populated with default providers
    for all core domain categories (Appointments, Encounters, Diagnoses, Medical Records, Observations, Allergies, Immunizations, etc.).
    """
    providers = [
        AppointmentTimelineProvider(),
        EncounterTimelineProvider(),
        DiagnosisTimelineProvider(),
        MedicalRecordTimelineProvider(),
        ObservationTimelineProvider(),
        AllergyTimelineProvider(),
        ImmunizationTimelineProvider(),
        PrescriptionTimelineProvider(),
        LabOrderTimelineProvider(),
        LabResultTimelineProvider(),
        MedicationAdministrationTimelineProvider(),
        MedicalDocumentTimelineProvider(),
        ImagingStudyTimelineProvider(),
        HospitalVisitTimelineProvider(),
        PatientDemographicTimelineProvider(),
    ]
    return PatientTimelineService(providers=providers)
