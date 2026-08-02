"""
ResultVerification ORM model representing `core.lab_result_verifications`.

Sign-off verification log tracking practitioner/lab-tech who verified and validated lab results.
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
    from app.models.core.lab_result import LabResult
    from app.models.security.user import User


class ResultVerification(BaseModel):
    """Laboratory result sign-off verification entity."""

    __tablename__ = "lab_result_verifications"
    __table_args__ = ({"schema": "core"},)

    result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.lab_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    verified_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
        comment="User ID of validating lab technician or pathologist",
    )
    verification_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
        comment="Timestamp when verification occurred",
    )
    verification_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="technician",
        index=True,
        comment="Type: technician, pathologist, supervisor, final",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    result: Mapped[LabResult] = relationship(
        "LabResult",
        back_populates="verifications",
    )
    verifier: Mapped[User] = relationship(
        "User",
        foreign_keys=[verified_by],
    )
