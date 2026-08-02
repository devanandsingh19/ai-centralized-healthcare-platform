"""0006_integration_foundation

Revision ID: 0006_integration_foundation
Revises: 0005_audit_logging
Create Date: 2026-08-01

"""

from __future__ import annotations

import json
import uuid
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Optional, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0006_integration_foundation"
down_revision: Optional[str] = "0005_audit_logging"
branch_labels: Optional[Union[str, Sequence[str]]] = None
depends_on: Optional[Union[str, Sequence[str]]] = None


INITIAL_CONNECTOR_TYPES = [
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111101"),
        "name": "rest_api",
        "display_name": "REST API Connector",
        "description": "Standard HTTP/REST API endpoints connector supporting JSON payloads and OAuth2/API key auth.",
        "category": "rest_api",
        "config_schema": json.dumps({"type": "object", "properties": {"base_url": {"type": "string"}, "auth_type": {"type": "string"}}, "required": ["base_url"]}),
        "icon": "api",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111102"),
        "name": "mysql_db",
        "display_name": "MySQL Database",
        "description": "Direct JDBC/SQL connection for MySQL database engines.",
        "category": "database",
        "config_schema": json.dumps({"type": "object", "properties": {"host": {"type": "string"}, "port": {"type": "integer"}, "database": {"type": "string"}}, "required": ["host", "port", "database"]}),
        "icon": "database",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111103"),
        "name": "postgres_db",
        "display_name": "PostgreSQL Database",
        "description": "Direct SQL connection for PostgreSQL database engines.",
        "category": "database",
        "config_schema": json.dumps({"type": "object", "properties": {"host": {"type": "string"}, "port": {"type": "integer"}, "database": {"type": "string"}}, "required": ["host", "port", "database"]}),
        "icon": "database",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111104"),
        "name": "mssql_db",
        "display_name": "Microsoft SQL Server",
        "description": "Direct connection for Microsoft SQL Server databases.",
        "category": "database",
        "config_schema": json.dumps({"type": "object", "properties": {"host": {"type": "string"}, "port": {"type": "integer"}, "database": {"type": "string"}}, "required": ["host", "port", "database"]}),
        "icon": "database",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111105"),
        "name": "oracle_db",
        "display_name": "Oracle Database",
        "description": "Direct connection for Oracle RDBMS database engines.",
        "category": "database",
        "config_schema": json.dumps({"type": "object", "properties": {"host": {"type": "string"}, "port": {"type": "integer"}, "sid": {"type": "string"}}, "required": ["host", "port"]}),
        "icon": "database",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111106"),
        "name": "csv_import",
        "display_name": "CSV File Import",
        "description": "Batch ingestion of CSV tabular files via SFTP or local storage.",
        "category": "file_import",
        "config_schema": json.dumps({"type": "object", "properties": {"delimiter": {"type": "string"}, "has_header": {"type": "boolean"}}, "required": ["delimiter"]}),
        "icon": "file-text",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111107"),
        "name": "excel_import",
        "display_name": "Excel Sheet Import",
        "description": "Batch ingestion of XLSX/XLS spreadsheet files.",
        "category": "file_import",
        "config_schema": json.dumps({"type": "object", "properties": {"sheet_name": {"type": "string"}}}),
        "icon": "file-spreadsheet",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111108"),
        "name": "json_import",
        "display_name": "JSON Document Import",
        "description": "Import of structured JSON object streams or batch file exports.",
        "category": "file_import",
        "config_schema": json.dumps({"type": "object", "properties": {"root_path": {"type": "string"}}}),
        "icon": "file-json",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111109"),
        "name": "xml_import",
        "display_name": "XML Document Import",
        "description": "Import of structured XML documents and clinical CDA exports.",
        "category": "file_import",
        "config_schema": json.dumps({"type": "object", "properties": {"root_element": {"type": "string"}}}),
        "icon": "file-code",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111110"),
        "name": "fhir_r4",
        "display_name": "HL7 FHIR R4 API",
        "description": "Interoperability connector supporting HL7 FHIR Release 4 REST API resources.",
        "category": "fhir",
        "config_schema": json.dumps({"type": "object", "properties": {"fhir_server_url": {"type": "string"}}, "required": ["fhir_server_url"]}),
        "icon": "activity",
    },
    {
        "id": uuid.UUID("11111111-1111-4111-8111-111111111111"),
        "name": "hl7_v2",
        "display_name": "HL7 v2.x MLLP Feed",
        "description": "Healthcare interoperability connector for HL7 v2.x ADT, ORU, and MDM messages over MLLP/TCP.",
        "category": "hl7",
        "config_schema": json.dumps({"type": "object", "properties": {"mllp_host": {"type": "string"}, "mllp_port": {"type": "integer"}}, "required": ["mllp_host", "mllp_port"]}),
        "icon": "heart",
    },
]


def upgrade() -> None:
    """Create integration.connector_types table and seed default connector types."""
    # Ensure integration schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS integration;")

    connector_types_table = op.create_table(
        "connector_types",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=50), nullable=False, unique=True),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("config_schema", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("icon", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        schema="integration",
    )
    op.create_index(
        "idx_connector_types_name",
        "connector_types",
        ["name"],
        unique=True,
        schema="integration",
    )

    now = datetime.now(timezone.utc)
    seed_records = [
        {
            **item,
            "created_at": now,
            "updated_at": now,
            "created_by": None,
            "updated_by": None,
            "is_deleted": False,
            "deleted_at": None,
        }
        for item in INITIAL_CONNECTOR_TYPES
    ]

    op.bulk_insert(connector_types_table, seed_records)


def downgrade() -> None:
    """Drop integration.connector_types table."""
    op.drop_index("idx_connector_types_name", table_name="connector_types", schema="integration")
    op.drop_table("connector_types", schema="integration")
