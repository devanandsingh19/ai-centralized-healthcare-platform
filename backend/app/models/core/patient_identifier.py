"""
PatientIdentifier ORM model representing `core.patient_identifiers`.

Maps hospital-specific patient MRNs / identifiers to Patient and Master Patient Index (EUPID).
Allows multiple hospital identifiers (Hospital A -> PAT12345, Hospital B -> MRN98765, Hospital C -> ABC456)
to map to one Enterprise Patient ID.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.master_patient_index import MasterPatientIndex
    from app.models.core.patient import Patient
    from app.models.integration.organization import Organization


class PatientIdentifier(BaseModel):
    """PatientIdentifier entity mapping hospital MRNs to Master Patient Index."""

    __tablename__ = "patient_identifiers"
    __table_args__ = (
        UniqueConstraint(
            "hospital_id",
            "identifier_type",
            "identifier_value",
            name="uq_patient_identifiers_hospital_type_value",
        ),
        {"schema": "core"},
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mpi_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.master_patient_index.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    identifier_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="MRN",
        comment="Identifier type: MRN, SSN, NATIONAL_ID, PASSPORT",
    )
    identifier_value: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )
    issuing_authority: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="identifiers",
        foreign_keys=[patient_id],
    )

    mpi: Mapped[MasterPatientIndex] = relationship(
        "MasterPatientIndex",
        back_populates="identifiers",
        foreign_keys=[mpi_id],
    )

    hospital: Mapped[Organization] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
