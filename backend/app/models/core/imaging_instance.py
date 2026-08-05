"""
ImagingInstance ORM model representing `core.imaging_instances`.

Single image slice / frame file reference metadata within a series.
Note: Stores file storage references only (no DICOM image processing or pixel manipulation).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, CheckConstraint, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.imaging_series import ImagingSeries


class ImagingInstance(BaseModel):
    """Medical imaging instance / slice metadata entity."""

    __tablename__ = "imaging_instances"
    __table_args__ = (
        CheckConstraint(
            "instance_number >= 1",
            name="ck_imaging_instances_number",
        ),
        CheckConstraint(
            "file_size_bytes >= 0",
            name="ck_imaging_instances_file_size",
        ),
        {"schema": "core"},
    )

    series_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.imaging_series.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sop_instance_uid: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique DICOM Service Object Pair (SOP) Instance UID",
    )
    instance_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        index=True,
        comment="Slice / frame number in series",
    )
    file_reference: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Storage file URI or path reference e.g. s3://pacs-bucket/2026/08/slice_001.dcm (File Reference)",
    )
    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="application/dicom",
        comment="MIME type e.g. application/dicom, image/png",
    )
    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=0,
        comment="File size in bytes",
    )
    image_position: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="DICOM Image Position Patient (x, y, z) coordinates",
    )
    slice_thickness: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Slice thickness in mm",
    )

    # Relationships
    series: Mapped[ImagingSeries] = relationship(
        "ImagingSeries",
        back_populates="instances",
    )
