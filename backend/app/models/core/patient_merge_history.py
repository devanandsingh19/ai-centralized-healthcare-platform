"""
PatientMergeHistory ORM model representing `core.patient_merge_history`.

Records audit trail when patient records or MPI entries are merged or unmerged.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.master_patient_index import MasterPatientIndex
    from app.models.core.patient import Patient
    from app.models.security.user import User


class PatientMergeHistory(BaseModel):
    """PatientMergeHistory entity in core schema."""

    __tablename__ = "patient_merge_history"
    __table_args__ = {"schema": "core"}

    target_mpi_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.master_patient_index.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_mpi_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.master_patient_index.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    merged_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
    )
    merge_reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    confidence_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )
    snapshot_data: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="merged",
        comment="Status: merged, unmerged",
    )

    # ── Relationships ─────────────────────────────────────────
    target_mpi: Mapped[MasterPatientIndex] = relationship(
        "MasterPatientIndex",
        foreign_keys=[target_mpi_id],
        back_populates="target_merges",
    )

    source_mpi: Mapped[Optional[MasterPatientIndex]] = relationship(
        "MasterPatientIndex",
        foreign_keys=[source_mpi_id],
        back_populates="source_merges",
    )

    target_patient: Mapped[Patient] = relationship(
        "Patient",
        foreign_keys=[target_patient_id],
    )

    source_patient: Mapped[Patient] = relationship(
        "Patient",
        foreign_keys=[source_patient_id],
    )

    merged_by_user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[merged_by_user_id],
    )
