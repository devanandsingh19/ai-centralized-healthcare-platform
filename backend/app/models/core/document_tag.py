"""
DocumentTag ORM model representing `core.document_tags`.

Searchable tags and metadata keywords attached to medical documents.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_document import MedicalDocument


class DocumentTag(BaseModel):
    """Document metadata tag entity."""

    __tablename__ = "document_tags"
    __table_args__ = ({"schema": "core"},)

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tag_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Tag name e.g. department, specialty, priority, icd-10",
    )
    tag_value: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="Tag value e.g. Cardiology, Urgent, E11.9",
    )

    # Relationships
    document: Mapped[MedicalDocument] = relationship(
        "MedicalDocument",
        back_populates="tags",
    )
