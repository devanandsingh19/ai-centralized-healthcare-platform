"""
ObservationCategory ORM model representing `core.observation_categories`.

Master lookup for classification categories of clinical observations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.observation import Observation


class ObservationCategory(BaseModel):
    """ObservationCategory entity representing observation categories in core schema."""

    __tablename__ = "observation_categories"
    __table_args__ = {"schema": "core"}

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Category code (e.g. vital_signs, exam, procedure, social_history, survey, custom)",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    observations: Mapped[list[Observation]] = relationship(
        "Observation",
        back_populates="category_obj",
    )
