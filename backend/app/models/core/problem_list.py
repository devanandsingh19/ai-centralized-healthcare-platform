"""
ProblemList ORM model representing `core.problem_lists`.

Longitudinal active, chronic, and resolved patient problem list.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.diagnosis import Diagnosis
    from app.models.core.patient import Patient


class ProblemList(BaseModel):
    """ProblemList entity representing patient problem list entries in core schema."""

    __tablename__ = "problem_lists"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'resolved', 'inactive', 'recurrent')",
            name="ck_problem_lists_status",
        ),
        {"schema": "core"},
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    diagnosis_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.diagnoses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    problem_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    icd10_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )
    snomed_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        index=True,
        comment="Status: active, resolved, inactive, recurrent",
    )
    is_chronic: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )
    onset_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    resolved_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="problem_list_entries",
    )
    diagnosis: Mapped[Optional[Diagnosis]] = relationship(
        "Diagnosis",
        back_populates="problem_list_entry",
    )
