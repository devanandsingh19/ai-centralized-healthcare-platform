"""
Encounter ORM model representing `core.encounters`.

FHIR Encounter equivalent representing clinical interactions (outpatient, inpatient, emergency, telemedicine, home_visit).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.allergy import Allergy
    from app.models.core.appointment import Appointment
    from app.models.core.assessment import Assessment
    from app.models.core.chief_complaint import ChiefComplaint
    from app.models.core.clinical_note import ClinicalNote
    from app.models.core.diagnosis import Diagnosis
    from app.models.core.encounter_participant import EncounterParticipant
    from app.models.core.encounter_status import EncounterStatus
    from app.models.core.history_of_present_illness import HistoryOfPresentIllness
    from app.models.core.immunization import Immunization
    from app.models.core.lab_result import LabResult
    from app.models.core.laboratory_order import LaboratoryOrder
    from app.models.core.prescription import Prescription
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.observation import Observation
    from app.models.core.patient import Patient
    from app.models.core.plan import Plan
    from app.models.core.soap_note import SOAPNote
    from app.models.core.visit import Visit
    from app.models.core.visit_type import VisitType
    from app.models.core.vital_signs import VitalSigns
    from app.models.integration.department import Department
    from app.models.integration.organization import Organization
    from app.models.security.user import User


class Encounter(BaseModel):
    """Encounter entity representing clinical visits in core schema."""

    __tablename__ = "encounters"
    __table_args__ = (
        CheckConstraint(
            "encounter_type IN ('outpatient', 'inpatient', 'emergency', 'telemedicine', 'home_visit', 'teleconsultation', 'day_case')",
            name="ck_encounters_encounter_type",
        ),
        CheckConstraint(
            "status IN ('planned', 'arrived', 'in_progress', 'on_hold', 'completed', 'cancelled', 'discharged')",
            name="ck_encounters_status",
        ),
        CheckConstraint(
            "priority IS NULL OR priority IN ('routine', 'urgent', 'emergency', 'stat')",
            name="ck_encounters_priority",
        ),
        Index("idx_encounters_source", "source_hospital_id", "source_system_id"),
        Index("ix_encounters_patient_admission", "patient_id", "admission_date"),
        Index("ix_encounters_hospital_status", "hospital_id", "status"),
        {"schema": "core"},
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    visit_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.visits.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    visit_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.visit_types.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounter_statuses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    encounter_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="outpatient",
        index=True,
        comment="Type: outpatient, inpatient, emergency, telemedicine, home_visit, teleconsultation, day_case",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="planned",
        index=True,
        comment="Status: planned, arrived, in_progress, on_hold, completed, cancelled, discharged",
    )
    priority: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
        comment="Priority: routine, urgent, emergency, stat",
    )
    admission_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    discharge_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    chief_complaint: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    discharge_summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    discharge_disposition: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    length_of_stay_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    source_system_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    source_hospital_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="encounters",
    )
    hospital: Mapped[Organization] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    source_hospital: Mapped[Optional[Organization]] = relationship(
        "Organization",
        foreign_keys=[source_hospital_id],
    )
    visit: Mapped[Optional[Visit]] = relationship(
        "Visit",
        back_populates="encounters",
    )
    doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[doctor_id],
    )
    department: Mapped[Optional[Department]] = relationship(
        "Department",
        foreign_keys=[department_id],
    )
    visit_type_ref: Mapped[Optional[VisitType]] = relationship(
        "VisitType",
        back_populates="encounters",
    )
    status_ref: Mapped[Optional[EncounterStatus]] = relationship(
        "EncounterStatus",
        back_populates="encounters",
    )
    participants: Mapped[list[EncounterParticipant]] = relationship(
        "EncounterParticipant",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    medical_records: Mapped[list[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="encounter",
    )
    clinical_notes: Mapped[list[ClinicalNote]] = relationship(
        "ClinicalNote",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    soap_notes: Mapped[list[SOAPNote]] = relationship(
        "SOAPNote",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    chief_complaints: Mapped[list[ChiefComplaint]] = relationship(
        "ChiefComplaint",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    history_present_illnesses: Mapped[list[HistoryOfPresentIllness]] = relationship(
        "HistoryOfPresentIllness",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    assessments: Mapped[list[Assessment]] = relationship(
        "Assessment",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    plans: Mapped[list[Plan]] = relationship(
        "Plan",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    diagnoses: Mapped[list[Diagnosis]] = relationship(
        "Diagnosis",
        back_populates="encounter",
        cascade="all, delete-orphan",
    )
    allergies: Mapped[list[Allergy]] = relationship(
        "Allergy",
        back_populates="encounter",
    )
    immunizations: Mapped[list[Immunization]] = relationship(
        "Immunization",
        back_populates="encounter",
    )
    vital_signs: Mapped[list[VitalSigns]] = relationship(
        "VitalSigns",
        back_populates="encounter",
    )
    observations: Mapped[list[Observation]] = relationship(
        "Observation",
        back_populates="encounter",
    )
    appointments: Mapped[list[Appointment]] = relationship(
        "Appointment",
        back_populates="encounter",
    )
    laboratory_orders: Mapped[list[LaboratoryOrder]] = relationship(
        "LaboratoryOrder",
        back_populates="encounter",
    )
    lab_results: Mapped[list[LabResult]] = relationship(
        "LabResult",
        back_populates="encounter",
    )
    prescriptions: Mapped[list[Prescription]] = relationship(
        "Prescription",
        back_populates="encounter",
    )
