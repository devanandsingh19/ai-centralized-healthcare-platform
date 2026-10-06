"""
Database Query and Filtering Optimization Utilities.

Sprint 8 Architecture Optimization:
Provides reusable query building utilities:
- Automatic soft-delete filtering
- Safe sorting order applications
- Standard text search filter building
- Entity eager-load option composers
"""

from __future__ import annotations

from typing import Any, Sequence
from sqlalchemy import Select, asc, desc, or_
from sqlalchemy.orm import InstrumentedAttribute


def apply_soft_delete_filter(statement: Select, model: Any) -> Select:
    """
    Apply is_deleted == False filter if model supports soft delete.

    Args:
        statement: SQLAlchemy Select query
        model: Model class to check for is_deleted attribute

    Returns:
        Select: Modified query statement
    """
    if hasattr(model, "is_deleted"):
        return statement.where(model.is_deleted.is_(False))
    return statement


def apply_sorting(
    statement: Select,
    model: Any,
    sort_by: str | None,
    sort_order: str = "asc",
    default_sort_attr: str = "created_at",
    default_order: str = "desc",
) -> Select:
    """
    Safely apply column sorting to query with injection-safe attribute resolution.

    Args:
        statement: SQLAlchemy Select query
        model: Target model class
        sort_by: Column name to sort by
        sort_order: 'asc' or 'desc'
        default_sort_attr: Fallback column if sort_by is empty or invalid
        default_order: Fallback order ('asc' or 'desc')

    Returns:
        Select: Sorted query statement
    """
    target_attr_name = sort_by or default_sort_attr
    target_order = sort_order.lower() if sort_by else default_order.lower()

    attr = getattr(model, target_attr_name, None)
    if attr is None or not isinstance(attr, InstrumentedAttribute):
        attr = getattr(model, default_sort_attr, None)

    if attr is not None:
        direction = desc if target_order == "desc" else asc
        statement = statement.order_by(direction(attr))

    return statement


def build_ilike_filter(columns: Sequence[InstrumentedAttribute], search_term: str):
    """
    Construct a case-insensitive ILIKE/LIKE OR clause across specified string columns.

    Args:
        columns: Sequence of string attributes (e.g., [Patient.first_name, Patient.last_name])
        search_term: Search query text

    Returns:
        SQLAlchemy BinaryExpression: Filter expression suitable for statement.where()
    """
    cleaned = f"%{search_term.strip()}%"
    conditions = [col.ilike(cleaned) for col in columns]
    return or_(*conditions)
