"""
Pagination Strategy handlers for REST API Connectors.
Supports Page-Limit, Offset-Limit, and Cursor-based pagination patterns.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

from app.services.integration.connectors.rest.config import PaginationType, RestEndpointConfig

logger = logging.getLogger(__name__)


class PaginationStrategy(ABC):
    """Abstract interface for REST pagination strategies."""

    @abstractmethod
    def get_initial_params(self, base_params: dict[str, Any]) -> dict[str, Any]:
        """Return parameters dictionary prepared for initial page request."""
        pass

    @abstractmethod
    def has_next_page(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> bool:
        """Evaluate if additional pages exist."""
        pass

    @abstractmethod
    def get_next_params(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> dict[str, Any]:
        """Return parameters dictionary prepared for next page request."""
        pass

    def extract_records(self, response_json: Any, key: Optional[str] = None) -> list[dict[str, Any]]:
        """Extract records payload list from response JSON."""
        if isinstance(response_json, list):
            return [item for item in response_json if isinstance(item, dict)]

        if isinstance(response_json, dict):
            if key and key in response_json:
                val = response_json[key]
                if isinstance(val, list):
                    return [item for item in val if isinstance(item, dict)]
            # Auto-detect common payload array keys
            for common_key in ("data", "items", "results", "records", "entry"):
                if common_key in response_json and isinstance(response_json[common_key], list):
                    return [item for item in response_json[common_key] if isinstance(item, dict)]
            # If root dict is single record
            return [response_json]

        return []


class NoPagination(PaginationStrategy):
    """No pagination strategy."""

    def get_initial_params(self, base_params: dict[str, Any]) -> dict[str, Any]:
        return dict(base_params)

    def has_next_page(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> bool:
        return False

    def get_next_params(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> dict[str, Any]:
        return current_params


class PageLimitPagination(PaginationStrategy):
    """Page number & limit pagination strategy (e.g. ?page=1&limit=50)."""

    def __init__(self, page_param: str = "page", limit_param: str = "limit", default_limit: int = 50) -> None:
        self.page_param = page_param
        self.limit_param = limit_param
        self.default_limit = default_limit

    def get_initial_params(self, base_params: dict[str, Any]) -> dict[str, Any]:
        params = dict(base_params)
        params.setdefault(self.page_param, 1)
        params.setdefault(self.limit_param, self.default_limit)
        return params

    def has_next_page(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> bool:
        limit = current_params.get(self.limit_param, self.default_limit)
        # If records fetched equals or exceeds limit, additional pages exist
        return len(records) >= limit

    def get_next_params(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> dict[str, Any]:
        next_params = dict(current_params)
        curr_page = int(next_params.get(self.page_param, 1))
        next_params[self.page_param] = curr_page + 1
        return next_params


class OffsetLimitPagination(PaginationStrategy):
    """Offset & limit pagination strategy (e.g. ?offset=0&limit=50)."""

    def __init__(self, offset_param: str = "offset", limit_param: str = "limit", default_limit: int = 50) -> None:
        self.offset_param = offset_param
        self.limit_param = limit_param
        self.default_limit = default_limit

    def get_initial_params(self, base_params: dict[str, Any]) -> dict[str, Any]:
        params = dict(base_params)
        params.setdefault(self.offset_param, 0)
        params.setdefault(self.limit_param, self.default_limit)
        return params

    def has_next_page(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> bool:
        limit = current_params.get(self.limit_param, self.default_limit)
        return len(records) >= limit

    def get_next_params(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> dict[str, Any]:
        next_params = dict(current_params)
        curr_offset = int(next_params.get(self.offset_param, 0))
        limit = int(next_params.get(self.limit_param, self.default_limit))
        next_params[self.offset_param] = curr_offset + limit
        return next_params


class CursorPagination(PaginationStrategy):
    """Cursor or next token pagination strategy (e.g. ?cursor=xyz)."""

    def __init__(self, cursor_param: str = "cursor", next_cursor_key: str = "next_cursor") -> None:
        self.cursor_param = cursor_param
        self.next_cursor_key = next_cursor_key

    def get_initial_params(self, base_params: dict[str, Any]) -> dict[str, Any]:
        return dict(base_params)

    def has_next_page(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> bool:
        if isinstance(response_json, dict):
            next_cursor = response_json.get(self.next_cursor_key)
            return bool(next_cursor)
        return False

    def get_next_params(
        self,
        records: list[dict[str, Any]],
        response_json: dict[str, Any],
        current_params: dict[str, Any],
    ) -> dict[str, Any]:
        next_params = dict(current_params)
        if isinstance(response_json, dict):
            next_cursor = response_json.get(self.next_cursor_key)
            if next_cursor:
                next_params[self.cursor_param] = next_cursor
        return next_params


def create_pagination_strategy(endpoint_config: RestEndpointConfig) -> PaginationStrategy:
    """Factory helper to create PaginationStrategy for an endpoint."""
    ptype = endpoint_config.pagination_type
    if ptype == PaginationType.PAGE_LIMIT:
        return PageLimitPagination(
            page_param=endpoint_config.page_param,
            limit_param=endpoint_config.limit_param,
        )
    elif ptype == PaginationType.OFFSET_LIMIT:
        return OffsetLimitPagination(
            offset_param=endpoint_config.offset_param,
            limit_param=endpoint_config.limit_param,
        )
    elif ptype == PaginationType.CURSOR:
        return CursorPagination(
            cursor_param=endpoint_config.cursor_param,
            next_cursor_key=endpoint_config.next_cursor_key or "next_cursor",
        )
    return NoPagination()
