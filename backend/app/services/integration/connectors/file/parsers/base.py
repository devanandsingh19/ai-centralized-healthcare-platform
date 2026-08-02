"""
Abstract Base Contract for Reusable File Parsers.
"""

from abc import ABC, abstractmethod
from collections.abc import Generator
from typing import Any

from app.services.integration.connectors.file.config import DetectedSchema, FileConnectorConfig


class BaseFileParser(ABC):
    """
    Abstract Base Class for reusable tabular and structured file format parsers.
    Decoupled from connector lifecycle for standalone parser reuse.
    """

    @abstractmethod
    def detect_schema(self, content: bytes, config: FileConnectorConfig) -> DetectedSchema:
        """
        Detect and infer schema metadata from file contents.

        :param content: Raw file bytes or string payload.
        :param config: FileConnectorConfig options.
        :return: DetectedSchema instance.
        """
        pass

    @abstractmethod
    def parse_records(self, content: bytes, config: FileConnectorConfig) -> list[dict[str, Any]]:
        """
        Parse raw file bytes into a list of record dictionary objects.

        :param content: Raw file bytes.
        :param config: FileConnectorConfig options.
        :return: List of record dictionary objects.
        """
        pass

    @abstractmethod
    def parse_batches(
        self, content: bytes, config: FileConnectorConfig
    ) -> Generator[list[dict[str, Any]], None, None]:
        """
        Parse raw file bytes yielding records in batch chunks of size batch_config.batch_size.

        :param content: Raw file bytes.
        :param config: FileConnectorConfig options.
        :return: Generator yielding lists of record dictionaries per batch.
        """
        pass
