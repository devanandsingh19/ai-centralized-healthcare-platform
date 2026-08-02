"""
Allergy ORM model representing `core.allergies`.

Patient allergy and intolerance records supporting drug, food, environmental, biologic, and other allergies.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.allergy_reaction import AllergyReaction
    from app.models.core.encounter import Encounter
    from app.models.core.patient import Patient
    from app.models.security.user import User


class Allergy(BaseModel):
    """Allergy entity representing patient allergy records in core schema."""

    __tablename__ = "allergies"
    __table_args__ = (
        CheckConstraint(
            "allergy_type IN ('drug', 'food', 'environmental', 'biologic', 'other')",
            name="ck_allergies_allergy_type",
        ),
        CheckConstraint(
            "severity IN ('mild', 'moderate', 'severe', 'life_threatening')",
            name="ck_allergies_severity",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive', 'resolved', 'refuted')",
            name="ck_allergies_status",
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
    allergy_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
        comment="Type: drug, food, environmental, biologic, other",
    )
    allergen: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
        comment="Allergen name (e.g., Penicillin, Peanuts, Pollen, Latex)",
    )
    substance_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="RxNorm or SNOMED CT substance code",
    )
    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="moderate",
        index=True,
        comment="Severity: mild, moderate, severe, life_threatening",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        index=True,
        comment="Status: active, inactive, resolved, refuted",
    )
    onset_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    recorded_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
    )
    recorded_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="allergies",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="allergies",
    )
    recorder: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[recorded_by],
    )
    reactions: Mapped[list[AllergyReaction]] = relationship(
        "AllergyReaction",
        back_populates="allergy",
        cascade="all, delete-orphan",
    )
