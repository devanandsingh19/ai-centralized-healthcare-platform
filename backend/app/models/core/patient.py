"""
Patient ORM model representing `core.patients`.

Stores demographic and contact details for patients ingested from connected hospital systems.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.master_patient_index import MasterPatientIndex
    from app.models.core.patient_alias import PatientAlias
    from app.models.core.patient_identifier import PatientIdentifier
    from app.models.integration.organization import Organization


class Patient(BaseModel):
    """Patient entity representing demographic profiles in core schema."""

    __tablename__ = "patients"
    __table_args__ = {"schema": "core"}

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
    )
    blood_group: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
    )
    marital_status: Mapped[Optional[str]] = mapped_column(
        String(20),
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
