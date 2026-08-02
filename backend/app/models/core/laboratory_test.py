"""
LaboratoryTest ORM model representing `core.laboratory_tests`.

Individual diagnostic test catalog definition or test panel (LOINC coded).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.laboratory import Laboratory
    from app.models.core.laboratory_category import LaboratoryCategory
    from app.models.core.laboratory_department import LaboratoryDepartment
    from app.models.core.laboratory_order_item import LaboratoryOrderItem


class LaboratoryTest(BaseModel):
    """Laboratory test entity representing test definitions and panel offerings."""

    __tablename__ = "laboratory_tests"
    __table_args__ = ({"schema": "core"},)

    laboratory_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    category_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    test_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Lab internal or catalog test code",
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
        comment="Standardized LOINC test code",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    specimen_type: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Specimen required e.g. Whole Blood, Serum, Plasma, Urine",
    )
    container_type: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Collection tube/container e.g. Lavender top (EDTA)",
    )
    method: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Measurement method e.g. Automated Count, Spectrophotometry, PCR",
    )
    is_panel: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Whether this is a test panel comprising multiple sub-tests",
    )
    turnaround_time_hours: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    price: Mapped[Optional[float]] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    laboratory: Mapped[Optional[Laboratory]] = relationship(
        "Laboratory",
        back_populates="tests",
    )
    category: Mapped[Optional[LaboratoryCategory]] = relationship(
        "LaboratoryCategory",
        back_populates="tests",
    )
    department: Mapped[Optional[LaboratoryDepartment]] = relationship(
        "LaboratoryDepartment",
        back_populates="tests",
    )
    order_items: Mapped[list[LaboratoryOrderItem]] = relationship(
        "LaboratoryOrderItem",
        back_populates="test",
    )
