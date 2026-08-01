"""
File Integration Connector for CSV, Excel, JSON, and XML File Ingestion.
"""

import logging
import os
import time
from typing import Any, Optional

from app.services.integration.connectors.base import (
    BaseConnector,
    ConnectionHealth,
    ConnectorConfig,
    ConnectorStatus,
    HealthStatus,
)
from app.services.integration.connectors.file.config import FileConnectorConfig, FileFormat
from app.services.integration.connectors.file.duplicates import DuplicateDetector
from app.services.integration.connectors.file.history import ImportHistoryTracker
from app.services.integration.connectors.file.parsers import get_parser_for_format
from app.services.integration.connectors.registry import register_connector

logger = logging.getLogger(__name__)


@register_connector("csv_import")
@register_connector("excel_import")
@register_connector("json_import")
@register_connector("xml_import")
class FileConnector(BaseConnector):
    """
    Hospital Integration Engine File Connector.

    Supports CSV, Excel, JSON, and XML file ingestion.
    Provides automatic schema detection, character encoding detection, batch import,
    import history metrics, duplicate record detection, and progress tracking.
    """

    def __init__(self, config: ConnectorConfig) -> None:
        super().__init__(config)
        self.file_config = self._parse_file_config(config.connection_config, config.connector_type)
        self.parser = get_parser_for_format(self.file_config.file_format)
        self.duplicate_detector = DuplicateDetector(self.file_config.duplicate_config)
        self.history_tracker = ImportHistoryTracker(file_name=self.file_config.file_path or "stream")

    def _parse_file_config(self, raw_connection_config: dict[str, Any], connector_type: str) -> FileConnectorConfig:
        """Parse raw connection dictionary into validated FileConnectorConfig."""
        payload = dict(raw_connection_config)
        if "file_format" not in payload:
            fmt_map = {
                "csv_import": FileFormat.CSV,
                "excel_import": FileFormat.EXCEL,
                "json_import": FileFormat.JSON,
                "xml_import": FileFormat.XML,
            }
            payload["file_format"] = fmt_map.get(connector_type, FileFormat.CSV)
        return FileConnectorConfig(**payload)

    async def initialize(self) -> None:
        """Validate configuration and prepare file connector."""
        logger.info("Initializing file connector '%s' (format: %s)", self.connector_id, self.file_config.file_format.value)
        self._status = ConnectorStatus.DRAFT

    async def connect(self) -> None:
        """Verify access to file target or stream source."""
        logger.info("Connecting file connector %s", self.connector_id)
        if self.file_config.file_path and not os.path.exists(self.file_config.file_path):
            logger.warning("Configured file path '%s' does not exist yet.", self.file_config.file_path)

        self._status = ConnectorStatus.ACTIVE

    async def disconnect(self) -> None:
        """Release file handles or stream state."""
        logger.info("Disconnecting file connector %s", self.connector_id)
        self._status = ConnectorStatus.DEACTIVATED

    def _get_content_bytes(self, params: Optional[dict[str, Any]]) -> bytes:
        """Resolve file bytes from parameters or configured file path."""
        params = params or {}
        if "file_content" in params:
            content = params["file_content"]
            if isinstance(content, str):
                return content.encode("utf-8")
            if isinstance(content, bytes):
                return content

        file_path = params.get("file_path") or self.file_config.file_path
        if file_path and os.path.exists(file_path):
            with open(file_path, "rb") as f:
                return f.read()

        # Fallback sample bytes if no file passed
        return b""

    async def fetch_data(self, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        """
        Extract and parse records from file payload or path with batching, deduplication, and progress tracking.

        :param params: Optional dict containing 'file_content' (bytes/str) or 'file_path'.
        :return: List of clean extracted record dictionaries.
        """
        content = self._get_content_bytes(params)
        if not content:
            logger.info("No content provided to FileConnector %s", self.connector_id)
            return []

        all_clean_records: list[dict[str, Any]] = []
        self.history_tracker.start_job()

        try:
            for batch in self.parser.parse_batches(content, self.file_config):
                clean_batch, dup_count = self.duplicate_detector.process_records(batch)
                all_clean_records.extend(clean_batch)
                self.history_tracker.update_batch_progress(
                    batch_success=len(clean_batch),
                    batch_failed=0,
                    batch_duplicates=dup_count,
                )

            self.history_tracker.complete_job()
            return all_clean_records

        except Exception as exc:
            self.history_tracker.fail_job(str(exc))
            raise

    async def test_connection(self) -> ConnectionHealth:
        """Execute diagnostic health check on file connector and parser."""
        start = time.perf_counter()
        try:
            sample_content = b"header1,header2\nval1,val2\n"
            schema = self.parser.detect_schema(sample_content, self.file_config)
            latency_ms = (time.perf_counter() - start) * 1000.0

            return ConnectionHealth(
                status=HealthStatus.HEALTHY,
                latency_ms=max(latency_ms, 0.1),
                message=f"File connector format '{self.file_config.file_format.value}' parser operational",
                details={
                    "format": self.file_config.file_format.value,
                    "file_path": self.file_config.file_path,
                    "encoding": self.file_config.encoding.value,
                    "sample_schema_columns": schema.total_columns,
                },
            )
        except Exception as exc:
            logger.warning("File connector test_connection failed for %s: %s", self.connector_id, exc)
            return ConnectionHealth(
                status=HealthStatus.UNREACHABLE,
                latency_ms=0.0,
                message=f"File connector error: {str(exc)}",
                details={"error": str(exc)},
            )


@register_connector("csv_import")
class CsvImportConnector(FileConnector):
    """CSV File Import Connector subclass."""

    pass


@register_connector("excel_import")
class ExcelImportConnector(FileConnector):
    """Excel File Import Connector subclass."""

    pass


@register_connector("json_import")
class JsonImportConnector(FileConnector):
    """JSON File Import Connector subclass."""

    pass


@register_connector("xml_import")
class XmlImportConnector(FileConnector):
    """XML File Import Connector subclass."""

    pass
