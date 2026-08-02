"""
ObservationReferenceRange ORM model representing `core.observation_reference_ranges`.

Reference range benchmarks for clinical observation parameters.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import CheckConstraint, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class ObservationReferenceRange(BaseModel):
    """ObservationReferenceRange entity representing benchmark ranges in core schema."""

    __tablename__ = "observation_reference_ranges"
    __table_args__ = (
        CheckConstraint(
            "gender IS NULL OR gender IN ('male', 'female', 'other', 'all')",
            name="ck_obs_ref_ranges_gender",
        ),
        {"schema": "core"},
    )

    observation_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="LOINC or custom observation code",
    )
    observation_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    unit: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    low_val: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
    )
    high_val: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
    )
    critical_low_val: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
    )
    critical_high_val: Mapped[Optional[float]] = mapped_column(
        Numeric(18, 6),
        nullable=True,
    )
    gender: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default="all",
        comment="Gender applicability: male, female, other, all",
    )
    age_min: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Minimum age in years",
    )
    age_max: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Maximum age in years",
    )
    range_text: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
        comment="Human-readable reference range text",
    )
