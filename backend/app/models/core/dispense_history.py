"""
DispenseHistory ORM model representing `core.dispense_histories`.

Audit trail and history log for state transitions on medication dispenses.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medication_dispense import MedicationDispense
    from app.models.security.user import User


class DispenseHistory(BaseModel):
    """Audit history record tracking state changes of a medication dispense."""

    __tablename__ = "dispense_histories"
    __table_args__ = ({"schema": "core"},)

    dispense_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medication_dispenses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_status: Mapped[Optional[str]] = mapped_column(
        String(30),
        nullable=True,
    )
    new_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )
    changed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    change_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    dispense: Mapped[MedicationDispense] = relationship(
        "MedicationDispense",
        back_populates="history",
    )
    changed_by: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[changed_by_id],
    )
