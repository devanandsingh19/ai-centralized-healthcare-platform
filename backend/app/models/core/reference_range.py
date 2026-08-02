"""
ReferenceRange ORM model representing `core.lab_reference_ranges`.

Reference range boundaries and textual norms defined per lab test, demographic, or result item.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.lab_result_item import LabResultItem
    from app.models.core.laboratory_test import LaboratoryTest


class ReferenceRange(BaseModel):
    """Laboratory reference range definition entity."""

    __tablename__ = "lab_reference_ranges"
    __table_args__ = ({"schema": "core"},)

    result_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.lab_result_items.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    test_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_tests.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    range_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="normal",
        index=True,
        comment="Range type e.g. normal, therapeutic, critical",
    )
    low_value: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
    )
    high_value: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
    )
    text_range: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Human-readable text range e.g. '70-99 mg/dL' or 'Negative'",
    )
    unit: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    gender: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Target demographic gender e.g. male, female, all",
    )
    age_min_years: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    age_max_years: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    result_item: Mapped[Optional[LabResultItem]] = relationship(
        "LabResultItem",
        back_populates="reference_ranges",
    )
    test: Mapped[Optional[LaboratoryTest]] = relationship(
        "LaboratoryTest",
    )
