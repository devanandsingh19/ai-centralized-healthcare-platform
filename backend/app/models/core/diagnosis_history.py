"""
DiagnosisHistory ORM model representing `core.diagnosis_history`.

Audit trail log for diagnosis status and classification revisions.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.diagnosis import Diagnosis
    from app.models.security.user import User


class DiagnosisHistory(BaseModel):
    """DiagnosisHistory entity representing diagnosis status revision history in core schema."""

    __tablename__ = "diagnosis_history"
    __table_args__ = {"schema": "core"}

    diagnosis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.diagnoses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    changed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    previous_status: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    new_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    previous_diagnosis_type: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    new_diagnosis_type: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    change_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
    )

    # Relationships
    diagnosis: Mapped[Diagnosis] = relationship(
        "Diagnosis",
        back_populates="history",
    )
    changed_by_user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[changed_by],
    )
