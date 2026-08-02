"""
LaboratoryDepartment ORM model representing `core.laboratory_departments`.

Department division within a laboratory (e.g. Hematology, Biochemistry, Microbiology).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.laboratory import Laboratory
    from app.models.core.laboratory_category import LaboratoryCategory
    from app.models.core.laboratory_test import LaboratoryTest


class LaboratoryDepartment(BaseModel):
    """Laboratory department entity within a laboratory facility."""

    __tablename__ = "laboratory_departments"
    __table_args__ = ({"schema": "core"},)

    laboratory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    head_of_dept: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    laboratory: Mapped[Laboratory] = relationship(
        "Laboratory",
        back_populates="departments",
    )
    categories: Mapped[list[LaboratoryCategory]] = relationship(
        "LaboratoryCategory",
        back_populates="department",
    )
    tests: Mapped[list[LaboratoryTest]] = relationship(
        "LaboratoryTest",
        back_populates="department",
    )
