"""
FamilyHistory ORM model representing `core.family_histories`.

Health history of biological relatives.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship as sa_relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient


class FamilyHistory(BaseModel):
    """FamilyHistory entity representing family medical history in core schema."""

    __tablename__ = "family_histories"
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
    family_relationship: Mapped[str] = mapped_column(
        "relationship",
        String(50),
        nullable=False,
        comment="Relationship: father, mother, sibling, grandparent, child, uncle, aunt, etc.",
    )
    condition_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    icd10_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    age_at_onset: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    is_deceased: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    cause_of_death: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = sa_relationship(
        "MedicalRecord",
        back_populates="family_histories",
    )
    patient: Mapped[Patient] = sa_relationship(
        "Patient",
        back_populates="family_histories",
    )
