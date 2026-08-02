"""
PatientEmergencyContact ORM model representing `core.patient_emergency_contacts`.

Stores emergency contact details and relationships for patient profiles.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship as sa_relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.patient import Patient


class PatientEmergencyContact(BaseModel):
    """Patient Emergency Contact entity in core schema."""

    __tablename__ = "patient_emergency_contacts"
    __table_args__ = {"schema": "core"}

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    contact_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    relationship: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Relationship to patient: spouse, parent, child, sibling, guardian, friend, other",
    )
    phone: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    alternate_phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )
    address_line_1: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    city: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    state: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    postal_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Flag indicating primary emergency contact",
    )

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = sa_relationship(
        "Patient",
        back_populates="emergency_contacts",
        foreign_keys=[patient_id],
    )
