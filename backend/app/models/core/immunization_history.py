"""
ImmunizationHistory ORM model representing `core.immunization_history`.

Audit log for immunization status and administration revisions.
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
    from app.models.core.immunization import Immunization
    from app.models.security.user import User


class ImmunizationHistory(BaseModel):
    """ImmunizationHistory entity representing immunization audit trail in core schema."""

    __tablename__ = "immunization_history"
    __table_args__ = {"schema": "core"}

    immunization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.immunizations.id", ondelete="CASCADE"),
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
    immunization: Mapped[Immunization] = relationship(
        "Immunization",
        back_populates="histories",
    )
    changed_by_user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[changed_by],
    )
