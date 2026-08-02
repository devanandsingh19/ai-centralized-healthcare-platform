"""
Plan ORM model representing `core.plans`.

Proposed interventions, diagnostic tests, therapy, and follow-up instructions.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient
    from app.models.security.user import User


class Plan(BaseModel):
    """Plan entity representing treatment/management plan in core schema."""

    __tablename__ = "plans"
    __table_args__ = (
        CheckConstraint(
            "status IN ('proposed', 'active', 'completed', 'cancelled')",
            name="ck_plans_status",
        ),
        {"schema": "core"},
    )

    medical_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_records.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    encounter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    plan_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    instructions: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    follow_up_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="proposed",
        comment="Status: proposed, active, completed, cancelled",
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="plans",
    )
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="plans",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="plans",
    )
    author: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[author_id],
    )
