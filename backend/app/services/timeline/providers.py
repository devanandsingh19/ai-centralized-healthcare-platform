"""
Example timeline providers for healthcare domain categories.

Demonstrates how future modules (Appointments, Diagnoses, Prescriptions, Lab Results,
Medical Documents, Hospital Visits) implement AbstractTimelineProvider to plug into
PatientTimelineService.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Sequence

from app.schemas.core.patient_timeline import (
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
)
from app.services.timeline.base import AbstractTimelineProvider
from app.services.timeline.timeline_service import PatientTimelineService


class AppointmentTimelineProvider(AbstractTimelineProvider):
    """Example provider for patient appointment events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.APPOINTMENT

    @property
    def module_name(self) -> str:
        return "appointments"

    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
        now = datetime.now(timezone.utc)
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
                metadata={"provider_name": "Dr. Sarah Jenkins", "department": "Cardiology"},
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
                metadata={"provider_name": "Dr. Mark Thorne", "department": "General Medicine"},
            ),
        ]
        return events


class DiagnosisTimelineProvider(AbstractTimelineProvider):
    """Example provider for clinical diagnosis events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.DIAGNOSIS

    @property
    def module_name(self) -> str:
        return "diagnoses"

    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
        now = datetime.now(timezone.utc)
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
                metadata={"icd10_code": "E11.9", "severity": "moderate"},
            )
        ]
        return events


class PrescriptionTimelineProvider(AbstractTimelineProvider):
    """Example provider for medication prescription events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.PRESCRIPTION

    @property
    def module_name(self) -> str:
        return "prescriptions"

    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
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
                metadata={"rxnorm": "860975", "dosage": "500mg", "refills_remaining": 3},
            ),
            TimelineEvent(
                event_id=f"evt-rx-02-{filter_params.patient_id}",
                patient_id=filter_params.patient_id,
                event_type=self.event_type,
                title="Prescription: Lisinopril 10mg",
                description="Take 1 tablet orally daily in the morning",
                timestamp=now + timedelta(days=15),
                status="scheduled_refill",
                source_module=self.module_name,
                source_record_id=str(uuid.uuid4()),
                metadata={"rxnorm": "314076", "dosage": "10mg", "refills_remaining": 5},
            ),
        ]
        return events


class LabResultTimelineProvider(AbstractTimelineProvider):
    """Example provider for laboratory result events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.LAB_RESULT

    @property
    def module_name(self) -> str:
        return "lab_results"

    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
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
                metadata={"panel": "CMP", "hba1c": 6.8, "glucose": 105, "flag": "high"},
            )
        ]
        return events


class MedicalDocumentTimelineProvider(AbstractTimelineProvider):
    """Example provider for medical document events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.MEDICAL_DOCUMENT

    @property
    def module_name(self) -> str:
        return "medical_documents"

    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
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
                metadata={"document_type": "discharge_summary", "file_format": "PDF"},
            )
        ]
        return events


class HospitalVisitTimelineProvider(AbstractTimelineProvider):
    """Example provider for hospital admission/visit events."""

    @property
    def event_type(self) -> TimelineEventType:
        return TimelineEventType.HOSPITAL_VISIT

    @property
    def module_name(self) -> str:
        return "hospital_visits"

    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
        now = datetime.now(timezone.utc)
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
                metadata={"hospital_name": "Saint Jude Memorial", "visit_type": "inpatient"},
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

    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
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
    for all domain categories (Appointments, Diagnoses, Prescriptions, Lab Results, Documents, Visits, Demographics).
    """
    providers = [
        AppointmentTimelineProvider(),
        DiagnosisTimelineProvider(),
        PrescriptionTimelineProvider(),
        LabResultTimelineProvider(),
        MedicalDocumentTimelineProvider(),
        HospitalVisitTimelineProvider(),
        PatientDemographicTimelineProvider(),
    ]
    return PatientTimelineService(providers=providers)
