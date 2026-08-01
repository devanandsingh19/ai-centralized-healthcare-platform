"""
PatientContactInfo ORM model representing `core.patient_contact_info`.

Stores multi-channel contact endpoints (phone, email, emergency, work phone, fax) per patient.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.patient import Patient


class PatientContactInfo(BaseModel):
    """PatientContactInfo entity in core schema."""

    __tablename__ = "patient_contact_info"
    __table_args__ = {"schema": "core"}

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    contact_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="phone",
        comment="Contact type: phone, email, emergency, work_phone, fax",
    )
    contact_value: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    use_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        default="mobile",
        comment="Use code: mobile, home, work",
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    preferred_time: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Preferred contact window (e.g. morning, afternoon, evening)",
    )

    # ── Relationships ─────────────────────────────────────────
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="contacts",
        foreign_keys=[patient_id],
    )
