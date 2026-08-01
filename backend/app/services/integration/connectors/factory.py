"""
Connector Factory for instantiating concrete hospital connectors based on configuration.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.services.integration.connectors.base import BaseConnector, ConnectorConfig
from app.services.integration.connectors.registry import ConnectorRegistry

logger = logging.getLogger(__name__)


class ConnectorFactory:
    """
    Factory responsible for instantiating concrete BaseConnector subclasses
    using the ConnectorRegistry and a validated ConnectorConfig.
    """

    def __init__(self, registry: Optional[ConnectorRegistry] = None) -> None:
        self._registry = registry or ConnectorRegistry.get_instance()

    def create_connector(
        self,
        config: ConnectorConfig,
        track_instance: bool = True,
    ) -> BaseConnector:
        """
        Create and return an initialized BaseConnector subclass instance.

        :param config: Validated ConnectorConfig payload.
        :param track_instance: If True, auto-register created instance in the ConnectorRegistry.
        :return: Instantiated BaseConnector instance.
        :raises ValueError: If connector type is not registered.
        """
        connector_type = config.connector_type.lower().strip()
        connector_cls = self._registry.get_class(connector_type)

        if connector_cls is None:
            registered_types = ", ".join(self._registry.list_registered_types()) or "none"
            raise ValueError(
                f"Unsupported connector type '{connector_type}'. "
                f"Currently registered types: [{registered_types}]"
            )

        logger.info(
            "Creating connector instance '%s' (ID: %s, type: %s)",
            config.name,
            config.connector_id,
            connector_type,
        )
        instance = connector_cls(config)

        if track_instance:
            self._registry.register_active_instance(instance)

        return instance
