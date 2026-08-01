"""
File Connector Configuration Schemas and Enums.
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class FileFormat(str, Enum):
    """Supported file formats for data ingestion."""

    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"
    XML = "xml"


class EncodingType(str, Enum):
    """Supported text file encoding types."""

    AUTO = "auto"
    UTF8 = "utf-8"
    UTF8_BOM = "utf-8-sig"
    UTF16 = "utf-16"
    ASCII = "ascii"
    ISO8859_1 = "iso-8859-1"
    WINDOWS1252 = "windows-1252"


class SchemaField(BaseModel):
    """Field description in detected file schema."""

    name: str = Field(..., description="Column or field name")
    data_type: str = Field("string", description="Inferred type: string, integer, float, boolean, datetime, uuid")
    nullable: bool = Field(True, description="Whether field contains null/empty values")
    sample_values: list[Any] = Field(default_factory=list, description="Sample values from detection phase")


class DetectedSchema(BaseModel):
    """Summary of automatically detected schema from a file."""

    fields: list[SchemaField] = Field(default_factory=list, description="List of detected schema fields")
    total_columns: int = Field(0, ge=0, description="Total number of detected columns")
    sample_rows_analyzed: int = Field(0, ge=0, description="Number of sample rows used for schema detection")
    delimiter_used: Optional[str] = Field(None, description="CSV delimiter if applicable")
    root_element: Optional[str] = Field(None, description="XML root element tag if applicable")


class BatchImportConfig(BaseModel):
    """Configuration for batch importing records."""

    batch_size: int = Field(500, ge=1, le=10000, description="Number of records processed per batch chunk")
    skip_header_rows: int = Field(0, ge=0, description="Number of header rows to skip")
    max_error_rows: int = Field(50, ge=0, description="Maximum error rows allowed before halting import")
    trim_whitespace: bool = Field(True, description="Whether to trim leading/trailing whitespace from string fields")


class DuplicateStrategy(str, Enum):
    """Deduplication strategy."""

    SKIP = "skip"
    FLAG = "flag"
    FAIL = "fail"


class DuplicateDetectionConfig(BaseModel):
    """Configuration for duplicate detection."""

    enabled: bool = Field(True, description="Whether duplicate detection is enabled")
    strategy: str = Field("hash", description="Deduplication strategy: 'hash' or 'business_key'")
    business_key_columns: list[str] = Field(default_factory=list, description="Columns forming composite key if strategy='business_key'")
    action: DuplicateStrategy = Field(DuplicateStrategy.SKIP, description="Action when duplicate detected: skip, flag, fail")


class FileConnectorConfig(BaseModel):
    """Configuration payload for FileConnector instances."""

    file_format: FileFormat = Field(..., description="Target file format: csv, excel, json, xml")
    file_path: Optional[str] = Field(None, description="Local or remote absolute file path")
    encoding: EncodingType = Field(EncodingType.AUTO, description="File text encoding")
    has_header: bool = Field(True, description="Whether CSV/Excel file contains header row")
    delimiter: Optional[str] = Field(None, description="Explicit CSV delimiter (comma, tab, pipe, semicolon). If None, auto-detected.")
    sheet_name: Optional[str] = Field(None, description="Target Excel sheet name or index")
    xml_record_tag: Optional[str] = Field(None, description="XML repeating record element tag name")
    batch_config: BatchImportConfig = Field(default_factory=BatchImportConfig, description="Batch import settings")
    duplicate_config: DuplicateDetectionConfig = Field(default_factory=DuplicateDetectionConfig, description="Duplicate detection settings")
    custom_options: dict[str, Any] = Field(default_factory=dict, description="Additional format-specific options")
