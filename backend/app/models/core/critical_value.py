"""
CriticalValue ORM model representing `core.lab_critical_values`.

Critical lab value alert tracking, physician notification, and acknowledgment log.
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
    from app.models.core.lab_result import LabResult
    from app.models.core.lab_result_item import LabResultItem
    from app.models.security.user import User


class CriticalValue(BaseModel):
    """Laboratory critical value alert tracking entity."""

    __tablename__ = "lab_critical_values"
    __table_args__ = ({"schema": "core"},)

    result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.lab_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    result_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.lab_result_items.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    critical_value_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Critical alert text description e.g. 'Potassium 6.8 mmol/L - Critical High'",
    )
    notified_to_doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Physician notified of critical value",
    )
    notified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    notification_method: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Method e.g. phone, pager, in_app_alert",
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    acknowledged_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
    )
    comments: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    result: Mapped[LabResult] = relationship(
        "LabResult",
        back_populates="critical_values",
    )
    result_item: Mapped[Optional[LabResultItem]] = relationship(
        "LabResultItem",
    )
    notified_doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[notified_to_doctor_id],
    )
    acknowledged_user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[acknowledged_by],
    )
