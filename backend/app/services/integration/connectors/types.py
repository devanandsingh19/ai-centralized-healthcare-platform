"""
Integration Engine Connector Types and Category Enumerations.
"""

from enum import Enum


class ConnectorCategory(str, Enum):
    """Supported connector categories."""

    REST_API = "rest_api"
    DATABASE = "database"
    FILE_IMPORT = "file_import"
    FHIR = "fhir"
    HL7 = "hl7"


class BuiltinConnectorType(str, Enum):
    """Built-in canonical connector type identifiers."""

    REST_API = "rest_api"
    MYSQL_DB = "mysql_db"
    POSTGRES_DB = "postgres_db"
    MSSQL_DB = "mssql_db"
    ORACLE_DB = "oracle_db"
    CSV_IMPORT = "csv_import"
    EXCEL_IMPORT = "excel_import"
    JSON_IMPORT = "json_import"
    XML_IMPORT = "xml_import"
    FHIR_R4 = "fhir_r4"
    HL7_V2 = "hl7_v2"
