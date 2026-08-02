"""
LaboratoryOrder ORM model representing `core.laboratory_orders`.

Requisition order placed for clinical laboratory testing for a patient.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.lab_result import LabResult
    from app.models.core.laboratory import Laboratory
    from app.models.core.laboratory_order_item import LaboratoryOrderItem
    from app.models.core.patient import Patient
    from app.models.integration.organization import Organization
    from app.models.security.user import User


class LaboratoryOrder(BaseModel):
    """Laboratory order entity for diagnostic requisition tracking."""

    __tablename__ = "laboratory_orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'ordered', 'received', 'specimen_collected', 'in_progress', 'completed', 'cancelled', 'rejected')",
            name="ck_laboratory_orders_status",
        ),
        CheckConstraint(
            "priority IN ('routine', 'urgent', 'stat', 'asap')",
            name="ck_laboratory_orders_priority",
        ),
        {"schema": "core"},
    )

    order_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique requisition order number",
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
        comment="Ordering Doctor/Practitioner User ID",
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
        comment="Fulfilling Laboratory ID",
    )
    order_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="blood_work",
        index=True,
        comment="Type: blood_work, urinalysis, microbiology, pathology, radiology_lab, panel",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="draft",
        index=True,
        comment="Status: draft, ordered, received, specimen_collected, in_progress, completed, cancelled, rejected",
    )
    priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="routine",
        index=True,
        comment="Priority: routine, urgent, stat, asap",
    )
    clinical_notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Clinical history or test rationale",
    )
    diagnosis_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="ICD-10 code for clinical justification",
    )
    ordered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    specimen_collected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    expected_completion_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="laboratory_orders",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="laboratory_orders",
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
        back_populates="orders",
    )
    items: Mapped[list[LaboratoryOrderItem]] = relationship(
        "LaboratoryOrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )
    results: Mapped[list[LabResult]] = relationship(
        "LabResult",
        back_populates="order",
        cascade="all, delete-orphan",
    )
