"""
VisitType ORM model representing `core.visit_types`.

Lookup table for visit classification types (e.g. outpatient, inpatient, emergency, telemedicine, home_visit).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.visit import Visit


class VisitType(BaseModel):
    """VisitType entity representing visit type reference data in core schema."""

    __tablename__ = "visit_types"
    __table_args__ = {"schema": "core"}

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique code (e.g., outpatient, inpatient, emergency, telemedicine, home_visit)",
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
    visits: Mapped[list[Visit]] = relationship(
        "Visit",
        back_populates="visit_type",
        cascade="all, delete-orphan",
    )
    encounters: Mapped[list[Encounter]] = relationship(
        "Encounter",
        back_populates="visit_type_ref",
    )
