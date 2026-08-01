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

2. **Open/Closed Principle (OCP)**:
   - The engine is **open for extension** (adding new connector types like REST, MySQL, FHIR R4, HL7 v2) but **closed for modification** (the engine core, factory, registry, and lifecycle manager remain untouched).

3. **Liskov Substitution Principle (LSP)**:
   - Any concrete subclass of `BaseConnector` can be transparently interchanged by the engine without breaking expectations or behavior.

4. **Interface Segregation Principle (ISP)**:
   - The connector contract is concise, focused exclusively on initialization, connection management, data extraction, and connectivity diagnostics.

5. **Dependency Inversion Principle (DIP)**:
   - High-level orchestration services depend on the `BaseConnector` abstraction rather than concrete connection implementations.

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

### 3.4 Configuration Loader (`ConnectorConfigLoader`)
Located in [`app/services/integration/connectors/config_loader.py`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/config_loader.py).

Parses and validates raw configuration dictionaries against the Pydantic `ConnectorConfig` schema.

### 3.5 Lifecycle Manager (`ConnectorLifecycleManager`)
Located in [`app/services/integration/connectors/lifecycle.py`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/lifecycle.py).

Orchestrates state transitions across connector states (`DRAFT` → `TESTING` → `ACTIVE` → `PAUSED` / `ERROR` → `DEACTIVATED`).

### 3.6 Health Checker (`ConnectorHealthChecker`)
Located in [`app/services/integration/connectors/health.py`](file:///d:/ai-centralized-healthcare-platform/backend/app/services/integration/connectors/health.py).

Evaluates connection health, measures round-trip latency, tracks error counters, and returns `ConnectionHealth` reports.

---

## 4. Supported Connector Categories & Built-in Types

The framework supports five primary integration categories:

| Category | Description | Built-in Connector Types |
|---|---|---|
| **`rest_api`** | HTTP/REST APIs with JSON/XML payloads | `rest_api` |
| **`database`** | Direct SQL database queries | `mysql_db`, `postgres_db`, `mssql_db`, `oracle_db` |
| **`file_import`** | File ingestion streams & batch exports | `csv_import`, `excel_import`, `json_import`, `xml_import` |
| **`fhir`** | Interoperable HL7 FHIR Release 4 APIs | `fhir_r4` |
| **`hl7`** | HL7 v2.x ADT, ORU, MDM feeds over MLLP/TCP | `hl7_v2` |

---

## 5. Implementation Guide: Adding a Concrete Connector

To implement a new connector type in future sprints:

```python
from app.services.integration.connectors import (
    BaseConnector,
    ConnectionHealth,
    HealthStatus,
    register_connector,
)

@register_connector("fhir_r4")
class FhirR4Connector(BaseConnector):
    async def initialize(self) -> None:
        # Prepare HTTP client session with FHIR base URL
        pass

    async def connect(self) -> None:
        # Authenticate via OAuth2 or API key
        pass

    async def disconnect(self) -> None:
        # Close HTTP client session
        pass

    async def fetch_data(self, params=None) -> list[dict]:
        # Perform GET /Patient or GET /Encounter
        return []

    async def test_connection(self) -> ConnectionHealth:
        # Ping GET /metadata or CapabilityStatement
        return ConnectionHealth(status=HealthStatus.HEALTHY, latency_ms=45.0)
```
