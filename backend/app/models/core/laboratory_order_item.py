"""
LaboratoryOrderItem ORM model representing `core.laboratory_order_items`.

Line item test within a laboratory requisition order.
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
    from app.models.core.laboratory_order import LaboratoryOrder
    from app.models.core.laboratory_test import LaboratoryTest


class LaboratoryOrderItem(BaseModel):
    """Laboratory order line item entity."""

    __tablename__ = "laboratory_order_items"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'collected', 'processing', 'completed', 'cancelled')",
            name="ck_laboratory_order_items_status",
        ),
        {"schema": "core"},
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_orders.id", ondelete="CASCADE"),
        nullable=False,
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
        comment="Snapshot of test name at time of order",
    )
    loinc_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
        index=True,
        comment="Status: pending, collected, processing, completed, cancelled",
    )
    specimen_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="Specimen barcode or tracking ID",
    )
    specimen_collected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    instructions: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    order: Mapped[LaboratoryOrder] = relationship(
        "LaboratoryOrder",
        back_populates="items",
    )
    test: Mapped[LaboratoryTest] = relationship(
        "LaboratoryTest",
        back_populates="order_items",
    )
