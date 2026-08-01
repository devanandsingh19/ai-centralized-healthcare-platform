"""
PatientAlias ORM model representing `core.patient_aliases`.

Stores alternate names, maiden names, and nicknames for fuzzy matching and deduplication.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.master_patient_index import MasterPatientIndex
    from app.models.core.patient import Patient


class PatientAlias(BaseModel):
    """PatientAlias entity in core schema."""

    __tablename__ = "patient_aliases"
    __table_args__ = {"schema": "core"}

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mpi_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.master_patient_index.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    alias_first_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    alias_last_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    alias_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="maiden_name",
        comment="Alias type: maiden_name, nickname, legal_alias",
    )

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="aliases",
        foreign_keys=[patient_id],
    )

    mpi: Mapped[Optional[MasterPatientIndex]] = relationship(
        "MasterPatientIndex",
        back_populates="aliases",
        foreign_keys=[mpi_id],
    )
