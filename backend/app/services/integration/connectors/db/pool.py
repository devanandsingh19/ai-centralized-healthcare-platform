"""
Database Connection Pool Abstraction and Management.
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Optional, Union

from app.services.integration.connectors.db.config import (
    ConnectionPoolConfig,
    DatabaseConnectorConfig,
)
from app.services.integration.connectors.db.dialects import DatabaseDialectStrategy

logger = logging.getLogger(__name__)


class DatabaseConnectionHandle(ABC):
    """Abstract database connection handle wrapper enforcing read-only constraints."""

    def __init__(self, connection_id: str, is_read_only: bool = True) -> None:
        self.connection_id = connection_id
        self.is_read_only = is_read_only
        self.created_at = time.time()
        self.last_used_at = time.time()
        self.in_use = False

    @abstractmethod
    async def ping(self, ping_query: str) -> float:
        """
        Execute a ping query on connection to measure latency.

        :return: Latency in milliseconds.
        """
        pass

    @abstractmethod
    async def execute_read(self, sql: str, params: Optional[Union[dict[str, Any], tuple]] = None) -> list[dict[str, Any]]:
        """
        Execute a parameterized read-only SELECT query.

        :return: List of row dictionary records.
        """
        pass


class MockDatabaseConnectionHandle(DatabaseConnectionHandle):
    """Mock database connection handle for unit testing and framework operations."""

    def __init__(self, connection_id: str, dialect_strategy: DatabaseDialectStrategy, is_read_only: bool = True) -> None:
        super().__init__(connection_id, is_read_only)
        self.dialect_strategy = dialect_strategy
        self.mock_data_store: list[dict[str, Any]] = [
            {"id": "PAT-1001", "name": "Alice Smith", "dob": "1985-04-12", "updated_at": "2026-08-01T10:00:00Z"},
            {"id": "PAT-1002", "name": "Bob Jones", "dob": "1990-09-20", "updated_at": "2026-08-01T11:00:00Z"},
            {"id": "PAT-1003", "name": "Charlie Brown", "dob": "1978-01-05", "updated_at": "2026-08-01T12:00:00Z"},
        ]

    async def ping(self, ping_query: str) -> float:
        start = time.perf_counter()
        await asyncio.sleep(0.005)  # Simulate 5ms network latency
        self.last_used_at = time.time()
        latency_ms = (time.perf_counter() - start) * 1000.0
        return max(latency_ms, 0.1)

    async def execute_read(self, sql: str, params: Optional[Union[dict[str, Any], tuple]] = None) -> list[dict[str, Any]]:
        self.last_used_at = time.time()
        # Return mock records for data fetching verification
        return list(self.mock_data_store)


class DatabaseConnectionPool(ABC):
    """
    Abstract Connection Pool interface for Database Connectors.
    Manages connection lifecycle, min/max pool sizing, acquire/release, and health.
    """

    def __init__(self, config: DatabaseConnectorConfig, dialect_strategy: DatabaseDialectStrategy) -> None:
        self.config = config
        self.pool_config: ConnectionPoolConfig = config.pool_config
        self.dialect_strategy = dialect_strategy
        self._is_initialized = False
        self._is_closed = False

    @property
    def is_initialized(self) -> bool:
        return self._is_initialized

    @property
    def is_closed(self) -> bool:
        return self._is_closed

    @abstractmethod
    async def initialize(self) -> None:
        """Pre-allocate minimum connections and initialize pool resources."""
        pass

    @abstractmethod
    async def acquire(self) -> DatabaseConnectionHandle:
        """Acquire a connection handle from the pool."""
        pass

    @abstractmethod
    async def release(self, handle: DatabaseConnectionHandle) -> None:
        """Return a connection handle back to the pool."""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Close all connections and terminate pool handles."""
        pass

    @abstractmethod
    def get_stats(self) -> dict[str, Any]:
        """Return active pool statistics (pool_size, active_connections, idle_connections)."""
        pass


class MockDatabaseConnectionPool(DatabaseConnectionPool):
    """Concrete Connection Pool implementation for testing and isolated database execution."""

    def __init__(self, config: DatabaseConnectorConfig, dialect_strategy: DatabaseDialectStrategy) -> None:
        super().__init__(config, dialect_strategy)
        self._handles: list[MockDatabaseConnectionHandle] = []
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        async with self._lock:
            if self._is_initialized:
                return
            for i in range(self.pool_config.min_size):
                handle_id = f"{self.config.dialect.value}-conn-{i+1}"
                handle = MockDatabaseConnectionHandle(
                    connection_id=handle_id,
                    dialect_strategy=self.dialect_strategy,
                    is_read_only=self.config.read_only,
                )
                self._handles.append(handle)
            self._is_initialized = True
            self._is_closed = False
            logger.info("Initialized %s connection pool with %d handles", self.config.dialect.value, len(self._handles))

    async def acquire(self) -> DatabaseConnectionHandle:
        if not self._is_initialized or self._is_closed:
            raise RuntimeError("Connection pool is not initialized or has been closed.")

        async with self._lock:
            # Find an available idle handle
            for handle in self._handles:
                if not handle.in_use:
                    handle.in_use = True
                    return handle

            # Create new handle if below max_size
            if len(self._handles) < self.pool_config.max_size:
                handle_id = f"{self.config.dialect.value}-conn-{len(self._handles)+1}"
                handle = MockDatabaseConnectionHandle(
                    connection_id=handle_id,
                    dialect_strategy=self.dialect_strategy,
                    is_read_only=self.config.read_only,
                )
                handle.in_use = True
                self._handles.append(handle)
                return handle

            raise TimeoutError("Connection pool capacity exhausted. No available connections.")

    async def release(self, handle: DatabaseConnectionHandle) -> None:
        async with self._lock:
            handle.in_use = False
            handle.last_used_at = time.time()

    async def close(self) -> None:
        async with self._lock:
            self._handles.clear()
            self._is_closed = True
            self._is_initialized = False
            logger.info("Closed connection pool for %s", self.config.dialect.value)

    def get_stats(self) -> dict[str, Any]:
        total = len(self._handles)
        active = sum(1 for h in self._handles if h.in_use)
        idle = total - active
        return {
            "total_connections": total,
            "active_connections": active,
            "idle_connections": idle,
            "min_size": self.pool_config.min_size,
            "max_size": self.pool_config.max_size,
        }
