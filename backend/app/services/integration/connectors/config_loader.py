"""
Connector Configuration Loader for parsing, validating, and preparing connector settings.
"""

from __future__ import annotations

import logging
import uuid
from abc import ABC, abstractmethod
from typing import Any, Optional

from app.services.integration.connectors.base import ConnectorConfig

logger = logging.getLogger(__name__)


class AbstractConfigLoader(ABC):
    """Abstract interface for loading and parsing connector configuration."""

    @abstractmethod
    async def load_config(self, connector_id: uuid.UUID) -> ConnectorConfig:
        """Load and return ConnectorConfig for specified connector_id."""
        pass

    @abstractmethod
    def parse_dict(self, data: dict[str, Any]) -> ConnectorConfig:
        """Parse raw dictionary into validated ConnectorConfig payload."""
        pass


class ConnectorConfigLoader(AbstractConfigLoader):
    """
    Default connector configuration loader supporting dictionary parsing
    and schema validation.
    """

    def parse_dict(self, data: dict[str, Any]) -> ConnectorConfig:
        """
        Parse raw payload dict into validated ConnectorConfig instance.

        :param data: Input dictionary containing connector fields.
        :return: ConnectorConfig object.
        """
        logger.debug("Parsing connector configuration dictionary for connector_id: %s", data.get("connector_id"))
        return ConnectorConfig.model_validate(data)

    async def load_config(self, connector_id: uuid.UUID) -> ConnectorConfig:
        """
        Stub method for loading connector configuration asynchronously from database or vault.

        :param connector_id: Connector UUID.
        :return: ConnectorConfig instance.
        """
        raise NotImplementedError("Asynchronous database configuration loading to be wired with ORM repository.")
