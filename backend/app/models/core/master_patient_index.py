"""
MasterPatientIndex ORM model representing `core.master_patient_index`.

Acts as the canonical Enterprise Patient registry linking multi-hospital patient identities.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.patient import Patient
    from app.models.core.patient_alias import PatientAlias
    from app.models.core.patient_identifier import PatientIdentifier
    from app.models.core.patient_merge_history import PatientMergeHistory


class MasterPatientIndex(BaseModel):
    """Enterprise Patient Index entity in core schema."""

    __tablename__ = "master_patient_index"
    __table_args__ = {"schema": "core"}

    eupid: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Enterprise Unique Patient ID",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        index=True,
        comment="Status: active, merged, inactive",
    )
    primary_patient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.0,
    )
    merged_into_mpi_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.master_patient_index.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ── Relationships ─────────────────────────────────────────
    primary_patient: Mapped[Optional[Patient]] = relationship(
        "Patient",
        foreign_keys=[primary_patient_id],
        post_update=True,
    )

    patients: Mapped[list[Patient]] = relationship(
        "Patient",
        back_populates="mpi",
        foreign_keys="Patient.mpi_id",
    )

    identifiers: Mapped[list[PatientIdentifier]] = relationship(
        "PatientIdentifier",
        back_populates="mpi",
        cascade="all, delete-orphan",
    )

    aliases: Mapped[list[PatientAlias]] = relationship(
        "PatientAlias",
        back_populates="mpi",
        cascade="all, delete-orphan",
    )

    target_merges: Mapped[list[PatientMergeHistory]] = relationship(
        "PatientMergeHistory",
        foreign_keys="PatientMergeHistory.target_mpi_id",
        back_populates="target_mpi",
    )

    source_merges: Mapped[list[PatientMergeHistory]] = relationship(
        "PatientMergeHistory",
        foreign_keys="PatientMergeHistory.source_mpi_id",
        back_populates="source_mpi",
    )
