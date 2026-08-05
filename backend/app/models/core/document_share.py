"""
DocumentShare ORM model representing `core.document_shares`.

Document sharing permission grants, access delegation, and expiration control.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_document import MedicalDocument
    from app.models.security.user import User


class DocumentShare(BaseModel):
    """Document share authorization entity."""

    __tablename__ = "document_shares"
    __table_args__ = (
        CheckConstraint(
            "permission_level IN ('view', 'download', 'edit', 'admin')",
            name="ck_doc_shares_permission_level",
        ),
        {"schema": "core"},
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    shared_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User sharing the document",
    )
    shared_with_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Recipient user ID if internal recipient",
    )
    shared_with_email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,
        comment="Target email address if external recipient",
    )
    permission_level: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="view",
        index=True,
        comment="Permission: view, download, edit, admin",
    )
    shared_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="Expiration timestamp for shared access",
    )
    access_passcode: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Passcode/token for link access verification",
    )
    is_revoked: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    revoked_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    document: Mapped[MedicalDocument] = relationship(
        "MedicalDocument",
        back_populates="shares",
    )
    shared_by: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[shared_by_id],
    )
    shared_with_user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[shared_with_user_id],
    )
    revoked_by: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[revoked_by_id],
    )
