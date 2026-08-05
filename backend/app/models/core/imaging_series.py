"""
ImagingSeries ORM model representing `core.imaging_series`.

Imaging series acquired within a study (e.g., axial slices, coronal views).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.imaging_instance import ImagingInstance
    from app.models.core.imaging_study import ImagingStudy


class ImagingSeries(BaseModel):
    """Medical imaging series entity."""

    __tablename__ = "imaging_series"
    __table_args__ = (
        CheckConstraint(
            "series_number >= 1",
            name="ck_imaging_series_number",
        ),
        CheckConstraint(
            "number_of_instances >= 0",
            name="ck_imaging_series_num_instances",
        ),
        {"schema": "core"},
    )

    study_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.imaging_studies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    series_instance_uid: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique DICOM/HL7 Series Instance UID",
    )
    series_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        index=True,
        comment="Sequential series number within study",
    )
    modality: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
        comment="Modality for this series e.g. CT, MRI, X-Ray, Ultrasound, PET, ECG",
    )
    series_description: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Series description e.g. Axial 5mm, Sagittal T1",
    )
    body_part_examined: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    protocol_name: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
        comment="Acquisition protocol name",
    )
    number_of_instances: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total instances/frames in this series",
    )

    # Relationships
    study: Mapped[ImagingStudy] = relationship(
        "ImagingStudy",
        back_populates="series",
    )
    instances: Mapped[list[ImagingInstance]] = relationship(
        "ImagingInstance",
        back_populates="series",
        cascade="all, delete-orphan",
    )
