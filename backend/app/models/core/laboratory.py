"""
Laboratory ORM model representing `core.laboratories`.

Facility or unit performing clinical laboratory testing (Hospital or External).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.lab_result import LabResult
    from app.models.core.laboratory_department import LaboratoryDepartment
    from app.models.core.laboratory_order import LaboratoryOrder
    from app.models.core.laboratory_test import LaboratoryTest
    from app.models.integration.organization import Organization


class Laboratory(BaseModel):
    """Laboratory entity representing hospital or external lab facilities."""

    __tablename__ = "laboratories"
    __table_args__ = (
        CheckConstraint(
            "lab_type IN ('hospital', 'external', 'reference', 'clinic', 'research')",
            name="ck_laboratories_lab_type",
        ),
        {"schema": "core"},
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique laboratory identifier code",
    )
    lab_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="hospital",
        index=True,
        comment="Type: hospital, external, reference, clinic, research",
    )
    hospital_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Parent Hospital/Organization ID if hospital-based lab",
    )
    license_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    clia_number: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Clinical Laboratory Improvement Amendments ID",
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    address: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    hospital: Mapped[Optional[Organization]] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    departments: Mapped[list[LaboratoryDepartment]] = relationship(
        "LaboratoryDepartment",
        back_populates="laboratory",
        cascade="all, delete-orphan",
    )
    tests: Mapped[list[LaboratoryTest]] = relationship(
        "LaboratoryTest",
        back_populates="laboratory",
    )
    orders: Mapped[list[LaboratoryOrder]] = relationship(
        "LaboratoryOrder",
        back_populates="laboratory",
    )
    results: Mapped[list[LabResult]] = relationship(
        "LabResult",
        back_populates="laboratory",
    )
