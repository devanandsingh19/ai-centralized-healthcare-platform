"""
PatientGuardian ORM model representing `core.patient_guardians`.

Stores parent, guardian, spouse, or caregiver records per patient.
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


class PatientGuardian(BaseModel):
    """PatientGuardian entity in core schema."""

    __tablename__ = "patient_guardians"
    __table_args__ = {"schema": "core"}

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    guardian_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="parent",
        comment="Guardian type: parent, legal_guardian, spouse, caregiver",
    )
    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    guardian_relationship: Mapped[str] = mapped_column(
        "relationship",
        String(50),
        nullable=False,
        comment="Relationship to patient (e.g. mother, father, spouse, legal_guardian)",
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    address: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    # ── Property Alias ───────────────────────────────────────
    @property
    def relationship(self) -> str:
        return self.guardian_relationship

    @relationship.setter
    def relationship(self, value: str) -> None:
        self.guardian_relationship = value

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = sa_relationship(
        "Patient",
        back_populates="guardians",
        foreign_keys=[patient_id],
    )
