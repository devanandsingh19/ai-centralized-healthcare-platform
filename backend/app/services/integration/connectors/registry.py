"""
Connector Registry for discovering, registering, and tracking hospital connector implementation classes.
"""

from __future__ import annotations

import logging
import threading
import uuid
from collections.abc import Callable
from typing import Optional

from app.services.integration.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class ConnectorRegistry:
    """
    Central thread-safe registry tracking available connector implementation classes
    and active instantiated connector objects.
    """

    _instance: Optional[ConnectorRegistry] = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self._classes: dict[str, type[BaseConnector]] = {}
        self._instances: dict[uuid.UUID, BaseConnector] = {}

    @classmethod
    def get_instance(cls) -> ConnectorRegistry:
        """Return global singleton instance of ConnectorRegistry."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def register_class(self, connector_type: str, connector_cls: type[BaseConnector]) -> None:
        """
        Register a BaseConnector implementation class under a connector type key.

        :param connector_type: Unique connector type key (e.g. 'rest_api', 'fhir_r4').
        :param connector_cls: Subclass of BaseConnector.
        """
        if not issubclass(connector_cls, BaseConnector):
            raise TypeError(f"Connector class {connector_cls.__name__} must inherit from BaseConnector")

        with self._lock:
            key = connector_type.lower().strip()
            self._classes[key] = connector_cls
            logger.info("Registered connector type '%s' with class %s", key, connector_cls.__name__)

    def unregister_class(self, connector_type: str) -> None:
        """Unregister a connector implementation class."""
        with self._lock:
            key = connector_type.lower().strip()
            if key in self._classes:
                del self._classes[key]
                logger.info("Unregistered connector type '%s'", key)

    def get_class(self, connector_type: str) -> Optional[type[BaseConnector]]:
        """Retrieve registered BaseConnector subclass by connector type name."""
        key = connector_type.lower().strip()
        return self._classes.get(key)

    def is_registered(self, connector_type: str) -> bool:
        """Check if connector type is registered."""
        key = connector_type.lower().strip()
        return key in self._classes

    def list_registered_types(self) -> list[str]:
        """List all currently registered connector type names."""
        return sorted(list(self._classes.keys()))

    def register_active_instance(self, instance: BaseConnector) -> None:
        """Track an active connector instance by connector_id."""
        with self._lock:
            self._instances[instance.connector_id] = instance
            logger.info("Tracked active connector instance %s (type: %s)", instance.connector_id, instance.connector_type)

    def get_active_instance(self, connector_id: uuid.UUID) -> Optional[BaseConnector]:
        """Retrieve active connector instance by connector_id."""
        return self._instances.get(connector_id)

    def remove_active_instance(self, connector_id: uuid.UUID) -> Optional[BaseConnector]:
        """Remove active connector instance from registry."""
        with self._lock:
            return self._instances.pop(connector_id, None)

    def list_active_instances(self) -> list[BaseConnector]:
        """List all currently active connector instances."""
        return list(self._instances.values())

    def clear(self) -> None:
        """Clear all registered classes and active instances (for testing)."""
        with self._lock:
            self._classes.clear()
            self._instances.clear()


def register_connector(connector_type: str) -> Callable[[type[BaseConnector]], type[BaseConnector]]:
    """
    Decorator for registering concrete BaseConnector classes with the global registry.

    Example:
        @register_connector("rest_api")
        class RestApiConnector(BaseConnector):
            ...
    """

    def decorator(cls: type[BaseConnector]) -> type[BaseConnector]:
        ConnectorRegistry.get_instance().register_class(connector_type, cls)
        return cls

    return decorator
