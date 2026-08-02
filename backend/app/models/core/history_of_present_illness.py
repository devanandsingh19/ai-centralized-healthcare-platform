"""
HistoryOfPresentIllness ORM model representing `core.history_of_present_illness`.

Chronological narrative of the development of the patient's present illness.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient


class HistoryOfPresentIllness(BaseModel):
    """HistoryOfPresentIllness entity representing HPI details in core schema."""

    __tablename__ = "history_of_present_illness"
    __table_args__ = {"schema": "core"}

    medical_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_records.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    encounter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    location: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    quality: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    timing: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    modifying_factors: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    associated_symptoms: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="history_present_illnesses",
    )
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="history_present_illnesses",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="history_present_illnesses",
    )
