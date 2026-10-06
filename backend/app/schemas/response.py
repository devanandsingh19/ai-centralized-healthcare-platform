"""
Standardized API Response Schemas.

Sprint 8 Architecture Optimization:
Provides uniform, generic response models for API endpoints:
- StandardResponse[T]: Single resource or status response envelope
- PaginatedResponse[T]: Paginated collection envelope with detailed pagination metadata
- ErrorResponse: Consistent error details envelope
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginationMetadata(BaseModel):
    """Metadata describing a paginated collection."""

    model_config = ConfigDict(frozen=True)

    page: int = Field(ge=1, description="Current 1-indexed page number")
    page_size: int = Field(ge=1, description="Number of items per page")
    total_items: int = Field(ge=0, description="Total count of items across all pages")
    total_pages: int = Field(ge=0, description="Total number of available pages")
    has_next: bool = Field(description="Whether a subsequent page exists")
    has_previous: bool = Field(description="Whether a preceding page exists")

    @classmethod
    def create(cls, page: int, page_size: int, total_items: int) -> PaginationMetadata:
        """Calculate total pages and navigation flags."""
        total_pages = math.ceil(total_items / page_size) if page_size > 0 else 0
        return cls(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )


class StandardResponse(BaseModel, Generic[T]):
    """Standard generic wrapper envelope for API responses."""

    model_config = ConfigDict(from_attributes=True)

    success: bool = Field(default=True, description="Indicates whether the request was successful")
    message: Optional[str] = Field(default=None, description="Human-readable status summary")
    data: Optional[T] = Field(default=None, description="Primary payload data")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="UTC timestamp of response generation",
    )
    correlation_id: Optional[str] = Field(
        default=None, description="Distributed correlation tracking identifier"
    )


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard generic envelope for paginated collection endpoints."""

    model_config = ConfigDict(from_attributes=True)

    success: bool = Field(default=True, description="Indicates whether the request was successful")
    message: Optional[str] = Field(default=None, description="Human-readable status summary")
    data: list[T] = Field(default_factory=list, description="List of items for the requested page")
    pagination: PaginationMetadata = Field(description="Pagination cursor metadata")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="UTC timestamp of response generation",
    )
    correlation_id: Optional[str] = Field(
        default=None, description="Distributed correlation tracking identifier"
    )


def create_standard_response(
    data: Optional[Any] = None,
    message: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> StandardResponse[Any]:
    """Helper factory function to create a StandardResponse."""
    return StandardResponse(
        success=True,
        data=data,
        message=message,
        correlation_id=correlation_id,
    )


def create_paginated_response(
    items: list[Any],
    total_items: int,
    page: int,
    page_size: int,
    message: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> PaginatedResponse[Any]:
    """Helper factory function to create a PaginatedResponse."""
    pagination = PaginationMetadata.create(page=page, page_size=page_size, total_items=total_items)
    return PaginatedResponse(
        success=True,
        data=items,
        pagination=pagination,
        message=message,
        correlation_id=correlation_id,
    )
