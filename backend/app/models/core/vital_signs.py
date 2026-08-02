"""
VitalSigns ORM model representing `core.vital_signs`.

Structured vital signs snapshot recorded for a patient.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.observation import Observation
    from app.models.core.patient import Patient
    from app.models.security.user import User


class VitalSigns(BaseModel):
    """VitalSigns entity representing structured vital sign measurements in core schema."""

    __tablename__ = "vital_signs"
    __table_args__ = (
        CheckConstraint(
            "temperature_unit IS NULL OR temperature_unit IN ('C', 'F')",
            name="ck_vital_signs_temperature_unit",
        ),
        CheckConstraint(
            "weight_unit IS NULL OR weight_unit IN ('kg', 'lbs')",
            name="ck_vital_signs_weight_unit",
        ),
        CheckConstraint(
            "height_unit IS NULL OR height_unit IN ('cm', 'inches')",
            name="ck_vital_signs_height_unit",
        ),
        CheckConstraint(
            "blood_sugar_context IS NULL OR blood_sugar_context IN ('fasting', 'random', 'post_prandial')",
            name="ck_vital_signs_blood_sugar_context",
        ),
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
    recorded_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        index=True,
    )
    systolic_bp: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Systolic Blood Pressure in mmHg",
    )
    diastolic_bp: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Diastolic Blood Pressure in mmHg",
    )
    heart_rate: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Heart Rate in bpm",
    )
    respiratory_rate: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Respiratory Rate in breaths/min",
    )
    temperature: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Body Temperature",
    )
    temperature_unit: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        default="C",
    )
    weight: Mapped[Optional[float]] = mapped_column(
        Numeric(6, 2),
        nullable=True,
        comment="Body Weight",
    )
    weight_unit: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        default="kg",
    )
    height: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Height",
    )
    height_unit: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        default="cm",
    )
    bmi: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Body Mass Index in kg/m2",
    )
    blood_sugar: Mapped[Optional[float]] = mapped_column(
        Numeric(6, 2),
        nullable=True,
        comment="Blood Sugar / Glucose concentration",
    )
    blood_sugar_context: Mapped[Optional[str]] = mapped_column(
        String(30),
        nullable=True,
        comment="Context: fasting, random, post_prandial",
    )
    oxygen_saturation: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="SpO2 percentage",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="vital_signs",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="vital_signs",
    )
    recorder: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[recorded_by],
    )
    observations: Mapped[list[Observation]] = relationship(
        "Observation",
        back_populates="vital_signs",
    )
