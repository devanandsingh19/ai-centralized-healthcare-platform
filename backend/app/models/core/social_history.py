"""
SocialHistory ORM model representing `core.social_histories`.

Information on lifestyle, habits, tobacco/alcohol/substance use, and living conditions.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient


class SocialHistory(BaseModel):
    """SocialHistory entity representing social history in core schema."""

    __tablename__ = "social_histories"
    __table_args__ = {"schema": "core"}

    medical_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_records.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tobacco_use: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Tobacco status: never, former, current_daily, current_occasional",
    )
    alcohol_use: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Alcohol status: none, social, moderate, heavy",
    )
    substance_use: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    occupation: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    diet_description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    exercise_frequency: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    living_situation: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="social_histories",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="social_histories",
    )
