"""
Patient ORM model representing `core.patients`.

Stores demographic and contact details for patients ingested from connected hospital systems.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Date, ForeignKey, Index, String, Text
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
    from app.models.core.encounter import Encounter
    from app.models.core.family_history import FamilyHistory
    from app.models.core.history_of_present_illness import HistoryOfPresentIllness
    from app.models.core.immunization import Immunization
    from app.models.core.lab_result import LabResult
    from app.models.core.laboratory_order import LaboratoryOrder
    from app.models.core.prescription import Prescription
    from app.models.core.master_patient_index import MasterPatientIndex
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.observation import Observation
    from app.models.core.past_medical_history import PastMedicalHistory
    from app.models.core.patient_address import PatientAddress
    from app.models.core.patient_alias import PatientAlias
    from app.models.core.patient_contact_info import PatientContactInfo
    from app.models.core.patient_demographic_metadata import PatientDemographicMetadata
    from app.models.core.patient_emergency_contact import PatientEmergencyContact
    from app.models.core.patient_guardian import PatientGuardian
    from app.models.core.patient_identifier import PatientIdentifier
    from app.models.core.patient_insurance import PatientInsurance
    from app.models.core.plan import Plan
    from app.models.core.problem_list import ProblemList
    from app.models.core.soap_note import SOAPNote
    from app.models.core.social_history import SocialHistory
    from app.models.core.visit import Visit
    from app.models.core.vital_signs import VitalSigns
    from app.models.integration.organization import Organization


class Patient(BaseModel):
    """Patient entity representing demographic profiles in core schema."""

    __tablename__ = "patients"
    __table_args__ = (
        Index("ix_patients_hospital_deleted", "hospital_id", "is_deleted"),
        Index("ix_patients_hospital_name", "hospital_id", "last_name", "first_name"),
        Index("ix_patients_dob_gender", "date_of_birth", "gender"),
        {"schema": "core"},
    )

    mpi_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.master_patient_index.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )
    middle_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )
    date_of_birth: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )
    gender: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="unknown",
        comment="Gender: male, female, other, unknown",
    )
    blood_group: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        comment="Blood group: A+, A-, B+, B-, AB+, AB-, O+, O-, unknown",
    )
    marital_status: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    nationality: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        default="American",
        index=True,
    )
    preferred_language: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        default="English",
        index=True,
    )
    religion: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    ethnicity: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )
    national_id: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )
    address_line_1: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    address_line_2: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    city: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    state: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    country: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        default="USA",
    )
    postal_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    emergency_contact_relationship: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────
    mpi: Mapped[Optional[MasterPatientIndex]] = relationship(
        "MasterPatientIndex",
        back_populates="patients",
        foreign_keys=[mpi_id],
    )

    hospital: Mapped[Organization] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )

    identifiers: Mapped[list[PatientIdentifier]] = relationship(
        "PatientIdentifier",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    aliases: Mapped[list[PatientAlias]] = relationship(
        "PatientAlias",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    addresses: Mapped[list[PatientAddress]] = relationship(
        "PatientAddress",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    contacts: Mapped[list[PatientContactInfo]] = relationship(
        "PatientContactInfo",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    guardians: Mapped[list[PatientGuardian]] = relationship(
        "PatientGuardian",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    demographic_metadata: Mapped[Optional[PatientDemographicMetadata]] = relationship(
        "PatientDemographicMetadata",
        back_populates="patient",
        uselist=False,
        cascade="all, delete-orphan",
    )

    emergency_contacts: Mapped[list[PatientEmergencyContact]] = relationship(
        "PatientEmergencyContact",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    insurance_policies: Mapped[list[PatientInsurance]] = relationship(
        "PatientInsurance",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    visits: Mapped[list[Visit]] = relationship(
        "Visit",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    encounters: Mapped[list[Encounter]] = relationship(
        "Encounter",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    medical_records: Mapped[list[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    clinical_notes: Mapped[list[ClinicalNote]] = relationship(
        "ClinicalNote",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    soap_notes: Mapped[list[SOAPNote]] = relationship(
        "SOAPNote",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    chief_complaints: Mapped[list[ChiefComplaint]] = relationship(
        "ChiefComplaint",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    history_present_illnesses: Mapped[list[HistoryOfPresentIllness]] = relationship(
        "HistoryOfPresentIllness",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    past_medical_histories: Mapped[list[PastMedicalHistory]] = relationship(
        "PastMedicalHistory",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    family_histories: Mapped[list[FamilyHistory]] = relationship(
        "FamilyHistory",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    social_histories: Mapped[list[SocialHistory]] = relationship(
        "SocialHistory",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    assessments: Mapped[list[Assessment]] = relationship(
        "Assessment",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    plans: Mapped[list[Plan]] = relationship(
        "Plan",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    diagnoses: Mapped[list[Diagnosis]] = relationship(
        "Diagnosis",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    problem_list_entries: Mapped[list[ProblemList]] = relationship(
        "ProblemList",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    allergies: Mapped[list[Allergy]] = relationship(
        "Allergy",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    immunizations: Mapped[list[Immunization]] = relationship(
        "Immunization",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    vital_signs: Mapped[list[VitalSigns]] = relationship(
        "VitalSigns",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    observations: Mapped[list[Observation]] = relationship(
        "Observation",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    appointments: Mapped[list[Appointment]] = relationship(
        "Appointment",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    laboratory_orders: Mapped[list[LaboratoryOrder]] = relationship(
        "LaboratoryOrder",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    lab_results: Mapped[list[LabResult]] = relationship(
        "LabResult",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    prescriptions: Mapped[list[Prescription]] = relationship(
        "Prescription",
        back_populates="patient",
        cascade="all, delete-orphan",
    )
