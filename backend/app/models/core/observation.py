"""
Observation ORM model representing `core.observations`.

FHIR-aligned clinical observation record supporting LOINC and custom observations.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.observation_category import ObservationCategory
    from app.models.core.patient import Patient
    from app.models.core.vital_signs import VitalSigns
    from app.models.security.user import User


class Observation(BaseModel):
    """Observation entity representing general clinical observations in core schema."""

    __tablename__ = "observations"
    __table_args__ = (
        CheckConstraint(
            "interpretation IS NULL OR interpretation IN ('normal', 'low', 'high', 'critical_low', 'critical_high', 'abnormal')",
            name="ck_observations_interpretation",
        ),
        CheckConstraint(
            "status IN ('registered', 'preliminary', 'final', 'amended', 'cancelled')",
            name="ck_observations_status",
        ),
        Index("ix_observations_patient_observed", "patient_id", "observed_at"),
        {"schema": "core"},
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
    )
    category_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.observation_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    vital_signs_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.vital_signs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="vital_signs",
        index=True,
        comment="Category: vital_signs, exam, procedure, social_history, survey, custom",
    )
    observation_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        comment="LOINC or custom observation code",
    )
    observation_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    value_string: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    value_numeric: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
    )
    value_boolean: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
    )
    unit: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    reference_range: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )
    interpretation: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Interpretation: normal, low, high, critical_low, critical_high, abnormal",
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        index=True,
    )
    body_site: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    method: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="final",
        index=True,
        comment="Status: registered, preliminary, final, amended, cancelled",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="observations",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="observations",
    )
    doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[doctor_id],
    )
    category_obj: Mapped[Optional[ObservationCategory]] = relationship(
        "ObservationCategory",
        back_populates="observations",
    )
    vital_signs: Mapped[Optional[VitalSigns]] = relationship(
        "VitalSigns",
        back_populates="observations",
    )
