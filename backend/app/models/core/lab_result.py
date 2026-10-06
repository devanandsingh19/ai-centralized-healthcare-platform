"""
LabResult ORM model representing `core.lab_results`.

Diagnostic lab test report container connecting lab orders, patients, encounters, and fulfilling laboratories.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.critical_value import CriticalValue
    from app.models.core.encounter import Encounter
    from app.models.core.lab_result_item import LabResultItem
    from app.models.core.laboratory import Laboratory
    from app.models.core.laboratory_order import LaboratoryOrder
    from app.models.core.patient import Patient
    from app.models.core.result_attachment import ResultAttachment
    from app.models.core.result_verification import ResultVerification
    from app.models.integration.organization import Organization
    from app.models.security.user import User


class LabResult(BaseModel):
    """Laboratory diagnostic result report entity."""

    __tablename__ = "lab_results"
    __table_args__ = (
        CheckConstraint(
            "status IN ('registered', 'preliminary', 'final', 'amended', 'corrected', 'cancelled')",
            name="ck_lab_results_status",
        ),
        Index("ix_lab_results_patient_result", "patient_id", "result_date"),
        {"schema": "core"},
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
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
    doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Ordering/Verifying Doctor User ID",
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    laboratory_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    report_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique laboratory report number",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="final",
        index=True,
        comment="Status: registered, preliminary, final, amended, corrected, cancelled",
    )
    overall_interpretation: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Clinical practitioner impression and notes",
    )
    performed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    result_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    # Relationships
    order: Mapped[LaboratoryOrder] = relationship(
        "LaboratoryOrder",
        back_populates="results",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="lab_results",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="lab_results",
    )
    doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[doctor_id],
    )
    hospital: Mapped[Organization] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    laboratory: Mapped[Optional[Laboratory]] = relationship(
        "Laboratory",
        back_populates="results",
    )
    items: Mapped[list[LabResultItem]] = relationship(
        "LabResultItem",
        back_populates="result",
        cascade="all, delete-orphan",
    )
    attachments: Mapped[list[ResultAttachment]] = relationship(
        "ResultAttachment",
        back_populates="result",
        cascade="all, delete-orphan",
    )
    critical_values: Mapped[list[CriticalValue]] = relationship(
        "CriticalValue",
        back_populates="result",
        cascade="all, delete-orphan",
    )
    verifications: Mapped[list[ResultVerification]] = relationship(
        "ResultVerification",
        back_populates="result",
        cascade="all, delete-orphan",
    )
