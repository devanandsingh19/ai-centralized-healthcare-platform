"""
MedicationCategory ORM model representing `core.medication_categories`.

Pharmaceutical therapeutic category classification (e.g. Analgesic, Antibiotic, Antihypertensive).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medication import Medication


class MedicationCategory(BaseModel):
    """Medication category entity for pharmaceutical classification."""

    __tablename__ = "medication_categories"
    __table_args__ = ({"schema": "core"},)

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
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
    medications: Mapped[list[Medication]] = relationship(
        "Medication",
        back_populates="category",
    )
