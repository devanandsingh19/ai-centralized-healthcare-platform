"""
PatientDemographicMetadata ORM model representing `core.patient_demographic_metadata`.

Stores extended demographic attributes (ethnicity, race, religion, occupation, education) per patient.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.patient import Patient


class PatientDemographicMetadata(BaseModel):
    """PatientDemographicMetadata entity in core schema."""

    __tablename__ = "patient_demographic_metadata"
    __table_args__ = {"schema": "core"}

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    ethnicity: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    race: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    religion: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    occupation: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )
    employment_status: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    education_level: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="demographic_metadata",
        foreign_keys=[patient_id],
    )
