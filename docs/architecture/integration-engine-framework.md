# Hospital Integration Engine Framework Architecture

## 1. Executive Summary

The **Hospital Integration Engine Framework** serves as the modular, extensible abstraction layer enabling the platform to communicate with heterogeneous hospital systems (Electronic Health Records, Hospital Information Systems, Laboratory Information Systems, and Data Warehouses).

Designed according to strict **SOLID principles**, the framework decouples integration management, lifecycle control, configuration parsing, registration, and health diagnostics from concrete protocol implementations.

---

## 2. SOLID Design Architecture

The framework adheres to the five core SOLID principles:

1. **Single Responsibility Principle (SRP)**:
   - `BaseConnector`: Protocol communication and data extraction contract.
   - `ConnectorRegistry`: Discovery and class/instance tracking.
   - `ConnectorFactory`: Instantiation of connector instances.
   - `ConnectorConfigLoader`: Configuration parsing and validation.
   - `ConnectorLifecycleManager`: State transitions and lifecycle hooks.
   - `ConnectorHealthChecker`: Health check diagnostic evaluation.
   - `ReadOnlyQueryValidator`: AST/Regex validation enforcing read-only SQL queries.
   - `EncodingDetector`: Character encoding inspection (BOM and fallback decoding).
   - `SchemaDetector`: Column type, nullability, and sample value inference.
   - `DuplicateDetector`: SHA-256 hash and business composite key deduplication.
   - `ImportHistoryTracker`: Real-time batch import metrics and progress notifications.
   - `TransformationPipeline`: Deterministic pipeline orchestration for field mappings, lookups, unit/date conversions, computed fields, and custom transform functions.
   - `ValidationEngine`: Multi-category validation (schema, field, cross-field, business rule) and reporting telemetry.

2. **Open/Closed Principle (OCP)**:
   - The engine is **open for extension** (adding new connector types like REST, PostgreSQL, MySQL, SQL Server, Oracle, CSV, Excel, JSON, XML, FHIR R4, HL7 v2, custom transform functions, and custom validation rules) but **closed for modification** (the engine core, factory, registry, and lifecycle manager remain untouched).

3. **Liskov Substitution Principle (LSP)**:
   - Any concrete subclass of `BaseConnector` (e.g., `DatabaseConnector`, `FileConnector`, `RestApiConnector`) can be transparently interchanged by the engine without breaking expectations or behavior.

4. **Interface Segregation Principle (ISP)**:
   - The connector contract is concise, focused exclusively on initialization, connection management, data extraction, and connectivity diagnostics.

5. **Dependency Inversion Principle (DIP)**:
   - High-level orchestration services depend on the `BaseConnector` abstraction rather than concrete connection implementations.
   - Reusable parser interfaces (`BaseFileParser`) decouple file parsing logic from connector orchestration.

---

## 3. Framework Components

### 3.1 Connector Interface (`BaseConnector`)
Located in [`app/services/integration/connectors/base.py`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/base.py).

Defines the abstract methods required by all connectors:
- `initialize()`: Validate config and prepare internal connection handles or pools.
- `connect()`: Establish connection to hospital source.
- `disconnect()`: Release sockets, connections, or handles.
- `fetch_data(params)`: Extract raw data records.
- `test_connection()`: Perform diagnostic connectivity test.

### 3.2 Connector Registry (`ConnectorRegistry`)
Located in [`app/services/integration/connectors/registry.py`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/registry.py).

Provides thread-safe registration and discovery of connector types using `@register_connector("connector_type")` decorator or runtime registration methods.

### 3.3 Connector Factory (`ConnectorFactory`)
Located in [`app/services/integration/connectors/factory.py`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/factory.py).

Instantiates concrete `BaseConnector` subclasses using the `ConnectorRegistry` and validated `ConnectorConfig`.

### 3.4 Database Connectors Package (`app/services/integration/connectors/db`)
Located in [`app/services/integration/connectors/db/`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/db/).

Supports direct database integrations for **PostgreSQL (`postgres_db`)**, **MySQL (`mysql_db`)**, **SQL Server (`mssql_db`)**, and **Oracle (`oracle_db`)**.

### 3.5 File Connectors Package (`app/services/integration/connectors/file`)
Located in [`app/services/integration/connectors/file/`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/file/).

Supports tabular and structured file ingestion for **CSV (`csv_import`)**, **Excel (`excel_import`)**, **JSON (`json_import`)**, and **XML (`xml_import`)**.

### 3.6 Data Transformation Engine Package (`app/services/integration/transformation`)
Located in [`app/services/integration/transformation/`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/transformation/).

Provides a configuration-driven pipeline for mapping and converting extracted raw hospital records into standardized system payloads.

### 3.7 Validation Engine Package (`app/services/integration/validation`)
Located in [`app/services/integration/validation/`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/validation/).

Provides a multi-level data validation engine with severity classification and telemetry reporting.

#### Validation Features:
- **Severity Levels (`ValidationSeverity`)**: `ERROR`, `WARNING`, `INFO`.
- **Non-Rejection Policy**: Records containing validation errors are **NOT** rejected or dropped automatically unless explicitly configured via `reject_on_error=True`. All issues are reported in audit telemetry logs.
- **Rule Categories**:
  1. **Field Validation (`FieldValidator`)**: Required checks, regex matching, min/max length, min/max numeric range, data types, allowed enum lists.
  2. **Cross-Field Validation (`CrossFieldValidator`)**: Multi-field comparisons (`systolic > diastolic`, `start_time <= end_time`) and conditional field requirements.
  3. **Business Rules (`BusinessRuleValidator`)**: Domain and physiological range validation (e.g., heart rate range 30–220 bpm).
  4. **Schema Validation (`SchemaValidator`)**: Expected field checking and strict schema column validation.
- **Reporting Telemetry**: `RecordValidationReport` and `BatchValidationReport` summary metrics (`total_records`, `valid_records`, `invalid_records`, `rejected_records`, `records_with_warnings`, `total_errors`, `total_warnings`, `duration_ms`).

---

## 4. Supported Connector Categories & Built-in Types

The framework supports five primary integration categories:

| Category | Description | Built-in Connector Types |
|---|---|---|
| **`rest_api`** | HTTP/REST APIs with JSON/XML payloads | `rest_api` |
| **`database`** | Direct SQL database queries | `postgres_db`, `mysql_db`, `mssql_db`, `oracle_db` |
| **`file_import`** | File ingestion streams & batch exports | `csv_import`, `excel_import`, `json_import`, `xml_import` |
| **`fhir`** | Interoperable HL7 FHIR Release 4 APIs | `fhir_r4` |
| **`hl7`** | HL7 v2.x ADT, ORU, MDM feeds over MLLP/TCP | `hl7_v2` |

---

## 5. Implementation Guide: Using the Validation Engine

```python
from app.services.integration.validation import create_patient_validation_engine, create_vitals_validation_engine

# Example 1: Validate patient demographics
patient_validator = create_patient_validation_engine(reject_on_error=False)
report = patient_validator.validate_record({
    "patient_id": "PAT-1001",
    "first_name": "Alice",
    "last_name": "Smith",
    "date_of_birth": "1990-04-12",
    "gender": "female",
    "email": "alice@hospital.org",
})

print(f"Is Valid: {report.is_valid}, Rejected: {report.is_rejected}, Errors: {report.errors_count}, Warnings: {report.warnings_count}")

# Example 2: Validate vitals batch
vitals_validator = create_vitals_validation_engine(reject_on_error=False)
batch_report = vitals_validator.validate_batch([
    {"encounter_id": "ENC-1", "systolic_bp": 120, "diastolic_bp": 80, "heart_rate": 72},
    {"encounter_id": "ENC-2", "systolic_bp": 80, "diastolic_bp": 120, "heart_rate": 72},  # BP Error
])
print(batch_report.summary)
```
