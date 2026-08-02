"""
EncounterParticipant ORM model representing `core.encounter_participants`.

Tracks practitioners and individuals participating in a clinical encounter.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.security.user import User


class EncounterParticipant(BaseModel):
    """EncounterParticipant entity representing encounter participants in core schema."""

    __tablename__ = "encounter_participants"
    __table_args__ = {"schema": "core"}

    encounter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    participant_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="primary_provider",
        index=True,
        comment="Type: primary_provider, secondary_provider, consultant, admitting_physician, discharging_physician, nurse, translator, emergency_contact",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
    )
    start_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    end_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="participants",
    )
    user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[user_id],
    )
