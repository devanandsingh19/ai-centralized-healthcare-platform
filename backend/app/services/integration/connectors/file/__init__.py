"""
Hospital Integration Engine File Connectors Subpackage.
"""

from app.services.integration.connectors.file.config import (
    BatchImportConfig,
    DetectedSchema,
    DuplicateDetectionConfig,
    DuplicateStrategy,
    EncodingType,
    FileConnectorConfig,
    FileFormat,
    SchemaField,
)
from app.services.integration.connectors.file.connector import (
    CsvImportConnector,
    ExcelImportConnector,
    FileConnector,
    JsonImportConnector,
    XmlImportConnector,
)
from app.services.integration.connectors.file.duplicates import DuplicateDetector
from app.services.integration.connectors.file.encoding import EncodingDetector
from app.services.integration.connectors.file.history import (
    ImportHistoryTracker,
    ImportJobProgress,
    ImportStatus,
)
from app.services.integration.connectors.file.parsers import (
    BaseFileParser,
    CsvFileParser,
    ExcelFileParser,
    JsonFileParser,
    XmlFileParser,
    get_parser_for_format,
)
from app.services.integration.connectors.file.schema import SchemaDetector

__all__ = [
    "BaseFileParser",
    "BatchImportConfig",
    "CsvFileParser",
    "CsvImportConnector",
    "DetectedSchema",
    "DuplicateDetectionConfig",
    "DuplicateDetector",
    "DuplicateStrategy",
    "EncodingDetector",
    "EncodingType",
    "ExcelFileParser",
    "ExcelImportConnector",
    "FileConnector",
    "FileConnectorConfig",
    "FileFormat",
    "ImportHistoryTracker",
    "ImportJobProgress",
    "ImportStatus",
    "JsonFileParser",
    "JsonImportConnector",
    "SchemaDetector",
    "SchemaField",
    "XmlFileParser",
    "XmlImportConnector",
    "get_parser_for_format",
]
