"""
Connector Lifecycle Manager orchestrating lifecycle state transitions and hooks.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.services.integration.connectors.base import (
    BaseConnector,
    ConnectionHealth,
    ConnectorStatus,
    HealthStatus,
)

logger = logging.getLogger(__name__)


class ConnectorLifecycleManager:
    """
    Manages state transitions and execution hooks for hospital connectors:
    DRAFT -> TESTING -> ACTIVE <-> PAUSED -> DEACTIVATED / ERROR
    """

    async def start_connector(self, connector: BaseConnector) -> None:
        """
        Initialize, connect, and transition connector to ACTIVE state.

        :param connector: BaseConnector instance.
        """
        logger.info("Initializing and starting connector %s (%s)", connector.connector_id, connector.config.name)
        await connector.initialize()
        await connector.connect()
        connector._status = ConnectorStatus.ACTIVE
        logger.info("Connector %s successfully started and set to ACTIVE", connector.connector_id)

    async def pause_connector(self, connector: BaseConnector) -> None:
        """
        Pause an active connector without destroying configuration.

        :param connector: BaseConnector instance.
        """
        logger.info("Pausing connector %s (%s)", connector.connector_id, connector.config.name)
        connector._status = ConnectorStatus.PAUSED

    async def resume_connector(self, connector: BaseConnector) -> None:
        """
        Resume a paused connector.

        :param connector: BaseConnector instance.
        """
        logger.info("Resuming connector %s (%s)", connector.connector_id, connector.config.name)
        await connector.connect()
        connector._status = ConnectorStatus.ACTIVE

    async def stop_connector(self, connector: BaseConnector) -> None:
        """
        Gracefully disconnect and deactivate connector.

        :param connector: BaseConnector instance.
        """
        logger.info("Stopping connector %s (%s)", connector.connector_id, connector.config.name)
        await connector.disconnect()
        connector._status = ConnectorStatus.DEACTIVATED

    async def test_and_activate(self, connector: BaseConnector) -> ConnectionHealth:
        """
        Run connectivity test; transition to ACTIVE if healthy, else set ERROR status.

        :param connector: BaseConnector instance.
        :return: ConnectionHealth diagnostic result.
        """
        logger.info("Testing connection for connector %s (%s)", connector.connector_id, connector.config.name)
        connector._status = ConnectorStatus.TESTING
        health = await connector.test_connection()

        if health.status in (HealthStatus.HEALTHY, HealthStatus.DEGRADED):
            connector._status = ConnectorStatus.ACTIVE
            logger.info("Connection test passed for %s; state set to ACTIVE", connector.connector_id)
        else:
            connector._status = ConnectorStatus.ERROR
            logger.warning("Connection test failed for %s (%s); state set to ERROR", connector.connector_id, health.message)

        return health
