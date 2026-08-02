"""
AllergyReaction ORM model representing `core.allergy_reactions`.

Specific reaction manifestations (e.g. rash, hives, anaphylaxis) linked to an Allergy.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.allergy import Allergy


class AllergyReaction(BaseModel):
    """AllergyReaction entity representing allergic reaction manifestations in core schema."""

    __tablename__ = "allergy_reactions"
    __table_args__ = (
        CheckConstraint(
            "severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'life_threatening')",
            name="ck_allergy_reactions_severity",
        ),
        {"schema": "core"},
    )

    allergy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.allergies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reaction_description: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Reaction manifestation (e.g. Rash, Hives, Anaphylaxis, Swelling)",
    )
    reaction_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="SNOMED CT manifestation code",
    )
    severity: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Severity: mild, moderate, severe, life_threatening",
    )
    onset_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    allergy: Mapped[Allergy] = relationship(
        "Allergy",
        back_populates="reactions",
    )
