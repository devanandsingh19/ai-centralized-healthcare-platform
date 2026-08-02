"""
Vaccine ORM model representing `core.vaccines`.

Master catalog lookup for vaccines and biological immunizing agents.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.immunization import Immunization


class Vaccine(BaseModel):
    """Vaccine entity representing master vaccine reference catalog in core schema."""

    __tablename__ = "vaccines"
    __table_args__ = {"schema": "core"}

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Vaccine code (CVX, CPT, or unique code)",
    )
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    trade_name: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )
    target_disease: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    manufacturer: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )
    dose_quantity: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Standard dose quantity (e.g. '0.5 mL')",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    immunizations: Mapped[list[Immunization]] = relationship(
        "Immunization",
        back_populates="vaccine",
    )
