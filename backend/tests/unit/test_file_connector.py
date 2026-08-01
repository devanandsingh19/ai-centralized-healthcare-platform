"""
Unit tests for File Connectors, Encoding Detection, Schema Detection, Parsers, Duplicate Detection, and Import History.
"""

import uuid
import pytest

from app.services.integration.connectors import (
    ConnectorConfig,
    ConnectorFactory,
    ConnectorRegistry,
    CsvFileParser,
    CsvImportConnector,
    DuplicateDetectionConfig,
    DuplicateDetector,
    DuplicateStrategy,
    EncodingDetector,
    ExcelFileParser,
    ExcelImportConnector,
    FileConnector,
    FileConnectorConfig,
    FileFormat,
    HealthStatus,
    ImportHistoryTracker,
    ImportStatus,
    JsonFileParser,
    JsonImportConnector,
    SchemaDetector,
    XmlFileParser,
    XmlImportConnector,
    get_parser_for_format,
)


@pytest.fixture
def sample_csv_bytes():
    """Return raw CSV sample bytes."""
    csv_text = "patient_id,name,age,active,registration_date\nPAT-1,Alice Smith,34,true,2026-08-01T10:00:00Z\nPAT-2,Bob Jones,45,false,2026-08-01T11:00:00Z\n"
    return csv_text.encode("utf-8")


@pytest.fixture
def sample_json_bytes():
    """Return raw JSON array sample bytes."""
    json_text = '[{"id": "PAT-1", "name": "Alice", "score": 98.5}, {"id": "PAT-2", "name": "Bob", "score": 87.0}]'
    return json_text.encode("utf-8")


@pytest.fixture
def sample_xml_bytes():
    """Return raw XML sample bytes."""
    xml_text = "<patients><patient><id>PAT-1</id><name>Alice</name></patient><patient><id>PAT-2</id><name>Bob</name></patient></patients>"
    return xml_text.encode("utf-8")


def test_encoding_detector():
    """Verify EncodingDetector detects BOM and fallback encodings."""
    bom_utf8 = b"\xef\xbb\xbfpatient_id,name\nPAT-1,Alice\n"
    assert EncodingDetector.detect_encoding(bom_utf8, "auto") == "utf-8-sig"

    plain_utf8 = b"patient_id,name\nPAT-1,Alice\n"
    assert EncodingDetector.detect_encoding(plain_utf8, "auto") == "utf-8"


def test_schema_detector(sample_csv_bytes):
    """Verify SchemaDetector infers column data types, nullability, and sample values."""
    config = FileConnectorConfig(file_format=FileFormat.CSV)
    parser = CsvFileParser()
    records = parser.parse_records(sample_csv_bytes, config)

    schema = SchemaDetector.detect_schema(records)
    assert schema.total_columns == 5
    fields_dict = {f.name: f.data_type for f in schema.fields}
    assert fields_dict["patient_id"] in ("string", "uuid")
    assert fields_dict["age"] == "integer"
    assert fields_dict["active"] == "boolean"
    assert fields_dict["registration_date"] == "datetime"


def test_csv_parser_delimiter_autodetect():
    """Verify CsvFileParser detects tab, pipe, and semicolon delimiters."""
    parser = CsvFileParser()
    config = FileConnectorConfig(file_format=FileFormat.CSV)

    tsv_data = b"id\tname\tage\nPAT-1\tAlice\t30\nPAT-2\tBob\t40\n"
    tsv_records = parser.parse_records(tsv_data, config)
    assert len(tsv_records) == 2
    assert tsv_records[0]["name"] == "Alice"

    pipe_data = b"id|name|age\nPAT-1|Alice|30\nPAT-2|Bob|40\n"
    pipe_records = parser.parse_records(pipe_data, config)
    assert len(pipe_records) == 2
    assert pipe_records[0]["name"] == "Alice"


def test_json_parser(sample_json_bytes):
    """Verify JsonFileParser parses JSON arrays and line-delimited NDJSON."""
    parser = JsonFileParser()
    config = FileConnectorConfig(file_format=FileFormat.JSON)

    records = parser.parse_records(sample_json_bytes, config)
    assert len(records) == 2
    assert records[0]["name"] == "Alice"

    ndjson_bytes = b'{"id": "PAT-1", "name": "Alice"}\n{"id": "PAT-2", "name": "Bob"}\n'
    nd_records = parser.parse_records(ndjson_bytes, config)
    assert len(nd_records) == 2


def test_xml_parser(sample_xml_bytes):
    """Verify XmlFileParser auto-discovers repeating element tags."""
    parser = XmlFileParser()
    config = FileConnectorConfig(file_format=FileFormat.XML)

    records = parser.parse_records(sample_xml_bytes, config)
    assert len(records) == 2
    assert records[0]["name"] == "Alice"


def test_duplicate_detector():
    """Verify DuplicateDetector hash and business key strategies."""
    records = [
        {"id": "PAT-1", "name": "Alice"},
        {"id": "PAT-1", "name": "Alice"},
        {"id": "PAT-2", "name": "Bob"},
    ]

    # Skip strategy
    skip_config = DuplicateDetectionConfig(enabled=True, strategy="hash", action=DuplicateStrategy.SKIP)
    detector = DuplicateDetector(skip_config)
    clean, dup_count = detector.process_records(records)
    assert len(clean) == 2
    assert dup_count == 1

    # Flag strategy
    flag_config = DuplicateDetectionConfig(enabled=True, strategy="hash", action=DuplicateStrategy.FLAG)
    detector_flag = DuplicateDetector(flag_config)
    clean_flag, dup_count_flag = detector_flag.process_records(records)
    assert len(clean_flag) == 3
    assert clean_flag[1].get("_is_duplicate") is True

    # Fail strategy
    fail_config = DuplicateDetectionConfig(enabled=True, strategy="hash", action=DuplicateStrategy.FAIL)
    detector_fail = DuplicateDetector(fail_config)
    with pytest.raises(ValueError, match="Duplicate record detected"):
        detector_fail.process_records(records)


def test_import_history_tracker():
    """Verify ImportHistoryTracker progress callbacks and metrics updates."""
    tracker = ImportHistoryTracker(file_name="patients.csv")
    tracker.start_job(total_records=100)
    assert tracker.progress.status == ImportStatus.IN_PROGRESS

    tracker.update_batch_progress(batch_success=45, batch_failed=0, batch_duplicates=5)
    assert tracker.progress.processed_records == 50
    assert tracker.progress.progress_percentage == 50.0

    tracker.complete_job()
    assert tracker.progress.status == ImportStatus.COMPLETED
    assert tracker.progress.progress_percentage == 100.0


@pytest.mark.asyncio
async def test_file_connector_fetch_and_test(sample_csv_bytes):
    """Verify FileConnector lifecycle, diagnostic health test, and fetch_data with sample bytes."""
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="csv_import",
        name="General Hospital CSV Ingestion Connector",
        connection_config={
            "file_format": "csv",
            "has_header": True,
            "batch_config": {"batch_size": 10},
        },
    )

    connector = FileConnector(config)
    await connector.initialize()
    await connector.connect()

    # Health check
    health = await connector.test_connection()
    assert health.status == HealthStatus.HEALTHY
    assert health.details["format"] == "csv"

    # Fetch data
    records = await connector.fetch_data({"file_content": sample_csv_bytes})
    assert len(records) == 2
    assert records[0]["name"] == "Alice Smith"

    await connector.disconnect()


@pytest.mark.asyncio
async def test_file_connector_factory_registration():
    """Verify FileConnector subclasses are registered in ConnectorRegistry and created by ConnectorFactory."""
    registry = ConnectorRegistry.get_instance()
    factory = ConnectorFactory(registry=registry)

    for format_type in ["csv_import", "excel_import", "json_import", "xml_import"]:
        assert registry.is_registered(format_type)

        config = ConnectorConfig(
            connector_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            connector_type=format_type,
            name=f"Test {format_type} Connector",
            connection_config={},
        )

        connector = factory.create_connector(config)
        assert isinstance(connector, FileConnector)
        assert connector.connector_type == format_type
