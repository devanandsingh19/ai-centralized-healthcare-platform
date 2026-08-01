"""
PatientInsurance ORM model representing `core.patient_insurance`.

Stores patient health insurance policy, coverage, subscriber relationship, and validation records.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.insurance_provider import InsuranceProvider
    from app.models.core.patient import Patient


class PatientInsurance(BaseModel):
    """Patient Insurance Policy entity in core schema."""

    __tablename__ = "patient_insurance"
    __table_args__ = {"schema": "core"}

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.insurance_providers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    policy_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Insurance policy / member identification number",
    )
    group_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="Employer or plan group number",
    )
    subscriber_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Full name of primary policy subscriber",
    )
    subscriber_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Subscriber ID if distinct from policy number",
    )
    subscriber_relationship: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="self",
        comment="Subscriber relationship: self, spouse, child, parent, other",
    )
    coverage_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="primary",
        index=True,
        comment="Coverage level priority: primary, secondary, tertiary",
    )
    coverage_start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        comment="Coverage effective start date",
    )
    coverage_end_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        comment="Coverage termination date",
    )
    copay_amount: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Standard copay amount",
    )
    deductible_amount: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Annual deductible amount",
    )
    validation_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pending",
        index=True,
        comment="Eligibility validation status: pending, verified, rejected, expired",
    )
    validation_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of last eligibility validation check",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="insurance_policies",
        foreign_keys=[patient_id],
    )

    provider: Mapped[InsuranceProvider] = relationship(
        "InsuranceProvider",
        back_populates="policies",
        foreign_keys=[provider_id],
    )
