"""
DocumentAccess ORM model representing `core.document_access_logs`.

Audit trail log capturing document access, download, view, and modification events.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_document import MedicalDocument
    from app.models.security.user import User


class DocumentAccess(BaseModel):
    """Document access audit log entity."""

    __tablename__ = "document_access_logs"
    __table_args__ = (
        CheckConstraint(
            "access_type IN ('view', 'download', 'print', 'update', 'share', 'delete')",
            name="ck_doc_access_type",
        ),
        {"schema": "core"},
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User accessing the document",
    )
    access_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
        comment="Action: view, download, print, update, share, delete",
    )
    accessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    document: Mapped[MedicalDocument] = relationship(
        "MedicalDocument",
        back_populates="access_logs",
    )
    user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[user_id],
    )
