"""
ImagingStudy ORM model representing `core.imaging_studies`.

Medical imaging exam session metadata (X-Ray, CT, MRI, Ultrasound, PET, ECG).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.imaging_report import ImagingReport
    from app.models.core.imaging_series import ImagingSeries
    from app.models.core.patient import Patient
    from app.models.integration.organization import Organization
    from app.models.security.user import User


class ImagingStudy(BaseModel):
    """Medical imaging study metadata entity."""

    __tablename__ = "imaging_studies"
    __table_args__ = (
        CheckConstraint(
            "modality IN ('X-Ray', 'CT', 'MRI', 'Ultrasound', 'PET', 'ECG', 'CR', 'DX', 'MR', 'US', 'PT', 'OTHER')",
            name="ck_imaging_studies_modality",
        ),
        CheckConstraint(
            "status IN ('scheduled', 'in_progress', 'completed', 'cancelled', 'archived')",
            name="ck_imaging_studies_status",
        ),
        CheckConstraint(
            "number_of_series >= 0",
            name="ck_imaging_studies_num_series",
        ),
        CheckConstraint(
            "number_of_instances >= 0",
            name="ck_imaging_studies_num_instances",
        ),
        {"schema": "core"},
    )

    study_instance_uid: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique DICOM/HL7 Study Instance UID",
    )
    study_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Human readable study number / accession ID e.g. IMG-2026-00001",
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    encounter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    hospital_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    study_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        comment="Timestamp when imaging study was performed (Study Date)",
    )
    modality: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
        comment="Modality e.g. X-Ray, CT, MRI, Ultrasound, PET, ECG (Modality)",
    )
    body_part: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Anatomical body part examined e.g. Chest, Brain, Abdomen (Body Part)",
    )
    ordering_doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Practitioner who ordered the imaging study (Ordering Doctor)",
    )
    radiologist_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Radiologist interpreting the study (Radiologist)",
    )
    accession_number: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        comment="RIS / Order Accession Number",
    )
    procedure_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="CPT or LOINC procedure code",
    )
    procedure_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Procedure title e.g. CT Head Without Contrast",
    )
    number_of_series: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total series in study",
    )
    number_of_instances: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total image instances/slices in study",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="completed",
        index=True,
        comment="Status: scheduled, in_progress, completed, cancelled, archived",
    )
    clinical_information: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Clinical history / indications",
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        foreign_keys=[patient_id],
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        foreign_keys=[encounter_id],
    )
    hospital: Mapped[Optional[Organization]] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    ordering_doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[ordering_doctor_id],
    )
    radiologist: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[radiologist_id],
    )
    series: Mapped[list[ImagingSeries]] = relationship(
        "ImagingSeries",
        back_populates="study",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list[ImagingReport]] = relationship(
        "ImagingReport",
        back_populates="study",
        cascade="all, delete-orphan",
    )
