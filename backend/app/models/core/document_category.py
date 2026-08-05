"""
DocumentCategory ORM model representing `core.document_categories`.

Taxonomy and categorization for medical documents (e.g., Discharge Summary, Lab Reports, Referral Letter).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_document import MedicalDocument


class DocumentCategory(BaseModel):
    """Document category taxonomy entity."""

    __tablename__ = "document_categories"
    __table_args__ = ({"schema": "core"},)

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Category display name e.g. Discharge Summary, Lab Reports",
    )
    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique category code e.g. DISCHARGE_SUMMARY, LAB_REPORT",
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
    documents: Mapped[list[MedicalDocument]] = relationship(
        "MedicalDocument",
        back_populates="category",
    )
