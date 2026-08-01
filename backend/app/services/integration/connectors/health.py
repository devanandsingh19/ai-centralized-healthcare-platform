"""
Connector Health Checker evaluating connectivity diagnostics, latency, and error limits.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.services.integration.connectors.base import (
    BaseConnector,
    ConnectionHealth,
    HealthStatus,
)

logger = logging.getLogger(__name__)


class ConnectorHealthChecker:
    """
    Evaluates connection health, monitors latency, tracks error counts,
    and returns aggregated diagnostic reports for hospital connectors.
    """

    async def check_health(self, connector: BaseConnector) -> ConnectionHealth:
        """
        Execute connectivity test on a single connector and return health assessment.

        :param connector: Target BaseConnector instance.
        :return: ConnectionHealth metrics.
        """
        try:
            health = await connector.test_connection()
            logger.info(
                "Health check for connector %s (%s): %s (latency: %.2f ms)",
                connector.connector_id,
                connector.config.name,
                health.status.value,
                health.latency_ms,
            )
            return health
        except Exception as exc:
            logger.error("Health check execution error on connector %s: %s", connector.connector_id, exc)
            return ConnectionHealth(
                status=HealthStatus.UNREACHABLE,
                latency_ms=0.0,
                message=f"Health check exception: {exc}",
                details={"error": str(exc)},
            )

    async def check_all_health(
        self,
        connectors: list[BaseConnector],
    ) -> dict[str, ConnectionHealth]:
        """
        Perform health check on a list of connector instances in parallel or sequence.

        :param connectors: List of BaseConnector instances.
        :return: Dictionary mapping connector_id string to ConnectionHealth.
        """
        results: dict[str, ConnectionHealth] = {}
        for connector in connectors:
            results[str(connector.connector_id)] = await self.check_health(connector)
        return results

    @staticmethod
    def evaluate_health_metrics(
        latency_ms: float,
        error_count: int,
        error_threshold: int,
    ) -> HealthStatus:
        """
        Evaluate health state according to latency and error counters.

        :param latency_ms: Connection response latency in milliseconds.
        :param error_count: Current accumulated error count.
        :param error_threshold: Maximum allowed error threshold.
        :return: HealthStatus state.
        """
        if error_count >= error_threshold:
            return HealthStatus.UNHEALTHY
        elif error_count > (error_threshold * 0.5) or latency_ms > 5000.0:
            return HealthStatus.DEGRADED
        return HealthStatus.HEALTHY
