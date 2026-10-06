"""
Utility functions and helpers.

Contains cross-cutting utilities used across modules:
- Pagination utilities and query execution
- Database query filtering and sorting optimization
"""

from app.utils.db_query import (
    apply_soft_delete_filter,
    apply_sorting,
    build_ilike_filter,
)
from app.utils.pagination import (
    PaginationParams,
    build_paginated_response,
    paginate_query,
)

__all__ = [
    "PaginationParams",
    "paginate_query",
    "build_paginated_response",
    "apply_soft_delete_filter",
    "apply_sorting",
    "build_ilike_filter",
]
