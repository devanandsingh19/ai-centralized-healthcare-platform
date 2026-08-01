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

2. **Open/Closed Principle (OCP)**:
   - The engine is **open for extension** (adding new connector types like REST, PostgreSQL, MySQL, SQL Server, Oracle, CSV, Excel, JSON, XML, FHIR R4, HL7 v2, and custom transform functions) but **closed for modification** (the engine core, factory, registry, and lifecycle manager remain untouched).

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

#### Pipeline Transformation Stages:
1. **Field Mapping (`FieldMappingConfig`)**: Nested dot-notation path extraction (`patient.details.name`), default fallback values, and required field checks.
2. **Code Mapping (`CodeMapper`)**: Clinical vocabulary translation (e.g. local gender codes `M, F, U` -> `male, female, unknown`).
3. **Lookup Tables (`LookupTableManager`)**: Dynamic key-value lookups (e.g. hospital department ID -> department name).
4. **Unit Conversion (`UnitConverter`)**: SI metric conversions for weight (`lbs` <-> `kg`), height (`in` <-> `cm`), temperature (`F` <-> `C`), and glucose (`mg_dl` <-> `mmol_l`).
5. **Date Formatting (`DateConverter`)**: Multi-format date string parsing and ISO8601 UTC timestamp formatting.
6. **Computed Fields (`ComputedFieldEvaluator`)**: Math formulas (e.g. `BMI = weight_kg / ((height_cm / 100) ** 2)`), string concatenations, and conditional rules.
7. **Custom Function Transforms (`CustomTransformRegistry`)**: Extensible python function registry via `@register_transform_function("name")`.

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

## 5. Implementation Guide: Using Transformation Pipelines

```python
from app.services.integration.transformation import create_ehr_patient_pipeline, create_vitals_measurement_pipeline

# Example 1: Transform legacy EHR patient demographics
ehr_pipeline = create_ehr_patient_pipeline()
raw_patient = {
    "PAT_NO": "P-10023",
    "FIRST_NM": "Alice",
    "LAST_NM": "Smith",
    "GENDER_CD": "F",
    "DEPT_ID": "D-101",
    "BIRTH_DT": "1990-04-12",
}
clean_patient = ehr_pipeline.transform_record(raw_patient)
print(clean_patient)
# Output: {'patient_id': 'P-10023', 'first_name': 'Alice', 'last_name': 'Smith', 'gender': 'female', 'department_name': 'Emergency', 'date_of_birth': '1990-04-12', 'full_name': 'Alice Smith'}

# Example 2: Convert vitals measurements and compute BMI
vitals_pipeline = create_vitals_measurement_pipeline()
raw_vitals = {
    "encounter_id": "ENC-5001",
    "weight_lbs": 154.32,
    "height_in": 70.0,
    "body_temp_f": 98.6,
}
clean_vitals = vitals_pipeline.transform_record(raw_vitals)
print(clean_vitals)
# Output: {'encounter_id': 'ENC-5001', 'weight_kg': 70.0, 'height_cm': 177.8, 'body_temp_c': 37.0, 'bmi': 22.14}
```
