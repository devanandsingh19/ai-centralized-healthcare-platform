"""
LaboratoryCategory ORM model representing `core.laboratory_categories`.

Classification category grouping lab tests (e.g. Blood Chemistry, Urinalysis, Coagulation).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.laboratory_department import LaboratoryDepartment
    from app.models.core.laboratory_test import LaboratoryTest


class LaboratoryCategory(BaseModel):
    """Laboratory category grouping entity for diagnostic test categorization."""

    __tablename__ = "laboratory_categories"
    __table_args__ = ({"schema": "core"},)

    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratory_departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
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
    department: Mapped[Optional[LaboratoryDepartment]] = relationship(
        "LaboratoryDepartment",
        back_populates="categories",
    )
    tests: Mapped[list[LaboratoryTest]] = relationship(
        "LaboratoryTest",
        back_populates="category",
    )
