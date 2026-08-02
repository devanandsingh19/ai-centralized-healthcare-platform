"""
LabResultItem ORM model representing `core.lab_result_items`.

Individual test outcome item supporting numeric, text, positive/negative, LOINC coding, and abnormal flags.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.lab_result import LabResult
    from app.models.core.laboratory_order_item import LaboratoryOrderItem
    from app.models.core.laboratory_test import LaboratoryTest
    from app.models.core.reference_range import ReferenceRange


class LabResultItem(BaseModel):
    """Laboratory test result item entity."""

    __tablename__ = "lab_result_items"
    __table_args__ = (
        CheckConstraint(
            "result_type IN ('numeric', 'text', 'boolean', 'qualitative', 'ratio')",
            name="ck_lab_result_items_result_type",
        ),
        CheckConstraint(
            "abnormal_flag IS NULL OR abnormal_flag IN ('normal', 'low', 'high', 'critical_low', 'critical_high', 'abnormal', 'positive', 'negative')",
            name="ck_lab_result_items_abnormal_flag",
        ),
        {"schema": "core"},
    )

    result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.lab_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_order_items.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    test_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_tests.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    test_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    loinc_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )
    result_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="numeric",
        index=True,
        comment="Type: numeric, text, boolean, qualitative, ratio",
    )
    result_value: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Raw string or textual representation e.g. '105', 'Positive', 'Normal'",
    )
    result_numeric: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
        index=True,
        comment="Parsed decimal value for trending and graphing",
    )
    result_boolean: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
        comment="Positive (True) vs Negative (False) outcome",
    )
    unit: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Measurement unit e.g. mg/dL, mmol/L, %, cells/uL",
    )
    abnormal_flag: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
        comment="Flag: normal, low, high, critical_low, critical_high, abnormal, positive, negative",
    )
    is_critical: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Whether result value triggers critical alert threshold",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    result: Mapped[LabResult] = relationship(
        "LabResult",
        back_populates="items",
    )
    order_item: Mapped[Optional[LaboratoryOrderItem]] = relationship(
        "LaboratoryOrderItem",
    )
    test: Mapped[LaboratoryTest] = relationship(
        "LaboratoryTest",
    )
    reference_ranges: Mapped[list[ReferenceRange]] = relationship(
        "ReferenceRange",
        back_populates="result_item",
        cascade="all, delete-orphan",
    )
