"""
Pagination Utilities and Query Helpers.

Sprint 8 Architecture Optimization:
Provides reusable pagination query parameters, offset calculation,
and standardized execution helpers for SQLAlchemy AsyncSession queries.
"""

from __future__ import annotations

import math
from typing import Any, Generic, Sequence, TypeVar
from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.response import PaginatedResponse, PaginationMetadata, create_paginated_response

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Query parameter validator and calculation container for pagination."""

    page: int = Field(default=1, ge=1, description="Page number, 1-indexed")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page (max 100)")

    @property
    def offset(self) -> int:
        """Calculate SQL OFFSET from 1-indexed page."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """SQL LIMIT is identical to page_size."""
        return self.page_size


async def paginate_query(
    session: AsyncSession,
    statement: Select,
    params: PaginationParams,
    count_statement: Select | None = None,
) -> tuple[Sequence[Any], int]:
    """
    Execute a paginated query returning items and the total matching count.

    Args:
        session: Active SQLAlchemy AsyncSession
        statement: Base SQLAlchemy SELECT statement (without LIMIT/OFFSET)
        params: Validated PaginationParams
        count_statement: Optional custom COUNT statement. If not provided,
                         subquery count of statement is automatically computed.

    Returns:
        tuple[Sequence[Any], int]: (items, total_count)
    """
    # 1. Total count query
    if count_statement is None:
        subquery = statement.order_by(None).subquery()
        count_query = select(func.count()).select_from(subquery)
    else:
        count_query = count_statement

    count_result = await session.execute(count_query)
    total_count = count_result.scalar_one()

    # 2. Paginated items query
    paginated_stmt = statement.offset(params.offset).limit(params.limit)
    items_result = await session.execute(paginated_stmt)
    items = items_result.scalars().all()

    return items, total_count


def build_paginated_response(
    items: list[Any],
    total_count: int,
    params: PaginationParams,
    message: str | None = None,
    correlation_id: str | None = None,
) -> PaginatedResponse[Any]:
    """Helper to build standard PaginatedResponse from items and PaginationParams."""
    return create_paginated_response(
        items=items,
        total_items=total_count,
        page=params.page,
        page_size=params.page_size,
        message=message,
        correlation_id=correlation_id,
    )
