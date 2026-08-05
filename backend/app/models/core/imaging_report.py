"""
ImagingReport ORM model representing `core.imaging_reports`.

Diagnostic radiology report metadata and findings rendered by a radiologist.
Note: Stores practitioner radiology reports only (no AI imaging analysis).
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
    from app.models.core.imaging_study import ImagingStudy
    from app.models.security.user import User


class ImagingReport(BaseModel):
    """Radiology diagnostic report entity."""

    __tablename__ = "imaging_reports"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'preliminary', 'final', 'amended', 'cancelled')",
            name="ck_imaging_reports_status",
        ),
        {"schema": "core"},
    )

    report_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique radiology report tracking number e.g. RAD-RPT-2026-00001",
    )
    study_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.imaging_studies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    radiologist_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Interpreting Radiologist User ID (Radiologist)",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="final",
        index=True,
        comment="Report status: draft, preliminary, final, amended, cancelled",
    )
    findings: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Radiology diagnostic findings narrative",
    )
    impression: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Diagnostic impression / conclusion summary",
    )
    comparison: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Comparison with prior imaging studies",
    )
    reported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
        comment="Timestamp when report was rendered",
    )

    # Relationships
    study: Mapped[ImagingStudy] = relationship(
        "ImagingStudy",
        back_populates="reports",
    )
    radiologist: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[radiologist_id],
    )
