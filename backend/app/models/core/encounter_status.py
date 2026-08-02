"""
EncounterStatus ORM model representing `core.encounter_statuses`.

Lookup table for clinical encounter lifecycle statuses (e.g. planned, arrived, in_progress, on_hold, completed, cancelled, discharged).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter


class EncounterStatus(BaseModel):
    """EncounterStatus entity representing encounter status reference data in core schema."""

    __tablename__ = "encounter_statuses"
    __table_args__ = {"schema": "core"}

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique code (e.g., planned, arrived, in_progress, on_hold, completed, cancelled, discharged)",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    encounters: Mapped[list[Encounter]] = relationship(
        "Encounter",
        back_populates="status_ref",
    )
