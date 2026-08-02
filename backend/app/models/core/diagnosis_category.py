"""
DiagnosisCategory ORM model representing `core.diagnosis_categories`.

Master lookup for classification categories of diagnoses (e.g. infectious, cardiovascular, chronic, acute).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.diagnosis import Diagnosis


class DiagnosisCategory(BaseModel):
    """DiagnosisCategory entity representing category reference data in core schema."""

    __tablename__ = "diagnosis_categories"
    __table_args__ = {"schema": "core"}

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique code (e.g., infectious, cardiovascular, endocrine, chronic, acute)",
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
    diagnoses: Mapped[list[Diagnosis]] = relationship(
        "Diagnosis",
        back_populates="category",
    )
