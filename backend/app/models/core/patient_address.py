"""
PatientAddress ORM model representing `core.patient_addresses`.

Stores multiple address entries (home, work, billing, mailing, temporary) per patient.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.patient import Patient


class PatientAddress(BaseModel):
    """PatientAddress entity in core schema."""

    __tablename__ = "patient_addresses"
    __table_args__ = {"schema": "core"}

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    address_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="home",
        comment="Address type: home, work, billing, mailing, temporary",
    )
    address_line_1: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    address_line_2: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    state: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    country: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="USA",
    )
    postal_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="addresses",
        foreign_keys=[patient_id],
    )
