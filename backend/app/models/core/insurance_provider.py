"""
InsuranceProvider ORM model representing `core.insurance_providers`.

Stores insurance carrier/payer directory information.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.patient_insurance import PatientInsurance


class InsuranceProvider(BaseModel):
    """Insurance Provider/Carrier entity in core schema."""

    __tablename__ = "insurance_providers"
    __table_args__ = {"schema": "core"}

    payer_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique Payer Identification Code (e.g., PAYER-BCBS-01)",
    )
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
        comment="Insurance company or payer name",
    )
    plan_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Insurance plan type: HMO, PPO, EPO, POS, Medicare, Medicaid, Commercial",
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    website: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    portal_url: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Payer portal URL for eligibility checks",
    )
    claims_address: Mapped[Optional[str]] = mapped_column(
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
    policies: Mapped[list[PatientInsurance]] = relationship(
        "PatientInsurance",
        back_populates="provider",
        cascade="all, delete-orphan",
    )
