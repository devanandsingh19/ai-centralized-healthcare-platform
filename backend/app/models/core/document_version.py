"""
DocumentVersion ORM model representing `core.document_versions`.

Version history tracking for medical document revisions and amendments.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_document import MedicalDocument
    from app.models.security.user import User


class DocumentVersion(BaseModel):
    """Document version history entry."""

    __tablename__ = "document_versions"
    __table_args__ = (
        CheckConstraint(
            "version_number >= 1",
            name="ck_doc_versions_version_number",
        ),
        CheckConstraint(
            "file_size_bytes >= 0",
            name="ck_doc_versions_file_size",
        ),
        {"schema": "core"},
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True,
        comment="Sequential version number e.g. 1, 2, 3",
    )
    file_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="File URI or storage path for this specific version",
    )
    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=0,
    )
    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    file_hash: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
    )
    change_summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Description of changes made in this version",
    )
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Relationships
    document: Mapped[MedicalDocument] = relationship(
        "MedicalDocument",
        back_populates="versions",
    )
    created_by_user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[created_by_id],
    )
