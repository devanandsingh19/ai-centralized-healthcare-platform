# Database Architecture — AI-Powered Centralized Healthcare Platform

## Complete Database Design Document

---

## Table of Contents

1. [Database Design Philosophy](#1-database-design-philosophy)
2. [ER Diagrams](#2-er-diagrams)
3. [Relationship Diagrams](#3-relationship-diagrams)
4. [Complete PostgreSQL Schema](#4-complete-postgresql-schema)
5. [Data Dictionary](#5-data-dictionary)
6. [Table-by-Table Explanation](#6-table-by-table-explanation)
7. [Normalization Strategy](#7-normalization-strategy)
8. [Indexing Strategy](#8-indexing-strategy)
9. [Partitioning Strategy](#9-partitioning-strategy)
10. [Audit Strategy](#10-audit-strategy)
11. [Soft Delete Strategy](#11-soft-delete-strategy)
12. [Unified Healthcare Data Model](#12-unified-healthcare-data-model)
13. [Connector Data Model](#13-connector-data-model)
14. [AI Data Model](#14-ai-data-model)
15. [Research Data Model](#15-research-data-model)
16. [Security Data Model](#16-security-data-model)
17. [Migration Folder Structure](#17-migration-folder-structure)
18. [Migration Strategy](#18-migration-strategy)
19. [Sample Data Flow](#19-sample-data-flow)
20. [Future Scalability Recommendations](#20-future-scalability-recommendations)

---

## 1. Database Design Philosophy

### Core Principles

| # | Principle | Description |
|---|---|---|
| 1 | **Single Source of Truth** | PostgreSQL is the canonical data store. Every clinical fact exists exactly once in the unified model. |
| 2 | **Schema-Per-Domain** | Logical schemas (`core`, `integration`, `ai`, `document`, `research`, `security`, `system`) isolate bounded contexts, enabling independent evolution and future microservice decomposition. |
| 3 | **UUID Primary Keys** | Every table uses `UUID v4` primary keys — globally unique, safe for distributed generation, no sequential guessing for security. |
| 4 | **Immutable Clinical Records** | Clinical data (diagnoses, lab results, prescriptions) is **never physically deleted**. Soft-delete plus full version history preserves the medicolegal record. |
| 5 | **Audit Everything** | Every table carries `created_at`, `created_by`, `updated_at`, `updated_by`. Security-critical tables also chain into the tamper-evident audit log. |
| 6 | **Normalize First, Denormalize Later** | Schema starts at **3NF**. Denormalization (materialized views, JSONB caches) is introduced only with measured performance evidence. |
| 7 | **Healthcare Standards Alignment** | The unified data model aligns with **FHIR R4** resource naming and semantics so that FHIR import/export is a structural mapping, not a semantic translation. |

### PostgreSQL Extensions Required

| Extension | Purpose |
|---|---|
| `uuid-ossp` or `pgcrypto` | UUID v4 generation (`gen_random_uuid()`) |
| `pgvector` | Vector similarity search for RAG embeddings |
| `pg_trgm` | Trigram indexes for fuzzy patient name matching |
| `btree_gist` | GiST indexes for exclusion constraints (appointment scheduling) |
| `citext` | Case-insensitive text for emails |

### Schema Layout

```
PostgreSQL 16
├── core          — Patients, doctors, encounters, clinical data (unified healthcare model)
├── integration   — Hospitals, connectors, mappings, sync jobs, error queues
├── ai            — Predictions, models, RAG, chat, explainability
├── document      — OCR, extracted entities, document classification
├── research      — Anonymization, consent, datasets, approvals
├── security      — Users, roles, permissions, audit, sessions, break-glass
└── system        — Settings, geography, files, feature flags, activity logs
```

### Common Column Conventions

Every table includes these audit columns unless explicitly noted:

| Column | Type | Nullable | Default | Purpose |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | Primary key |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Record creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Last modification timestamp |
| `created_by` | `UUID` | NULL | — | FK to `security.users.id` |
| `updated_by` | `UUID` | NULL | — | FK to `security.users.id` |
| `is_deleted` | `BOOLEAN` | NOT NULL | `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMPTZ` | NULL | — | When soft-deleted |

> [!NOTE]
> These common columns are listed once here. Every table definition below **inherits** them; they are not repeated per table to keep the document readable. Only additional, table-specific columns are listed.

---

## 2. ER Diagrams

### 2.1 Core Schema — Unified Healthcare Data Model

```mermaid
erDiagram
    PATIENTS ||--o{ PATIENT_IDENTIFIERS : "has hospital IDs"
    PATIENTS ||--o{ ENCOUNTERS : "has visits"
    PATIENTS ||--o{ APPOINTMENTS : "books"
    PATIENTS ||--o{ ALLERGIES : "has"
    PATIENTS ||--o{ PATIENT_CONTACTS : "has contacts"
    PATIENTS ||--o{ PATIENT_INSURANCE : "has coverage"

    ENCOUNTERS ||--o{ DIAGNOSES : "produces"
    ENCOUNTERS ||--o{ PRESCRIPTIONS : "generates"
    ENCOUNTERS ||--o{ LAB_ORDERS : "orders"
    ENCOUNTERS ||--o{ OBSERVATIONS : "records"
    ENCOUNTERS ||--o{ CLINICAL_NOTES : "documents"
    ENCOUNTERS ||--o{ IMAGING_STUDIES : "requests"

    PRESCRIPTIONS ||--o{ PRESCRIPTION_ITEMS : "contains"
    PRESCRIPTION_ITEMS }o--|| MEDICATIONS : "references"

    LAB_ORDERS ||--o{ LAB_RESULTS : "produces"

    DOCTORS ||--o{ ENCOUNTERS : "conducts"
    DOCTORS ||--o{ APPOINTMENTS : "assigned to"
    DOCTORS }o--|| DEPARTMENTS : "belongs to"

    DEPARTMENTS }o--|| HOSPITALS : "part of"

    PATIENTS {
        uuid id PK
        varchar first_name
        varchar last_name
        date date_of_birth
        varchar gender
        varchar blood_group
        varchar marital_status
        varchar email
        varchar phone
        text address_line_1
        varchar city
        varchar state
        varchar country
        varchar postal_code
        uuid primary_hospital_id FK
    }

    DOCTORS {
        uuid id PK
        uuid user_id FK
        uuid hospital_id FK
        uuid department_id FK
        varchar license_number
        varchar specialization
        varchar qualification
        integer experience_years
    }

    ENCOUNTERS {
        uuid id PK
        uuid patient_id FK
        uuid doctor_id FK
        uuid hospital_id FK
        uuid department_id FK
        varchar encounter_type
        varchar status
        timestamptz admission_date
        timestamptz discharge_date
        text chief_complaint
        text discharge_summary
    }

    DIAGNOSES {
        uuid id PK
        uuid encounter_id FK
        uuid patient_id FK
        varchar icd10_code
        varchar description
        varchar diagnosis_type
        varchar severity
        date diagnosed_date
    }

    PRESCRIPTIONS {
        uuid id PK
        uuid encounter_id FK
        uuid patient_id FK
        uuid doctor_id FK
        timestamptz prescribed_date
        varchar status
        text notes
    }

    MEDICATIONS {
        uuid id PK
        varchar name
        varchar generic_name
        varchar rxnorm_code
        varchar dosage_form
        varchar strength
        varchar manufacturer
    }

    LAB_ORDERS {
        uuid id PK
        uuid encounter_id FK
        uuid patient_id FK
        uuid doctor_id FK
        varchar order_number
        varchar status
        timestamptz ordered_at
    }

    LAB_RESULTS {
        uuid id PK
        uuid lab_order_id FK
        varchar test_name
        varchar loinc_code
        varchar result_value
        varchar unit
        varchar reference_range
        varchar abnormal_flag
    }
```

### 2.2 Integration Schema

```mermaid
erDiagram
    HOSPITALS ||--o{ CONNECTORS : "has"
    CONNECTORS ||--|| CONNECTOR_CONFIGURATIONS : "configured by"
    CONNECTORS ||--o{ FIELD_MAPPINGS : "defines"
    CONNECTORS ||--o{ TRANSFORMATION_RULES : "applies"
    CONNECTORS ||--o{ VALIDATION_RULES : "enforces"
    CONNECTORS ||--o{ SYNC_JOBS : "runs"
    CONNECTORS ||--o{ CONNECTOR_VERSIONS : "versioned as"
    CONNECTORS ||--o{ WEBHOOK_CONFIGURATIONS : "has webhooks"
    CONNECTORS ||--o{ API_CREDENTIALS : "authenticated by"

    SYNC_JOBS ||--o{ SYNC_LOGS : "produces"
    SYNC_JOBS ||--o{ ERROR_QUEUE : "captures errors"

    ERROR_QUEUE ||--o{ RETRY_QUEUE : "retried via"

    CONNECTOR_TYPES ||--o{ CONNECTORS : "typed as"

    CONNECTORS {
        uuid id PK
        uuid hospital_id FK
        uuid connector_type_id FK
        varchar name
        varchar status
        jsonb connection_config
        integer sync_interval_minutes
    }

    FIELD_MAPPINGS {
        uuid id PK
        uuid connector_id FK
        varchar source_field
        varchar source_table
        varchar target_schema
        varchar target_table
        varchar target_field
        varchar mapping_type
        varchar transform_expression
    }

    SYNC_JOBS {
        uuid id PK
        uuid connector_id FK
        varchar job_type
        varchar status
        integer records_processed
        integer records_failed
        timestamptz started_at
        timestamptz completed_at
    }
```

### 2.3 Security Schema

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : "has"
    ROLES ||--o{ USER_ROLES : "assigned to"
    ROLES ||--o{ ROLE_PERMISSIONS : "grants"
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : "granted via"
    USERS ||--o{ SESSIONS : "has"
    USERS ||--o{ MFA_SETTINGS : "configures"
    USERS ||--o{ LOGIN_HISTORY : "logs"
    USERS ||--o{ API_KEYS : "owns"
    USERS ||--o{ USER_DEVICES : "registers"

    USERS {
        uuid id PK
        citext email
        varchar password_hash
        varchar first_name
        varchar last_name
        varchar phone
        varchar status
        uuid hospital_id FK
        boolean is_mfa_enabled
        integer failed_login_attempts
    }

    ROLES {
        uuid id PK
        varchar name
        varchar description
        boolean is_system_role
        uuid hospital_id FK
    }

    PERMISSIONS {
        uuid id PK
        varchar resource
        varchar action
        varchar description
    }

    AUDIT_LOGS {
        uuid id PK
        uuid user_id FK
        varchar action
        varchar resource_type
        uuid resource_id
        varchar ip_address
        jsonb old_values
        jsonb new_values
        varchar chain_hash
        varchar previous_hash
    }
```

### 2.4 AI Schema

```mermaid
erDiagram
    AI_MODEL_REGISTRY ||--o{ DISEASE_PREDICTIONS : "powered by"
    AI_MODEL_REGISTRY ||--o{ READMISSION_PREDICTIONS : "powered by"
    AI_MODEL_REGISTRY ||--o{ RISK_SCORES : "powered by"

    DISEASE_PREDICTIONS ||--o{ XAI_RESULTS : "explained by"
    READMISSION_PREDICTIONS ||--o{ XAI_RESULTS : "explained by"

    AI_CHAT_SESSIONS ||--o{ AI_CHAT_MESSAGES : "contains"
    AI_CHAT_MESSAGES ||--o{ RAG_CITATIONS : "cites"
    RAG_SOURCES ||--o{ RAG_CHUNKS : "split into"

    PATIENTS ||--o{ DISEASE_PREDICTIONS : "predicted for"
    PATIENTS ||--o{ RISK_SCORES : "scored"
    PATIENTS ||--o{ AI_PATIENT_SUMMARIES : "summarized"
    PATIENTS ||--o{ MEDICAL_TIMELINES : "timeline for"

    AI_MODEL_REGISTRY {
        uuid id PK
        varchar model_name
        varchar model_type
        varchar version
        varchar status
        float accuracy
        varchar artifact_path
    }

    DISEASE_PREDICTIONS {
        uuid id PK
        uuid patient_id FK
        uuid model_id FK
        varchar disease_code
        float risk_probability
        float confidence
        varchar risk_level
        jsonb contributing_factors
    }
```

### 2.5 Research Schema

```mermaid
erDiagram
    RESEARCH_REQUESTS ||--o{ RESEARCH_APPROVALS : "reviewed via"
    RESEARCH_REQUESTS ||--o{ RESEARCH_DATASETS : "produces"
    RESEARCH_DATASETS ||--o{ DATASET_EXPORT_HISTORY : "exported"
    RESEARCH_DATASETS ||--o{ ANONYMIZED_RECORDS : "contains"
    RESEARCH_DATASETS ||--o{ PRIVACY_VALIDATION_REPORTS : "validated by"
    PATIENTS ||--o{ CONSENT_RECORDS : "consents"

    RESEARCH_REQUESTS {
        uuid id PK
        uuid requester_id FK
        varchar study_title
        text study_purpose
        varchar status
        jsonb data_elements_requested
        jsonb cohort_criteria
    }

    CONSENT_RECORDS {
        uuid id PK
        uuid patient_id FK
        varchar consent_type
        varchar status
        timestamptz granted_at
        timestamptz revoked_at
    }
```

---

## 3. Relationship Diagrams

### Cross-Schema Relationships

```mermaid
graph TB
    subgraph "security"
        USERS["users"]
        ROLES["roles"]
    end

    subgraph "integration"
        HOSPITALS["hospitals"]
        CONNECTORS["connectors"]
    end

    subgraph "core"
        PATIENTS["patients"]
        DOCTORS["doctors"]
        ENCOUNTERS["encounters"]
        DIAGNOSES["diagnoses"]
        PRESCRIPTIONS["prescriptions"]
        LAB_ORDERS["lab_orders"]
        OBSERVATIONS["observations"]
    end

    subgraph "ai"
        PREDICTIONS["disease_predictions"]
        RISK["risk_scores"]
        SUMMARIES["ai_patient_summaries"]
        CHAT["ai_chat_sessions"]
    end

    subgraph "document"
        DOC_META["document_metadata"]
        OCR["ocr_results"]
    end

    subgraph "research"
        REQ["research_requests"]
        CONSENT["consent_records"]
        DATASETS["research_datasets"]
    end

    USERS -->|"hospital_id"| HOSPITALS
    DOCTORS -->|"user_id"| USERS
    DOCTORS -->|"hospital_id"| HOSPITALS
    PATIENTS -->|"primary_hospital_id"| HOSPITALS
    CONNECTORS -->|"hospital_id"| HOSPITALS
    ENCOUNTERS -->|"patient_id"| PATIENTS
    ENCOUNTERS -->|"doctor_id"| DOCTORS
    ENCOUNTERS -->|"hospital_id"| HOSPITALS
    DIAGNOSES -->|"encounter_id"| ENCOUNTERS
    PRESCRIPTIONS -->|"encounter_id"| ENCOUNTERS
    LAB_ORDERS -->|"encounter_id"| ENCOUNTERS
    OBSERVATIONS -->|"encounter_id"| ENCOUNTERS
    PREDICTIONS -->|"patient_id"| PATIENTS
    RISK -->|"patient_id"| PATIENTS
    SUMMARIES -->|"patient_id"| PATIENTS
    CHAT -->|"user_id"| USERS
    CHAT -->|"patient_id"| PATIENTS
    DOC_META -->|"patient_id"| PATIENTS
    OCR -->|"document_id"| DOC_META
    CONSENT -->|"patient_id"| PATIENTS
    REQ -->|"requester_id"| USERS
    DATASETS -->|"request_id"| REQ
```

### Key Cross-Schema Foreign Key Summary

| Source Table | Source Schema | FK Column | Target Table | Target Schema |
|---|---|---|---|---|
| `users` | security | `hospital_id` | `hospitals` | integration |
| `doctors` | core | `user_id` | `users` | security |
| `doctors` | core | `hospital_id` | `hospitals` | integration |
| `patients` | core | `primary_hospital_id` | `hospitals` | integration |
| `encounters` | core | `hospital_id` | `hospitals` | integration |
| `ai_chat_sessions` | ai | `user_id` | `users` | security |
| `disease_predictions` | ai | `patient_id` | `patients` | core |
| `document_metadata` | document | `patient_id` | `patients` | core |
| `consent_records` | research | `patient_id` | `patients` | core |
| `research_requests` | research | `requester_id` | `users` | security |
| `audit_logs` | security | `user_id` | `users` | security |
| All tables | * | `created_by` | `users` | security |

---

## 4. Complete PostgreSQL Schema

> [!IMPORTANT]
> Every table inherits the **common audit columns** defined in Section 1 (`id`, `created_at`, `updated_at`, `created_by`, `updated_by`, `is_deleted`, `deleted_at`). Only additional columns are listed below.

---

### Schema: `security`

---

#### Table: `security.users`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `email` | `CITEXT` | NOT NULL | — | UNIQUE |
| `password_hash` | `VARCHAR(255)` | NOT NULL | — | — |
| `first_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `last_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `phone` | `VARCHAR(20)` | NULL | — | — |
| `avatar_url` | `VARCHAR(500)` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('active','pending','suspended','locked','deactivated') |
| `hospital_id` | `UUID` | NULL | — | FK → `integration.hospitals.id` |
| `is_mfa_enabled` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `email_verified_at` | `TIMESTAMPTZ` | NULL | — | — |
| `failed_login_attempts` | `INTEGER` | NOT NULL | `0` | CHECK ≥ 0 |
| `locked_until` | `TIMESTAMPTZ` | NULL | — | — |
| `last_login_at` | `TIMESTAMPTZ` | NULL | — | — |
| `password_changed_at` | `TIMESTAMPTZ` | NULL | — | — |

**Indexes:**
- `idx_users_email` — UNIQUE on `email`
- `idx_users_hospital_id` — B-tree on `hospital_id`
- `idx_users_status` — B-tree on `status` WHERE `is_deleted = FALSE`

---

#### Table: `security.roles`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(50)` | NOT NULL | — | UNIQUE |
| `display_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `is_system_role` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `hospital_id` | `UUID` | NULL | — | FK → `integration.hospitals.id` (NULL = global role) |
| `hierarchy_level` | `INTEGER` | NOT NULL | `0` | — |

**Indexes:**
- `idx_roles_name` — UNIQUE on `name`
- `idx_roles_hospital_id` — B-tree on `hospital_id`

**Seed roles:** `super_admin`, `hospital_admin`, `doctor`, `nurse`, `lab_technician`, `pharmacist`, `patient`, `researcher`

---

#### Table: `security.permissions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `resource` | `VARCHAR(100)` | NOT NULL | — | — |
| `action` | `VARCHAR(50)` | NOT NULL | — | CHECK IN ('create','read','update','delete','export','approve','manage') |
| `description` | `TEXT` | NULL | — | — |
| `module` | `VARCHAR(50)` | NOT NULL | — | — |

**Indexes:**
- `idx_permissions_resource_action` — UNIQUE on (`resource`, `action`)

---

#### Table: `security.role_permissions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `role_id` | `UUID` | NOT NULL | — | FK → `security.roles.id` |
| `permission_id` | `UUID` | NOT NULL | — | FK → `security.permissions.id` |

**Indexes:**
- `idx_rp_unique` — UNIQUE on (`role_id`, `permission_id`)

---

#### Table: `security.user_roles`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `role_id` | `UUID` | NOT NULL | — | FK → `security.roles.id` |
| `assigned_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `assigned_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `expires_at` | `TIMESTAMPTZ` | NULL | — | — |

**Indexes:**
- `idx_ur_unique` — UNIQUE on (`user_id`, `role_id`) WHERE `is_deleted = FALSE`
- `idx_ur_user_id` — B-tree on `user_id`

---

#### Table: `security.abac_policies`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(100)` | NOT NULL | — | UNIQUE |
| `description` | `TEXT` | NULL | — | — |
| `resource` | `VARCHAR(100)` | NOT NULL | — | — |
| `action` | `VARCHAR(50)` | NOT NULL | — | — |
| `conditions` | `JSONB` | NOT NULL | — | — |
| `effect` | `VARCHAR(10)` | NOT NULL | `'allow'` | CHECK IN ('allow','deny') |
| `priority` | `INTEGER` | NOT NULL | `0` | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

**Purpose:** Stores attribute-based access policies evaluated at runtime alongside RBAC. `conditions` JSONB contains rules like `{"user.hospital_id": {"$eq": "resource.hospital_id"}}`.

---

#### Table: `security.sessions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `refresh_token_hash` | `VARCHAR(255)` | NOT NULL | — | — |
| `device_id` | `UUID` | NULL | — | FK → `security.user_devices.id` |
| `ip_address` | `INET` | NOT NULL | — | — |
| `user_agent` | `TEXT` | NULL | — | — |
| `expires_at` | `TIMESTAMPTZ` | NOT NULL | — | — |
| `is_revoked` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `revoked_at` | `TIMESTAMPTZ` | NULL | — | — |
| `revoked_reason` | `VARCHAR(100)` | NULL | — | — |

**Indexes:**
- `idx_sessions_user_id` — B-tree on `user_id`
- `idx_sessions_refresh_token_hash` — B-tree on `refresh_token_hash`
- `idx_sessions_expires_at` — B-tree on `expires_at`

---

#### Table: `security.mfa_settings`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `mfa_type` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('totp','sms','webauthn') |
| `secret_encrypted` | `BYTEA` | NULL | — | AES-256 encrypted TOTP secret |
| `phone_number` | `VARCHAR(20)` | NULL | — | For SMS fallback |
| `webauthn_credential_id` | `TEXT` | NULL | — | — |
| `webauthn_public_key` | `TEXT` | NULL | — | — |
| `is_verified` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `backup_codes_hash` | `TEXT[]` | NULL | — | Array of hashed backup codes |
| `last_used_at` | `TIMESTAMPTZ` | NULL | — | — |

**Indexes:**
- `idx_mfa_user_id` — UNIQUE on (`user_id`, `mfa_type`)

---

#### Table: `security.api_keys`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NULL | — | FK → `security.users.id` |
| `hospital_id` | `UUID` | NULL | — | FK → `integration.hospitals.id` |
| `name` | `VARCHAR(100)` | NOT NULL | — | — |
| `key_hash` | `VARCHAR(255)` | NOT NULL | — | UNIQUE |
| `key_prefix` | `VARCHAR(10)` | NOT NULL | — | Visible prefix for identification |
| `scopes` | `TEXT[]` | NOT NULL | `'{}'` | Array of allowed scopes |
| `rate_limit_per_minute` | `INTEGER` | NOT NULL | `60` | — |
| `expires_at` | `TIMESTAMPTZ` | NULL | — | — |
| `last_used_at` | `TIMESTAMPTZ` | NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `security.audit_logs`

> [!CAUTION]
> This table is **append-only**. No UPDATE or DELETE operations are permitted. It does NOT have `is_deleted`, `updated_at`, or `updated_by` columns.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PK |
| `user_id` | `UUID` | NULL | — | FK → `security.users.id` |
| `action` | `VARCHAR(100)` | NOT NULL | — | — |
| `resource_type` | `VARCHAR(100)` | NOT NULL | — | — |
| `resource_id` | `UUID` | NULL | — | — |
| `module` | `VARCHAR(50)` | NOT NULL | — | — |
| `ip_address` | `INET` | NULL | — | — |
| `user_agent` | `TEXT` | NULL | — | — |
| `old_values` | `JSONB` | NULL | — | Previous state (for updates) |
| `new_values` | `JSONB` | NULL | — | New state (for creates/updates) |
| `metadata` | `JSONB` | NULL | — | Additional context |
| `severity` | `VARCHAR(20)` | NOT NULL | `'info'` | CHECK IN ('info','warning','critical') |
| `chain_hash` | `VARCHAR(64)` | NOT NULL | — | SHA-256 of current entry |
| `previous_hash` | `VARCHAR(64)` | NOT NULL | — | Hash of previous entry (tamper-evident chain) |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

**Indexes:**
- `idx_audit_user_id` — B-tree on `user_id`
- `idx_audit_created_at` — B-tree on `created_at`
- `idx_audit_resource` — B-tree on (`resource_type`, `resource_id`)
- `idx_audit_action` — B-tree on `action`
- `idx_audit_severity` — B-tree on `severity` WHERE `severity != 'info'`

**Partitioning:** Range partitioned by `created_at` (monthly partitions).

---

#### Table: `security.login_history`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `login_status` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('success','failed','locked','mfa_required','mfa_failed') |
| `ip_address` | `INET` | NOT NULL | — | — |
| `user_agent` | `TEXT` | NULL | — | — |
| `geo_location` | `VARCHAR(100)` | NULL | — | — |
| `failure_reason` | `VARCHAR(100)` | NULL | — | — |
| `mfa_method_used` | `VARCHAR(20)` | NULL | — | — |

**Indexes:**
- `idx_login_history_user_id` — B-tree on `user_id`
- `idx_login_history_created_at` — B-tree on `created_at`
- `idx_login_history_ip` — B-tree on `ip_address`

---

#### Table: `security.break_glass_events`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `reason` | `TEXT` | NOT NULL | — | — |
| `override_token_hash` | `VARCHAR(255)` | NOT NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'active'` | CHECK IN ('active','expired','revoked','reviewed') |
| `expires_at` | `TIMESTAMPTZ` | NOT NULL | — | — |
| `revoked_at` | `TIMESTAMPTZ` | NULL | — | — |
| `reviewed_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `reviewed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `review_notes` | `TEXT` | NULL | — | — |
| `resources_accessed` | `JSONB` | NOT NULL | `'[]'` | Log of every resource accessed during break-glass |

**Indexes:**
- `idx_break_glass_user_id` — B-tree on `user_id`
- `idx_break_glass_patient_id` — B-tree on `patient_id`
- `idx_break_glass_status` — B-tree on `status` WHERE `status = 'active'`

---

#### Table: `security.security_alerts`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `alert_type` | `VARCHAR(50)` | NOT NULL | — | CHECK IN ('brute_force','anomaly','unauthorized_access','data_export','break_glass','chain_break') |
| `severity` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('low','medium','high','critical') |
| `user_id` | `UUID` | NULL | — | FK → `security.users.id` |
| `ip_address` | `INET` | NULL | — | — |
| `description` | `TEXT` | NOT NULL | — | — |
| `metadata` | `JSONB` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'open'` | CHECK IN ('open','investigating','resolved','dismissed') |
| `resolved_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `resolved_at` | `TIMESTAMPTZ` | NULL | — | — |
| `resolution_notes` | `TEXT` | NULL | — | — |

---

#### Table: `security.user_devices`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `device_name` | `VARCHAR(200)` | NULL | — | — |
| `device_type` | `VARCHAR(50)` | NULL | — | — |
| `os` | `VARCHAR(100)` | NULL | — | — |
| `browser` | `VARCHAR(100)` | NULL | — | — |
| `fingerprint_hash` | `VARCHAR(255)` | NOT NULL | — | — |
| `is_trusted` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `last_seen_at` | `TIMESTAMPTZ` | NULL | — | — |
| `last_ip` | `INET` | NULL | — | — |

---

#### Table: `security.encryption_metadata`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `table_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `column_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `encryption_algorithm` | `VARCHAR(20)` | NOT NULL | `'AES-256-GCM'` | — |
| `key_id` | `VARCHAR(100)` | NOT NULL | — | Reference to key in vault |
| `key_version` | `INTEGER` | NOT NULL | `1` | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |
| `rotated_at` | `TIMESTAMPTZ` | NULL | — | — |

**Indexes:**
- `idx_enc_meta_table_column` — UNIQUE on (`table_name`, `column_name`)

---

#### Table: `security.role_assignment_history`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `role_id` | `UUID` | NOT NULL | — | FK → `security.roles.id` |
| `action` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('assigned','revoked','expired') |
| `performed_by` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `reason` | `TEXT` | NULL | — | — |

---

#### Table: `security.access_history`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `resource_type` | `VARCHAR(100)` | NOT NULL | — | — |
| `resource_id` | `UUID` | NOT NULL | — | — |
| `action` | `VARCHAR(50)` | NOT NULL | — | — |
| `access_context` | `VARCHAR(50)` | NOT NULL | `'normal'` | CHECK IN ('normal','break_glass','emergency','research') |
| `ip_address` | `INET` | NULL | — | — |

---

### Schema: `integration`

---

#### Table: `integration.hospitals`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(200)` | NOT NULL | — | — |
| `code` | `VARCHAR(20)` | NOT NULL | — | UNIQUE |
| `type` | `VARCHAR(50)` | NOT NULL | — | CHECK IN ('government','private','nonprofit','research','military') |
| `license_number` | `VARCHAR(100)` | NULL | — | — |
| `email` | `CITEXT` | NOT NULL | — | — |
| `phone` | `VARCHAR(20)` | NOT NULL | — | — |
| `website` | `VARCHAR(500)` | NULL | — | — |
| `address_line_1` | `TEXT` | NOT NULL | — | — |
| `address_line_2` | `TEXT` | NULL | — | — |
| `city` | `VARCHAR(100)` | NOT NULL | — | — |
| `state` | `VARCHAR(100)` | NOT NULL | — | — |
| `country` | `VARCHAR(100)` | NOT NULL | — | — |
| `postal_code` | `VARCHAR(20)` | NOT NULL | — | — |
| `timezone` | `VARCHAR(50)` | NOT NULL | `'UTC'` | — |
| `onboarding_status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('pending','in_progress','active','suspended','deactivated') |
| `onboarded_at` | `TIMESTAMPTZ` | NULL | — | — |
| `logo_url` | `VARCHAR(500)` | NULL | — | — |
| `metadata` | `JSONB` | NULL | — | Flexible hospital-specific metadata |

---

#### Table: `integration.departments`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `name` | `VARCHAR(100)` | NOT NULL | — | — |
| `code` | `VARCHAR(20)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `head_doctor_id` | `UUID` | NULL | — | FK → `core.doctors.id` |
| `floor` | `VARCHAR(20)` | NULL | — | — |
| `phone_extension` | `VARCHAR(20)` | NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

**Indexes:**
- `idx_dept_hospital_code` — UNIQUE on (`hospital_id`, `code`) WHERE `is_deleted = FALSE`

---

#### Table: `integration.connector_types`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(50)` | NOT NULL | — | UNIQUE |
| `display_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `category` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('rest_api','database','file_import','fhir','hl7') |
| `config_schema` | `JSONB` | NOT NULL | — | JSON Schema defining required config fields |
| `icon` | `VARCHAR(50)` | NULL | — | — |

**Seed data:** `rest_api`, `mysql_db`, `postgres_db`, `mssql_db`, `oracle_db`, `csv_import`, `excel_import`, `json_import`, `xml_import`, `fhir_r4`, `hl7_v2`

---

#### Table: `integration.connectors`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `connector_type_id` | `UUID` | NOT NULL | — | FK → `integration.connector_types.id` |
| `name` | `VARCHAR(100)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'draft'` | CHECK IN ('draft','testing','active','paused','error','deactivated') |
| `connection_config` | `JSONB` | NOT NULL | — | Encrypted at field level where sensitive |
| `sync_interval_minutes` | `INTEGER` | NULL | `15` | NULL = manual sync only |
| `sync_direction` | `VARCHAR(20)` | NOT NULL | `'inbound'` | CHECK IN ('inbound','outbound','bidirectional') |
| `last_sync_at` | `TIMESTAMPTZ` | NULL | — | — |
| `last_sync_status` | `VARCHAR(20)` | NULL | — | — |
| `error_threshold` | `INTEGER` | NOT NULL | `100` | Max errors before auto-pause |
| `active_version_id` | `UUID` | NULL | — | FK → `integration.connector_versions.id` |
| `ai_generated` | `BOOLEAN` | NOT NULL | `FALSE` | TRUE if created by AI Connector Generator |

**Indexes:**
- `idx_connectors_hospital_id` — B-tree on `hospital_id`
- `idx_connectors_status` — B-tree on `status` WHERE `is_deleted = FALSE`

---

#### Table: `integration.connector_configurations`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `config_key` | `VARCHAR(100)` | NOT NULL | — | — |
| `config_value` | `TEXT` | NOT NULL | — | — |
| `is_encrypted` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `value_type` | `VARCHAR(20)` | NOT NULL | `'string'` | CHECK IN ('string','integer','boolean','json','secret') |

**Indexes:**
- `idx_cc_connector_key` — UNIQUE on (`connector_id`, `config_key`)

---

#### Table: `integration.field_mappings`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `version_id` | `UUID` | NULL | — | FK → `integration.connector_versions.id` |
| `source_table` | `VARCHAR(200)` | NULL | — | Source table/endpoint/path |
| `source_field` | `VARCHAR(200)` | NOT NULL | — | Source column/field name |
| `source_data_type` | `VARCHAR(50)` | NULL | — | — |
| `target_schema` | `VARCHAR(50)` | NOT NULL | — | Target PostgreSQL schema |
| `target_table` | `VARCHAR(100)` | NOT NULL | — | Target table name |
| `target_field` | `VARCHAR(100)` | NOT NULL | — | Target column name |
| `target_data_type` | `VARCHAR(50)` | NOT NULL | — | — |
| `mapping_type` | `VARCHAR(20)` | NOT NULL | `'direct'` | CHECK IN ('direct','transform','computed','constant','lookup') |
| `transform_expression` | `TEXT` | NULL | — | Transformation expression |
| `default_value` | `TEXT` | NULL | — | — |
| `is_required` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `is_key_field` | `BOOLEAN` | NOT NULL | `FALSE` | Used for matching/dedup |
| `mapping_order` | `INTEGER` | NOT NULL | `0` | — |
| `ai_confidence` | `FLOAT` | NULL | — | Confidence if AI-generated |
| `ai_suggested` | `BOOLEAN` | NOT NULL | `FALSE` | — |

**Indexes:**
- `idx_fm_connector_id` — B-tree on `connector_id`
- `idx_fm_target` — B-tree on (`target_schema`, `target_table`, `target_field`)

---

#### Table: `integration.transformation_rules`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `name` | `VARCHAR(100)` | NOT NULL | — | — |
| `rule_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('date_format','unit_conversion','code_mapping','string_normalize','custom_script','lookup','concatenate','split') |
| `source_field` | `VARCHAR(200)` | NOT NULL | — | — |
| `target_field` | `VARCHAR(200)` | NOT NULL | — | — |
| `rule_config` | `JSONB` | NOT NULL | — | Type-specific configuration |
| `execution_order` | `INTEGER` | NOT NULL | `0` | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `integration.validation_rules`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `target_table` | `VARCHAR(100)` | NOT NULL | — | — |
| `target_field` | `VARCHAR(100)` | NOT NULL | — | — |
| `rule_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('required','data_type','range','regex','enum','cross_field','custom') |
| `rule_config` | `JSONB` | NOT NULL | — | — |
| `severity` | `VARCHAR(10)` | NOT NULL | `'error'` | CHECK IN ('error','warning','info') |
| `error_message` | `TEXT` | NOT NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `integration.schema_mappings`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `source_entity` | `VARCHAR(200)` | NOT NULL | — | Source table/resource name |
| `target_entity` | `VARCHAR(100)` | NOT NULL | — | Unified model entity name |
| `mapping_strategy` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('one_to_one','one_to_many','many_to_one','merge') |
| `join_config` | `JSONB` | NULL | — | Join conditions for many-to-one |
| `filter_condition` | `TEXT` | NULL | — | SQL/expression filter |

---

#### Table: `integration.connector_versions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `version_number` | `INTEGER` | NOT NULL | — | — |
| `version_label` | `VARCHAR(50)` | NULL | — | e.g., "v1.2" |
| `config_snapshot` | `JSONB` | NOT NULL | — | Complete connector config at this version |
| `mappings_snapshot` | `JSONB` | NOT NULL | — | Complete field mappings at this version |
| `change_notes` | `TEXT` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'draft'` | CHECK IN ('draft','active','superseded','rollback') |
| `published_at` | `TIMESTAMPTZ` | NULL | — | — |
| `published_by` | `UUID` | NULL | — | FK → `security.users.id` |

**Indexes:**
- `idx_cv_connector_version` — UNIQUE on (`connector_id`, `version_number`)

---

#### Table: `integration.sync_jobs`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `job_type` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('full','incremental','manual','retry') |
| `status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('pending','running','completed','failed','cancelled','partial') |
| `started_at` | `TIMESTAMPTZ` | NULL | — | — |
| `completed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `records_total` | `INTEGER` | NOT NULL | `0` | — |
| `records_processed` | `INTEGER` | NOT NULL | `0` | — |
| `records_created` | `INTEGER` | NOT NULL | `0` | — |
| `records_updated` | `INTEGER` | NOT NULL | `0` | — |
| `records_skipped` | `INTEGER` | NOT NULL | `0` | — |
| `records_failed` | `INTEGER` | NOT NULL | `0` | — |
| `error_summary` | `JSONB` | NULL | — | — |
| `sync_watermark` | `VARCHAR(255)` | NULL | — | Last sync cursor/timestamp for incremental |
| `triggered_by` | `UUID` | NULL | — | FK → `security.users.id` (NULL = scheduled) |
| `duration_ms` | `BIGINT` | NULL | — | — |

**Indexes:**
- `idx_sync_jobs_connector_id` — B-tree on `connector_id`
- `idx_sync_jobs_status` — B-tree on `status`
- `idx_sync_jobs_started_at` — B-tree on `started_at`

---

#### Table: `integration.sync_logs`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `sync_job_id` | `UUID` | NOT NULL | — | FK → `integration.sync_jobs.id` |
| `log_level` | `VARCHAR(10)` | NOT NULL | — | CHECK IN ('info','warning','error','debug') |
| `message` | `TEXT` | NOT NULL | — | — |
| `record_identifier` | `VARCHAR(255)` | NULL | — | Source record ID |
| `source_table` | `VARCHAR(200)` | NULL | — | — |
| `target_table` | `VARCHAR(100)` | NULL | — | — |
| `error_code` | `VARCHAR(50)` | NULL | — | — |
| `metadata` | `JSONB` | NULL | — | — |

**Partitioning:** Range partitioned by `created_at` (monthly).

---

#### Table: `integration.error_queue`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `sync_job_id` | `UUID` | NOT NULL | — | FK → `integration.sync_jobs.id` |
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `source_record_id` | `VARCHAR(255)` | NULL | — | — |
| `source_data` | `JSONB` | NOT NULL | — | Original raw data |
| `error_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('validation','transformation','mapping','connection','timeout','duplicate','unknown') |
| `error_message` | `TEXT` | NOT NULL | — | — |
| `error_details` | `JSONB` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('pending','retrying','resolved','dead_letter','manual_review') |
| `retry_count` | `INTEGER` | NOT NULL | `0` | — |
| `max_retries` | `INTEGER` | NOT NULL | `3` | — |
| `next_retry_at` | `TIMESTAMPTZ` | NULL | — | — |
| `resolved_at` | `TIMESTAMPTZ` | NULL | — | — |
| `resolved_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `resolution_notes` | `TEXT` | NULL | — | — |

**Indexes:**
- `idx_error_queue_status` — B-tree on `status` WHERE `status IN ('pending','retrying')`
- `idx_error_queue_connector_id` — B-tree on `connector_id`
- `idx_error_queue_next_retry` — B-tree on `next_retry_at` WHERE `status = 'retrying'`

---

#### Table: `integration.webhook_configurations`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `event_type` | `VARCHAR(50)` | NOT NULL | — | e.g., 'patient.created', 'lab_result.updated' |
| `webhook_url` | `VARCHAR(500)` | NOT NULL | — | — |
| `secret_hash` | `VARCHAR(255)` | NOT NULL | — | HMAC signing secret |
| `http_method` | `VARCHAR(10)` | NOT NULL | `'POST'` | — |
| `headers` | `JSONB` | NULL | — | Custom headers |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |
| `last_triggered_at` | `TIMESTAMPTZ` | NULL | — | — |
| `failure_count` | `INTEGER` | NOT NULL | `0` | — |

---

#### Table: `integration.api_credentials`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `connector_id` | `UUID` | NOT NULL | — | FK → `integration.connectors.id` |
| `auth_type` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('api_key','basic','oauth2','bearer','certificate') |
| `credentials_encrypted` | `BYTEA` | NOT NULL | — | AES-256 encrypted credential blob |
| `token_url` | `VARCHAR(500)` | NULL | — | For OAuth2 |
| `client_id` | `VARCHAR(255)` | NULL | — | For OAuth2 |
| `scopes` | `TEXT[]` | NULL | — | For OAuth2 |
| `token_expires_at` | `TIMESTAMPTZ` | NULL | — | Cached token expiry |
| `certificate_fingerprint` | `VARCHAR(255)` | NULL | — | For certificate auth |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `integration.hospital_metadata`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `his_vendor` | `VARCHAR(100)` | NULL | — | e.g., 'Epic', 'Cerner', 'Custom' |
| `his_version` | `VARCHAR(50)` | NULL | — | — |
| `supported_standards` | `TEXT[]` | NULL | — | e.g., {'FHIR R4', 'HL7 v2.5'} |
| `database_type` | `VARCHAR(50)` | NULL | — | — |
| `total_patients` | `INTEGER` | NULL | — | — |
| `total_doctors` | `INTEGER` | NULL | — | — |
| `last_health_check_at` | `TIMESTAMPTZ` | NULL | — | — |
| `health_status` | `VARCHAR(20)` | NULL | — | — |
| `notes` | `TEXT` | NULL | — | — |
| `custom_fields` | `JSONB` | NULL | — | — |

**Indexes:**
- `idx_hospital_meta_hospital_id` — UNIQUE on `hospital_id`

---

### Schema: `core`

---

#### Table: `core.patients`

> [!IMPORTANT]
> This is the **Master Patient Index (MPI)** — the single canonical patient record across all hospitals.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `enterprise_id` | `VARCHAR(20)` | NOT NULL | — | UNIQUE. System-generated enterprise patient ID (e.g., 'EP-000001') |
| `first_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `middle_name` | `VARCHAR(100)` | NULL | — | — |
| `last_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `date_of_birth` | `DATE` | NOT NULL | — | — |
| `gender` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('male','female','other','unknown') |
| `blood_group` | `VARCHAR(5)` | NULL | — | CHECK IN ('A+','A-','B+','B-','AB+','AB-','O+','O-') |
| `marital_status` | `VARCHAR(20)` | NULL | — | — |
| `nationality` | `VARCHAR(100)` | NULL | — | — |
| `language_preferred` | `VARCHAR(50)` | NULL | — | — |
| `email` | `CITEXT` | NULL | — | — |
| `phone_primary` | `VARCHAR(20)` | NULL | — | — |
| `phone_secondary` | `VARCHAR(20)` | NULL | — | — |
| `address_line_1` | `TEXT` | NULL | — | — |
| `address_line_2` | `TEXT` | NULL | — | — |
| `city` | `VARCHAR(100)` | NULL | — | — |
| `state` | `VARCHAR(100)` | NULL | — | — |
| `country` | `VARCHAR(100)` | NULL | — | — |
| `postal_code` | `VARCHAR(20)` | NULL | — | — |
| `primary_hospital_id` | `UUID` | NULL | — | FK → `integration.hospitals.id` |
| `user_id` | `UUID` | NULL | — | FK → `security.users.id` (if patient has portal access) |
| `photo_url` | `VARCHAR(500)` | NULL | — | — |
| `is_deceased` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `deceased_date` | `DATE` | NULL | — | — |
| `data_completeness_score` | `FLOAT` | NULL | — | 0.0–1.0 calculated score |

**Indexes:**
- `idx_patients_enterprise_id` — UNIQUE on `enterprise_id`
- `idx_patients_name_dob` — B-tree on (`last_name`, `first_name`, `date_of_birth`)
- `idx_patients_name_trgm` — GIN using `pg_trgm` on `(first_name || ' ' || last_name)` for fuzzy search
- `idx_patients_phone` — B-tree on `phone_primary`
- `idx_patients_email` — B-tree on `email` WHERE `email IS NOT NULL`
- `idx_patients_hospital` — B-tree on `primary_hospital_id`

---

#### Table: `core.patient_identifiers`

**Purpose:** Maps a patient to their local ID at each hospital. A patient may have IDs at many hospitals.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `identifier_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('mrn','national_id','insurance_id','passport','ssn','custom') |
| `identifier_value` | `VARCHAR(100)` | NOT NULL | — | — |
| `is_primary` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `effective_from` | `DATE` | NULL | — | — |
| `effective_to` | `DATE` | NULL | — | — |

**Indexes:**
- `idx_pi_patient_hospital` — B-tree on (`patient_id`, `hospital_id`)
- `idx_pi_identifier` — UNIQUE on (`hospital_id`, `identifier_type`, `identifier_value`) WHERE `is_deleted = FALSE`
- `idx_pi_value` — B-tree on `identifier_value`

---

#### Table: `core.patient_contacts`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `relationship` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('spouse','parent','child','sibling','guardian','emergency','other') |
| `name` | `VARCHAR(200)` | NOT NULL | — | — |
| `phone` | `VARCHAR(20)` | NULL | — | — |
| `email` | `CITEXT` | NULL | — | — |
| `is_emergency_contact` | `BOOLEAN` | NOT NULL | `FALSE` | — |

---

#### Table: `core.patient_insurance`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `provider_name` | `VARCHAR(200)` | NOT NULL | — | — |
| `policy_number` | `VARCHAR(100)` | NOT NULL | — | — |
| `group_number` | `VARCHAR(100)` | NULL | — | — |
| `coverage_type` | `VARCHAR(50)` | NULL | — | — |
| `effective_from` | `DATE` | NOT NULL | — | — |
| `effective_to` | `DATE` | NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `core.patient_merge_history`

**Purpose:** Tracks every patient merge/unmerge for auditability and rollback.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `surviving_patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `merged_patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `merge_type` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('auto','manual') |
| `merge_reason` | `TEXT` | NULL | — | — |
| `match_confidence` | `FLOAT` | NULL | — | — |
| `data_before_merge` | `JSONB` | NOT NULL | — | Snapshot of merged patient data |
| `performed_by` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `is_reversed` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `reversed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `reversed_by` | `UUID` | NULL | — | — |

---

#### Table: `core.duplicate_detection_queue`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_a_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `patient_b_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `match_score` | `FLOAT` | NOT NULL | — | 0.0–1.0 |
| `match_fields` | `JSONB` | NOT NULL | — | Which fields matched and how |
| `status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('pending','confirmed_duplicate','not_duplicate','merged') |
| `reviewed_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `reviewed_at` | `TIMESTAMPTZ` | NULL | — | — |

**Indexes:**
- `idx_dup_detection_pair` — UNIQUE on (`LEAST(patient_a_id, patient_b_id)`, `GREATEST(patient_a_id, patient_b_id)`)
- `idx_dup_detection_status` — B-tree on `status` WHERE `status = 'pending'`

---

#### Table: `core.doctors`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id`, UNIQUE |
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `department_id` | `UUID` | NULL | — | FK → `integration.departments.id` |
| `license_number` | `VARCHAR(50)` | NOT NULL | — | — |
| `specialization` | `VARCHAR(100)` | NOT NULL | — | — |
| `sub_specialization` | `VARCHAR(100)` | NULL | — | — |
| `qualification` | `VARCHAR(200)` | NOT NULL | — | — |
| `experience_years` | `INTEGER` | NULL | — | CHECK ≥ 0 |
| `consultation_fee` | `DECIMAL(10,2)` | NULL | — | — |
| `bio` | `TEXT` | NULL | — | — |
| `languages_spoken` | `TEXT[]` | NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

**Indexes:**
- `idx_doctors_user_id` — UNIQUE on `user_id`
- `idx_doctors_hospital_id` — B-tree on `hospital_id`
- `idx_doctors_specialization` — B-tree on `specialization`

---

#### Table: `core.encounters`

**Purpose:** Represents a clinical encounter/visit — FHIR `Encounter` equivalent. This is the central entity connecting a patient, doctor, hospital, and all clinical activities that happen during a visit.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `doctor_id` | `UUID` | NULL | — | FK → `core.doctors.id` |
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `department_id` | `UUID` | NULL | — | FK → `integration.departments.id` |
| `encounter_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('outpatient','inpatient','emergency','teleconsultation','home_visit','day_case') |
| `status` | `VARCHAR(20)` | NOT NULL | `'planned'` | CHECK IN ('planned','arrived','in_progress','on_hold','completed','cancelled','discharged') |
| `priority` | `VARCHAR(20)` | NULL | — | CHECK IN ('routine','urgent','emergency','stat') |
| `admission_date` | `TIMESTAMPTZ` | NULL | — | — |
| `discharge_date` | `TIMESTAMPTZ` | NULL | — | — |
| `chief_complaint` | `TEXT` | NULL | — | — |
| `discharge_summary` | `TEXT` | NULL | — | — |
| `discharge_disposition` | `VARCHAR(50)` | NULL | — | — |
| `length_of_stay_days` | `INTEGER` | NULL | — | Computed: discharge - admission |
| `source_system_id` | `VARCHAR(255)` | NULL | — | Original ID from hospital system |
| `source_hospital_id` | `UUID` | NULL | — | FK → `integration.hospitals.id` |

**Indexes:**
- `idx_encounters_patient_id` — B-tree on `patient_id`
- `idx_encounters_doctor_id` — B-tree on `doctor_id`
- `idx_encounters_hospital_id` — B-tree on `hospital_id`
- `idx_encounters_admission_date` — B-tree on `admission_date`
- `idx_encounters_status` — B-tree on `status`
- `idx_encounters_source` — B-tree on (`source_hospital_id`, `source_system_id`) — for deduplication

---

#### Table: `core.appointments`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `doctor_id` | `UUID` | NOT NULL | — | FK → `core.doctors.id` |
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `department_id` | `UUID` | NULL | — | FK → `integration.departments.id` |
| `encounter_id` | `UUID` | NULL | — | FK → `core.encounters.id` (linked after check-in) |
| `scheduled_start` | `TIMESTAMPTZ` | NOT NULL | — | — |
| `scheduled_end` | `TIMESTAMPTZ` | NOT NULL | — | — |
| `actual_start` | `TIMESTAMPTZ` | NULL | — | — |
| `actual_end` | `TIMESTAMPTZ` | NULL | — | — |
| `appointment_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('consultation','follow_up','procedure','lab','imaging','vaccination','teleconsult') |
| `status` | `VARCHAR(20)` | NOT NULL | `'scheduled'` | CHECK IN ('scheduled','confirmed','checked_in','in_progress','completed','cancelled','no_show','rescheduled') |
| `reason` | `TEXT` | NULL | — | — |
| `cancellation_reason` | `TEXT` | NULL | — | — |
| `notes` | `TEXT` | NULL | — | — |
| `source_system_id` | `VARCHAR(255)` | NULL | — | — |

**Indexes:**
- `idx_appt_patient_id` — B-tree on `patient_id`
- `idx_appt_doctor_id` — B-tree on `doctor_id`
- `idx_appt_scheduled_start` — B-tree on `scheduled_start`
- `idx_appt_status` — B-tree on `status`

---

#### Table: `core.diagnoses`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `encounter_id` | `UUID` | NOT NULL | — | FK → `core.encounters.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `doctor_id` | `UUID` | NULL | — | FK → `core.doctors.id` |
| `icd10_code` | `VARCHAR(10)` | NOT NULL | — | — |
| `icd10_description` | `VARCHAR(500)` | NOT NULL | — | — |
| `snomed_code` | `VARCHAR(20)` | NULL | — | — |
| `diagnosis_type` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('primary','secondary','admitting','discharge','differential') |
| `severity` | `VARCHAR(20)` | NULL | — | CHECK IN ('mild','moderate','severe','critical') |
| `clinical_status` | `VARCHAR(20)` | NOT NULL | `'active'` | CHECK IN ('active','recurrence','relapse','inactive','remission','resolved') |
| `onset_date` | `DATE` | NULL | — | — |
| `resolution_date` | `DATE` | NULL | — | — |
| `notes` | `TEXT` | NULL | — | — |

**Indexes:**
- `idx_diagnoses_patient_id` — B-tree on `patient_id`
- `idx_diagnoses_encounter_id` — B-tree on `encounter_id`
- `idx_diagnoses_icd10` — B-tree on `icd10_code`
- `idx_diagnoses_clinical_status` — B-tree on `clinical_status`

---

#### Table: `core.medications`

**Purpose:** Master medication catalog — reference table, not patient-specific.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(300)` | NOT NULL | — | — |
| `generic_name` | `VARCHAR(300)` | NULL | — | — |
| `brand_name` | `VARCHAR(300)` | NULL | — | — |
| `rxnorm_code` | `VARCHAR(20)` | NULL | — | — |
| `atc_code` | `VARCHAR(10)` | NULL | — | Anatomical Therapeutic Chemical code |
| `dosage_form` | `VARCHAR(50)` | NULL | — | e.g., tablet, capsule, injection |
| `strength` | `VARCHAR(50)` | NULL | — | e.g., '500mg' |
| `unit` | `VARCHAR(20)` | NULL | — | — |
| `manufacturer` | `VARCHAR(200)` | NULL | — | — |
| `is_controlled` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |
| `contraindications` | `TEXT` | NULL | — | — |

**Indexes:**
- `idx_medications_name` — B-tree on `name`
- `idx_medications_rxnorm` — B-tree on `rxnorm_code` WHERE `rxnorm_code IS NOT NULL`
- `idx_medications_name_trgm` — GIN using `pg_trgm` on `name` for fuzzy search

---

#### Table: `core.prescriptions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `encounter_id` | `UUID` | NULL | — | FK → `core.encounters.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `doctor_id` | `UUID` | NOT NULL | — | FK → `core.doctors.id` |
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `prescribed_date` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'active'` | CHECK IN ('active','completed','cancelled','on_hold','expired') |
| `notes` | `TEXT` | NULL | — | — |
| `source_system_id` | `VARCHAR(255)` | NULL | — | — |

**Indexes:**
- `idx_prescriptions_patient_id` — B-tree on `patient_id`
- `idx_prescriptions_encounter_id` — B-tree on `encounter_id`

---

#### Table: `core.prescription_items`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `prescription_id` | `UUID` | NOT NULL | — | FK → `core.prescriptions.id` |
| `medication_id` | `UUID` | NOT NULL | — | FK → `core.medications.id` |
| `dosage` | `VARCHAR(100)` | NOT NULL | — | e.g., '500mg' |
| `frequency` | `VARCHAR(100)` | NOT NULL | — | e.g., 'twice daily' |
| `route` | `VARCHAR(50)` | NULL | — | CHECK IN ('oral','intravenous','intramuscular','topical','sublingual','inhaled','rectal','ophthalmic','other') |
| `duration_days` | `INTEGER` | NULL | — | — |
| `quantity` | `INTEGER` | NULL | — | — |
| `refills_allowed` | `INTEGER` | NOT NULL | `0` | — |
| `refills_used` | `INTEGER` | NOT NULL | `0` | — |
| `instructions` | `TEXT` | NULL | — | — |
| `start_date` | `DATE` | NOT NULL | — | — |
| `end_date` | `DATE` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'active'` | CHECK IN ('active','completed','discontinued','substituted') |
| `discontinuation_reason` | `TEXT` | NULL | — | — |

---

#### Table: `core.allergies`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `allergen` | `VARCHAR(200)` | NOT NULL | — | — |
| `allergen_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('drug','food','environmental','biologic','other') |
| `reaction` | `TEXT` | NULL | — | — |
| `severity` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('mild','moderate','severe','life_threatening') |
| `clinical_status` | `VARCHAR(20)` | NOT NULL | `'active'` | CHECK IN ('active','inactive','resolved') |
| `onset_date` | `DATE` | NULL | — | — |
| `recorded_by` | `UUID` | NULL | — | FK → `core.doctors.id` |

---

#### Table: `core.lab_orders`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `encounter_id` | `UUID` | NULL | — | FK → `core.encounters.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `doctor_id` | `UUID` | NULL | — | FK → `core.doctors.id` |
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `order_number` | `VARCHAR(50)` | NOT NULL | — | — |
| `order_type` | `VARCHAR(50)` | NOT NULL | — | e.g., 'blood_work', 'urinalysis', 'microbiology' |
| `status` | `VARCHAR(20)` | NOT NULL | `'ordered'` | CHECK IN ('ordered','specimen_collected','in_progress','completed','cancelled') |
| `priority` | `VARCHAR(20)` | NOT NULL | `'routine'` | CHECK IN ('routine','urgent','stat') |
| `ordered_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `specimen_collected_at` | `TIMESTAMPTZ` | NULL | — | — |
| `results_available_at` | `TIMESTAMPTZ` | NULL | — | — |
| `notes` | `TEXT` | NULL | — | — |
| `source_system_id` | `VARCHAR(255)` | NULL | — | — |

---

#### Table: `core.lab_results`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `lab_order_id` | `UUID` | NOT NULL | — | FK → `core.lab_orders.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `test_name` | `VARCHAR(200)` | NOT NULL | — | — |
| `loinc_code` | `VARCHAR(20)` | NULL | — | Standardized lab test code |
| `result_value` | `VARCHAR(200)` | NULL | — | — |
| `result_numeric` | `DECIMAL(18,6)` | NULL | — | Parsed numeric for trending |
| `unit` | `VARCHAR(50)` | NULL | — | — |
| `reference_range_low` | `DECIMAL(18,6)` | NULL | — | — |
| `reference_range_high` | `DECIMAL(18,6)` | NULL | — | — |
| `reference_range_text` | `VARCHAR(200)` | NULL | — | Human-readable range |
| `abnormal_flag` | `VARCHAR(10)` | NULL | — | CHECK IN ('normal','low','high','critical_low','critical_high','abnormal') |
| `interpretation` | `TEXT` | NULL | — | — |
| `performed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'final'` | CHECK IN ('registered','preliminary','final','amended','corrected','cancelled') |

**Indexes:**
- `idx_lab_results_patient_id` — B-tree on `patient_id`
- `idx_lab_results_loinc` — B-tree on `loinc_code`
- `idx_lab_results_abnormal` — B-tree on `abnormal_flag` WHERE `abnormal_flag NOT IN ('normal')` AND `abnormal_flag IS NOT NULL`

---

#### Table: `core.observations`

**Purpose:** FHIR `Observation` equivalent. Stores vitals, measurements, and clinical observations.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `encounter_id` | `UUID` | NULL | — | FK → `core.encounters.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `doctor_id` | `UUID` | NULL | — | FK → `core.doctors.id` |
| `category` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('vital_signs','laboratory','social_history','imaging','exam','procedure','survey') |
| `observation_code` | `VARCHAR(20)` | NULL | — | LOINC code |
| `observation_name` | `VARCHAR(200)` | NOT NULL | — | — |
| `value_string` | `VARCHAR(500)` | NULL | — | — |
| `value_numeric` | `DECIMAL(18,6)` | NULL | — | — |
| `value_boolean` | `BOOLEAN` | NULL | — | — |
| `unit` | `VARCHAR(50)` | NULL | — | — |
| `reference_range` | `VARCHAR(100)` | NULL | — | — |
| `interpretation` | `VARCHAR(30)` | NULL | — | — |
| `observed_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `body_site` | `VARCHAR(100)` | NULL | — | — |
| `method` | `VARCHAR(100)` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'final'` | CHECK IN ('registered','preliminary','final','amended','cancelled') |

---

#### Table: `core.clinical_notes`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `encounter_id` | `UUID` | NOT NULL | — | FK → `core.encounters.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `author_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `note_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('progress','admission','discharge','consultation','nursing','operative','pathology') |
| `title` | `VARCHAR(200)` | NULL | — | — |
| `content` | `TEXT` | NOT NULL | — | — |
| `content_format` | `VARCHAR(20)` | NOT NULL | `'plain_text'` | CHECK IN ('plain_text','markdown','html') |
| `is_addendum` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `parent_note_id` | `UUID` | NULL | — | FK → self (for addenda) |
| `signed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `signed_by` | `UUID` | NULL | — | FK → `security.users.id` |

---

#### Table: `core.imaging_studies`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `encounter_id` | `UUID` | NULL | — | FK → `core.encounters.id` |
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `doctor_id` | `UUID` | NULL | — | FK → `core.doctors.id` (ordering physician) |
| `hospital_id` | `UUID` | NOT NULL | — | FK → `integration.hospitals.id` |
| `study_type` | `VARCHAR(50)` | NOT NULL | — | e.g., 'x_ray', 'ct_scan', 'mri', 'ultrasound', 'pet_scan' |
| `modality` | `VARCHAR(10)` | NOT NULL | — | DICOM modality code: CR, CT, MR, US, etc. |
| `body_part` | `VARCHAR(100)` | NOT NULL | — | — |
| `study_date` | `TIMESTAMPTZ` | NOT NULL | — | — |
| `accession_number` | `VARCHAR(50)` | NULL | — | — |
| `study_description` | `TEXT` | NULL | — | — |
| `number_of_series` | `INTEGER` | NULL | — | — |
| `number_of_instances` | `INTEGER` | NULL | — | — |
| `report_text` | `TEXT` | NULL | — | Radiology report |
| `impression` | `TEXT` | NULL | — | — |
| `pacs_url` | `VARCHAR(500)` | NULL | — | Link to image in hospital PACS |
| `thumbnail_url` | `VARCHAR(500)` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'completed'` | CHECK IN ('requested','in_progress','completed','cancelled') |
| `reported_by` | `UUID` | NULL | — | FK → `core.doctors.id` (radiologist) |
| `source_system_id` | `VARCHAR(255)` | NULL | — | — |

---

#### Table: `core.medical_documents`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `encounter_id` | `UUID` | NULL | — | FK → `core.encounters.id` |
| `hospital_id` | `UUID` | NULL | — | FK → `integration.hospitals.id` |
| `uploaded_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `document_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('lab_report','prescription','discharge_summary','imaging_report','consent_form','insurance','referral','medical_certificate','other') |
| `title` | `VARCHAR(200)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `file_name` | `VARCHAR(255)` | NOT NULL | — | — |
| `file_path` | `VARCHAR(500)` | NOT NULL | — | Path in object storage |
| `file_size_bytes` | `BIGINT` | NOT NULL | — | — |
| `mime_type` | `VARCHAR(100)` | NOT NULL | — | — |
| `file_hash` | `VARCHAR(64)` | NOT NULL | — | SHA-256 for integrity |
| `ocr_status` | `VARCHAR(20)` | NULL | — | CHECK IN ('pending','processing','completed','failed','not_applicable') |
| `is_verified` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `verified_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `verified_at` | `TIMESTAMPTZ` | NULL | — | — |
| `source_connector_id` | `UUID` | NULL | — | FK → `integration.connectors.id` |

---

#### Table: `core.notifications`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `title` | `VARCHAR(200)` | NOT NULL | — | — |
| `message` | `TEXT` | NOT NULL | — | — |
| `type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('appointment','lab_result','prescription','system','security','ai_alert','document','research') |
| `priority` | `VARCHAR(10)` | NOT NULL | `'normal'` | CHECK IN ('low','normal','high','urgent') |
| `is_read` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `read_at` | `TIMESTAMPTZ` | NULL | — | — |
| `action_url` | `VARCHAR(500)` | NULL | — | Deep link into portal |
| `metadata` | `JSONB` | NULL | — | — |
| `channel` | `VARCHAR(20)` | NOT NULL | `'in_app'` | CHECK IN ('in_app','email','sms','push') |
| `sent_at` | `TIMESTAMPTZ` | NULL | — | — |
| `delivery_status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('pending','sent','delivered','failed') |
| `expires_at` | `TIMESTAMPTZ` | NULL | — | — |

**Indexes:**
- `idx_notifications_user_id` — B-tree on `user_id`
- `idx_notifications_is_read` — B-tree on (`user_id`, `is_read`) WHERE `is_read = FALSE`

---

### Schema: `ai`

---

#### Table: `ai.model_registry`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `model_name` | `VARCHAR(100)` | NOT NULL | — | — |
| `model_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('classification','regression','nlp','llm','ner','embedding') |
| `version` | `VARCHAR(20)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `framework` | `VARCHAR(50)` | NOT NULL | — | e.g., 'xgboost', 'sklearn', 'pytorch', 'onnx' |
| `artifact_path` | `VARCHAR(500)` | NOT NULL | — | Path in object storage |
| `artifact_hash` | `VARCHAR(64)` | NOT NULL | — | SHA-256 of model file |
| `input_schema` | `JSONB` | NOT NULL | — | Expected input features |
| `output_schema` | `JSONB` | NOT NULL | — | Output format |
| `training_metadata` | `JSONB` | NULL | — | Dataset, hyperparams, metrics |
| `accuracy` | `FLOAT` | NULL | — | — |
| `precision_score` | `FLOAT` | NULL | — | — |
| `recall` | `FLOAT` | NULL | — | — |
| `f1_score` | `FLOAT` | NULL | — | — |
| `auc_roc` | `FLOAT` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'staging'` | CHECK IN ('staging','active','deprecated','archived') |
| `deployed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `deprecated_at` | `TIMESTAMPTZ` | NULL | — | — |

**Indexes:**
- `idx_model_registry_name_version` — UNIQUE on (`model_name`, `version`)
- `idx_model_registry_status` — B-tree on `status`

---

#### Table: `ai.disease_predictions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `model_id` | `UUID` | NOT NULL | — | FK → `ai.model_registry.id` |
| `disease_code` | `VARCHAR(10)` | NOT NULL | — | ICD-10 |
| `disease_name` | `VARCHAR(300)` | NOT NULL | — | — |
| `risk_probability` | `FLOAT` | NOT NULL | — | 0.0–1.0 |
| `confidence` | `FLOAT` | NOT NULL | — | — |
| `risk_level` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('low','moderate','high','critical') |
| `contributing_factors` | `JSONB` | NOT NULL | — | Ordered list of factors |
| `input_features` | `JSONB` | NOT NULL | — | Feature values used |
| `prediction_date` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `is_reviewed` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `reviewed_by` | `UUID` | NULL | — | FK → `core.doctors.id` |
| `review_notes` | `TEXT` | NULL | — | — |
| `clinical_action_taken` | `VARCHAR(50)` | NULL | — | — |

**Indexes:**
- `idx_disease_pred_patient_id` — B-tree on `patient_id`
- `idx_disease_pred_risk_level` — B-tree on `risk_level`
- `idx_disease_pred_date` — B-tree on `prediction_date`

---

#### Table: `ai.readmission_predictions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `encounter_id` | `UUID` | NOT NULL | — | FK → `core.encounters.id` (discharge encounter) |
| `model_id` | `UUID` | NOT NULL | — | FK → `ai.model_registry.id` |
| `risk_probability` | `FLOAT` | NOT NULL | — | — |
| `risk_level` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('low','moderate','high','critical') |
| `prediction_window_days` | `INTEGER` | NOT NULL | `30` | — |
| `contributing_factors` | `JSONB` | NOT NULL | — | — |
| `input_features` | `JSONB` | NOT NULL | — | — |
| `actual_readmitted` | `BOOLEAN` | NULL | — | Ground truth (filled later) |
| `actual_readmission_date` | `DATE` | NULL | — | — |
| `prediction_date` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

---

#### Table: `ai.risk_scores`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `model_id` | `UUID` | NOT NULL | — | FK → `ai.model_registry.id` |
| `score` | `FLOAT` | NOT NULL | — | 0–100 composite score |
| `risk_level` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('low','moderate','high','critical') |
| `component_scores` | `JSONB` | NOT NULL | — | Breakdown by factor |
| `valid_from` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `valid_until` | `TIMESTAMPTZ` | NULL | — | — |
| `is_current` | `BOOLEAN` | NOT NULL | `TRUE` | — |

**Indexes:**
- `idx_risk_scores_patient_current` — B-tree on (`patient_id`) WHERE `is_current = TRUE`

---

#### Table: `ai.xai_results`

**Purpose:** Stores SHAP/LIME explainability output for every prediction.

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `prediction_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('disease','readmission','risk_score') |
| `prediction_id` | `UUID` | NOT NULL | — | Polymorphic FK to any prediction table |
| `explanation_method` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('shap','lime','feature_importance') |
| `feature_importance` | `JSONB` | NOT NULL | — | [{feature, value, importance, direction}] |
| `natural_language_explanation` | `TEXT` | NULL | — | LLM-generated explanation |
| `visualization_data` | `JSONB` | NULL | — | Data for rendering charts |

---

#### Table: `ai.drug_interaction_results`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `prescription_id` | `UUID` | NULL | — | FK → `core.prescriptions.id` |
| `medication_a_id` | `UUID` | NOT NULL | — | FK → `core.medications.id` |
| `medication_b_id` | `UUID` | NULL | — | FK → `core.medications.id` (NULL = drug-allergy) |
| `interaction_type` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('drug_drug','drug_allergy','drug_condition','drug_food') |
| `severity` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('contraindicated','major','moderate','minor') |
| `description` | `TEXT` | NOT NULL | — | — |
| `clinical_effect` | `TEXT` | NULL | — | — |
| `recommendation` | `TEXT` | NULL | — | — |
| `source` | `VARCHAR(50)` | NOT NULL | — | e.g., 'rxnorm', 'custom_rules' |
| `is_overridden` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `overridden_by` | `UUID` | NULL | — | FK → `core.doctors.id` |
| `override_reason` | `TEXT` | NULL | — | — |

---

#### Table: `ai.ai_patient_summaries`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `summary_type` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('brief','detailed','discharge','handoff','specialist') |
| `time_range_start` | `TIMESTAMPTZ` | NULL | — | — |
| `time_range_end` | `TIMESTAMPTZ` | NULL | — | — |
| `content` | `TEXT` | NOT NULL | — | LLM-generated summary |
| `model_used` | `VARCHAR(50)` | NOT NULL | — | — |
| `input_token_count` | `INTEGER` | NULL | — | — |
| `output_token_count` | `INTEGER` | NULL | — | — |
| `generated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `expires_at` | `TIMESTAMPTZ` | NULL | — | Cache TTL |
| `requested_by` | `UUID` | NULL | — | FK → `security.users.id` |

---

#### Table: `ai.medical_timelines`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `event_date` | `TIMESTAMPTZ` | NOT NULL | — | — |
| `event_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('encounter','diagnosis','procedure','medication','lab_result','imaging','allergy','immunization','referral') |
| `event_title` | `VARCHAR(300)` | NOT NULL | — | — |
| `event_description` | `TEXT` | NULL | — | — |
| `severity` | `VARCHAR(20)` | NULL | — | — |
| `source_table` | `VARCHAR(100)` | NOT NULL | — | — |
| `source_record_id` | `UUID` | NOT NULL | — | — |
| `hospital_id` | `UUID` | NULL | — | FK → `integration.hospitals.id` |
| `ai_narrative` | `TEXT` | NULL | — | AI-generated narrative for this event |
| `is_significant` | `BOOLEAN` | NOT NULL | `FALSE` | AI-determined clinical significance |

**Indexes:**
- `idx_timeline_patient_date` — B-tree on (`patient_id`, `event_date` DESC)
- `idx_timeline_event_type` — B-tree on `event_type`

---

#### Table: `ai.ai_chat_sessions`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `patient_id` | `UUID` | NULL | — | FK → `core.patients.id` (if patient-specific) |
| `session_title` | `VARCHAR(200)` | NULL | — | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'active'` | CHECK IN ('active','ended','archived') |
| `total_messages` | `INTEGER` | NOT NULL | `0` | — |
| `total_tokens_used` | `INTEGER` | NOT NULL | `0` | — |
| `last_message_at` | `TIMESTAMPTZ` | NULL | — | — |

---

#### Table: `ai.ai_chat_messages`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `session_id` | `UUID` | NOT NULL | — | FK → `ai.ai_chat_sessions.id` |
| `role` | `VARCHAR(10)` | NOT NULL | — | CHECK IN ('user','assistant','system') |
| `content` | `TEXT` | NOT NULL | — | — |
| `token_count` | `INTEGER` | NULL | — | — |
| `model_used` | `VARCHAR(50)` | NULL | — | — |
| `latency_ms` | `INTEGER` | NULL | — | — |
| `context_sources` | `JSONB` | NULL | — | Patient data used as context |
| `citations` | `JSONB` | NULL | — | [{source, chunk_id, relevance_score}] |
| `feedback_rating` | `INTEGER` | NULL | — | 1-5 doctor rating |
| `feedback_comment` | `TEXT` | NULL | — | — |

---

#### Table: `ai.rag_sources`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(200)` | NOT NULL | — | — |
| `source_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('clinical_guideline','drug_reference','pubmed','textbook','platform_docs') |
| `source_url` | `VARCHAR(500)` | NULL | — | — |
| `file_path` | `VARCHAR(500)` | NULL | — | Path in object storage |
| `version` | `VARCHAR(50)` | NULL | — | — |
| `last_indexed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `total_chunks` | `INTEGER` | NOT NULL | `0` | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `ai.rag_chunks`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `source_id` | `UUID` | NOT NULL | — | FK → `ai.rag_sources.id` |
| `chunk_index` | `INTEGER` | NOT NULL | — | — |
| `content` | `TEXT` | NOT NULL | — | — |
| `embedding` | `VECTOR(384)` | NOT NULL | — | pgvector; 384 = all-MiniLM-L6-v2 dimensions |
| `metadata` | `JSONB` | NULL | — | Section, page, headings |
| `token_count` | `INTEGER` | NOT NULL | — | — |

**Indexes:**
- `idx_rag_chunks_embedding` — HNSW index on `embedding` using `vector_cosine_ops`
- `idx_rag_chunks_source_id` — B-tree on `source_id`

---

### Schema: `document`

---

#### Table: `document.document_metadata`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `medical_document_id` | `UUID` | NOT NULL | — | FK → `core.medical_documents.id` |
| `page_count` | `INTEGER` | NULL | — | — |
| `language_detected` | `VARCHAR(10)` | NULL | — | — |
| `processing_status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('pending','ocr_processing','classifying','extracting','completed','failed') |
| `processing_started_at` | `TIMESTAMPTZ` | NULL | — | — |
| `processing_completed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `processing_duration_ms` | `INTEGER` | NULL | — | — |
| `error_message` | `TEXT` | NULL | — | — |

---

#### Table: `document.ocr_results`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `document_metadata_id` | `UUID` | NOT NULL | — | FK → `document.document_metadata.id` |
| `page_number` | `INTEGER` | NOT NULL | — | — |
| `raw_text` | `TEXT` | NOT NULL | — | — |
| `confidence_score` | `FLOAT` | NOT NULL | — | 0.0–1.0 |
| `ocr_engine` | `VARCHAR(50)` | NOT NULL | — | e.g., 'tesseract', 'google_vision' |
| `bounding_boxes` | `JSONB` | NULL | — | Word-level bounding boxes |
| `pre_processing_applied` | `TEXT[]` | NULL | — | e.g., {'deskew', 'denoise', 'contrast'} |

---

#### Table: `document.document_classifications`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `document_metadata_id` | `UUID` | NOT NULL | — | FK → `document.document_metadata.id` |
| `predicted_type` | `VARCHAR(30)` | NOT NULL | — | — |
| `confidence` | `FLOAT` | NOT NULL | — | — |
| `model_id` | `UUID` | NULL | — | FK → `ai.model_registry.id` |
| `all_predictions` | `JSONB` | NOT NULL | — | [{type, confidence}] for all classes |
| `is_confirmed` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `confirmed_type` | `VARCHAR(30)` | NULL | — | Human-corrected type |
| `confirmed_by` | `UUID` | NULL | — | — |

---

#### Table: `document.extracted_entities`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `document_metadata_id` | `UUID` | NOT NULL | — | FK → `document.document_metadata.id` |
| `entity_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('medication','dosage','diagnosis','lab_value','date','provider','procedure','vital_sign','allergy') |
| `entity_text` | `VARCHAR(500)` | NOT NULL | — | Raw extracted text |
| `normalized_value` | `VARCHAR(500)` | NULL | — | Standardized value |
| `standard_code` | `VARCHAR(20)` | NULL | — | LOINC, ICD-10, RxNorm |
| `confidence` | `FLOAT` | NOT NULL | — | — |
| `page_number` | `INTEGER` | NULL | — | — |
| `char_offset_start` | `INTEGER` | NULL | — | — |
| `char_offset_end` | `INTEGER` | NULL | — | — |
| `is_verified` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `verified_by` | `UUID` | NULL | — | — |
| `target_table` | `VARCHAR(100)` | NULL | — | Where this entity maps in unified model |
| `target_record_id` | `UUID` | NULL | — | Record created from this entity |

---

#### Table: `document.document_review_queue`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `document_metadata_id` | `UUID` | NOT NULL | — | FK → `document.document_metadata.id` |
| `review_reason` | `VARCHAR(50)` | NOT NULL | — | CHECK IN ('low_ocr_confidence','low_classification_confidence','low_extraction_confidence','auto_update_conflict','manual_request') |
| `status` | `VARCHAR(20)` | NOT NULL | `'pending'` | CHECK IN ('pending','in_review','approved','rejected') |
| `priority` | `INTEGER` | NOT NULL | `0` | Higher = more urgent |
| `assigned_to` | `UUID` | NULL | — | FK → `security.users.id` |
| `reviewed_at` | `TIMESTAMPTZ` | NULL | — | — |
| `reviewer_notes` | `TEXT` | NULL | — | — |

---

### Schema: `research`

---

#### Table: `research.consent_records`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` |
| `consent_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('treatment','data_sharing','research_general','research_specific','marketing','third_party') |
| `status` | `VARCHAR(20)` | NOT NULL | `'active'` | CHECK IN ('active','revoked','expired') |
| `granted_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `expires_at` | `TIMESTAMPTZ` | NULL | — | — |
| `revoked_at` | `TIMESTAMPTZ` | NULL | — | — |
| `revoked_reason` | `TEXT` | NULL | — | — |
| `scope` | `JSONB` | NULL | — | Granular scope (which data categories) |
| `study_id` | `UUID` | NULL | — | FK → `research.research_requests.id` (if study-specific) |
| `consent_document_id` | `UUID` | NULL | — | FK → `core.medical_documents.id` |
| `consent_method` | `VARCHAR(20)` | NOT NULL | `'digital'` | CHECK IN ('digital','paper','verbal') |
| `witness_name` | `VARCHAR(200)` | NULL | — | — |

**Indexes:**
- `idx_consent_patient_id` — B-tree on `patient_id`
- `idx_consent_type_status` — B-tree on (`consent_type`, `status`)

---

#### Table: `research.research_requests`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `requester_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `study_title` | `VARCHAR(500)` | NOT NULL | — | — |
| `study_purpose` | `TEXT` | NOT NULL | — | — |
| `principal_investigator` | `VARCHAR(200)` | NOT NULL | — | — |
| `institution` | `VARCHAR(200)` | NOT NULL | — | — |
| `irb_approval_number` | `VARCHAR(100)` | NULL | — | — |
| `data_elements_requested` | `JSONB` | NOT NULL | — | Which tables/columns needed |
| `cohort_criteria` | `JSONB` | NOT NULL | — | Inclusion/exclusion criteria |
| `estimated_cohort_size` | `INTEGER` | NULL | — | — |
| `intended_use` | `TEXT` | NOT NULL | — | — |
| `data_access_level` | `INTEGER` | NOT NULL | — | 1=aggregate, 2=anon, 3=pseudo, 4=limited |
| `requested_format` | `VARCHAR(20)` | NOT NULL | `'csv'` | CHECK IN ('csv','parquet','fhir_bundle','json') |
| `access_duration_days` | `INTEGER` | NOT NULL | `90` | — |
| `status` | `VARCHAR(20)` | NOT NULL | `'submitted'` | CHECK IN ('submitted','under_review','ethics_approved','steward_approved','generating','completed','rejected','expired') |
| `submitted_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `expires_at` | `TIMESTAMPTZ` | NULL | — | — |

---

#### Table: `research.research_approvals`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `request_id` | `UUID` | NOT NULL | — | FK → `research.research_requests.id` |
| `approver_id` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `approval_role` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('ethics_committee','data_steward','admin') |
| `decision` | `VARCHAR(20)` | NOT NULL | — | CHECK IN ('approved','rejected','changes_requested') |
| `comments` | `TEXT` | NULL | — | — |
| `conditions` | `TEXT` | NULL | — | Conditions attached to approval |
| `decided_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |

---

#### Table: `research.research_datasets`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `request_id` | `UUID` | NOT NULL | — | FK → `research.research_requests.id` |
| `name` | `VARCHAR(200)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `anonymization_method` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('k_anonymity','l_diversity','t_closeness','differential_privacy','synthetic') |
| `k_value` | `INTEGER` | NULL | — | For k-anonymity |
| `record_count` | `INTEGER` | NOT NULL | — | — |
| `column_count` | `INTEGER` | NOT NULL | — | — |
| `file_path` | `VARCHAR(500)` | NOT NULL | — | Object storage path |
| `file_format` | `VARCHAR(20)` | NOT NULL | — | — |
| `file_size_bytes` | `BIGINT` | NOT NULL | — | — |
| `file_hash` | `VARCHAR(64)` | NOT NULL | — | SHA-256 |
| `generated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `expires_at` | `TIMESTAMPTZ` | NOT NULL | — | — |
| `download_count` | `INTEGER` | NOT NULL | `0` | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `research.anonymized_records`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `dataset_id` | `UUID` | NOT NULL | — | FK → `research.research_datasets.id` |
| `pseudonym_id` | `VARCHAR(100)` | NOT NULL | — | HMAC-generated pseudonym |
| `original_patient_id` | `UUID` | NOT NULL | — | FK → `core.patients.id` (restricted access) |
| `anonymization_mapping` | `JSONB` | NOT NULL | — | What was generalized/suppressed |
| `re_identification_risk_score` | `FLOAT` | NULL | — | — |

---

#### Table: `research.dataset_export_history`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `dataset_id` | `UUID` | NOT NULL | — | FK → `research.research_datasets.id` |
| `exported_by` | `UUID` | NOT NULL | — | FK → `security.users.id` |
| `exported_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `ip_address` | `INET` | NOT NULL | — | — |
| `export_format` | `VARCHAR(20)` | NOT NULL | — | — |
| `file_hash` | `VARCHAR(64)` | NOT NULL | — | — |

---

#### Table: `research.privacy_validation_reports`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `dataset_id` | `UUID` | NOT NULL | — | FK → `research.research_datasets.id` |
| `validation_type` | `VARCHAR(30)` | NOT NULL | — | CHECK IN ('k_anonymity_check','l_diversity_check','re_identification_risk','minimum_cell_size','statistical_disclosure') |
| `result` | `VARCHAR(10)` | NOT NULL | — | CHECK IN ('pass','fail','warning') |
| `details` | `JSONB` | NOT NULL | — | — |
| `risk_score` | `FLOAT` | NULL | — | — |
| `validated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | — |
| `validated_by_model` | `VARCHAR(50)` | NULL | — | — |

---

### Schema: `system`

---

#### Table: `system.system_settings`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `key` | `VARCHAR(100)` | NOT NULL | — | UNIQUE |
| `value` | `TEXT` | NOT NULL | — | — |
| `value_type` | `VARCHAR(20)` | NOT NULL | `'string'` | CHECK IN ('string','integer','boolean','json','float') |
| `category` | `VARCHAR(50)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `is_public` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `is_encrypted` | `BOOLEAN` | NOT NULL | `FALSE` | — |

---

#### Table: `system.countries`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(100)` | NOT NULL | — | — |
| `iso2` | `CHAR(2)` | NOT NULL | — | UNIQUE |
| `iso3` | `CHAR(3)` | NOT NULL | — | UNIQUE |
| `phone_code` | `VARCHAR(10)` | NULL | — | — |
| `currency` | `VARCHAR(3)` | NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `system.states`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `country_id` | `UUID` | NOT NULL | — | FK → `system.countries.id` |
| `name` | `VARCHAR(100)` | NOT NULL | — | — |
| `code` | `VARCHAR(10)` | NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `system.cities`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `state_id` | `UUID` | NOT NULL | — | FK → `system.states.id` |
| `name` | `VARCHAR(100)` | NOT NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `system.languages`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `name` | `VARCHAR(50)` | NOT NULL | — | — |
| `iso_code` | `VARCHAR(10)` | NOT NULL | — | UNIQUE |
| `native_name` | `VARCHAR(100)` | NULL | — | — |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | — |

---

#### Table: `system.file_storage`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `file_name` | `VARCHAR(255)` | NOT NULL | — | — |
| `original_name` | `VARCHAR(255)` | NOT NULL | — | — |
| `file_path` | `VARCHAR(500)` | NOT NULL | — | — |
| `mime_type` | `VARCHAR(100)` | NOT NULL | — | — |
| `file_size_bytes` | `BIGINT` | NOT NULL | — | — |
| `file_hash` | `VARCHAR(64)` | NOT NULL | — | SHA-256 |
| `storage_provider` | `VARCHAR(20)` | NOT NULL | `'local'` | CHECK IN ('local','minio','s3','gcs') |
| `bucket` | `VARCHAR(100)` | NULL | — | — |
| `uploaded_by` | `UUID` | NULL | — | FK → `security.users.id` |
| `is_public` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `metadata` | `JSONB` | NULL | — | — |

---

#### Table: `system.activity_logs`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `user_id` | `UUID` | NULL | — | FK → `security.users.id` |
| `activity_type` | `VARCHAR(50)` | NOT NULL | — | — |
| `description` | `TEXT` | NOT NULL | — | — |
| `module` | `VARCHAR(50)` | NOT NULL | — | — |
| `entity_type` | `VARCHAR(100)` | NULL | — | — |
| `entity_id` | `UUID` | NULL | — | — |
| `metadata` | `JSONB` | NULL | — | — |
| `ip_address` | `INET` | NULL | — | — |

**Partitioning:** Range partitioned by `created_at` (monthly).

---

#### Table: `system.feature_flags`

| Column | Type | Nullable | Default | Constraints |
|---|---|---|---|---|
| `key` | `VARCHAR(100)` | NOT NULL | — | UNIQUE |
| `name` | `VARCHAR(200)` | NOT NULL | — | — |
| `description` | `TEXT` | NULL | — | — |
| `is_enabled` | `BOOLEAN` | NOT NULL | `FALSE` | — |
| `rollout_percentage` | `INTEGER` | NOT NULL | `0` | CHECK BETWEEN 0 AND 100 |
| `target_roles` | `TEXT[]` | NULL | — | — |
| `target_hospitals` | `UUID[]` | NULL | — | — |
| `metadata` | `JSONB` | NULL | — | — |

---

## 5. Data Dictionary

### Complete Table Inventory

| # | Schema | Table | Row Estimate (Year 1) | Growth Rate | Partition? |
|---|---|---|---|---|---|
| 1 | security | users | 5,000 | Slow | No |
| 2 | security | roles | 20 | Static | No |
| 3 | security | permissions | 100 | Static | No |
| 4 | security | role_permissions | 200 | Static | No |
| 5 | security | user_roles | 5,000 | Slow | No |
| 6 | security | abac_policies | 50 | Static | No |
| 7 | security | sessions | 10,000 | Fast (ephemeral) | No |
| 8 | security | mfa_settings | 3,000 | Slow | No |
| 9 | security | api_keys | 200 | Slow | No |
| 10 | security | audit_logs | 10,000,000+ | Very fast | **Monthly** |
| 11 | security | login_history | 500,000 | Fast | No |
| 12 | security | break_glass_events | 100 | Very slow | No |
| 13 | security | security_alerts | 5,000 | Moderate | No |
| 14 | security | user_devices | 10,000 | Moderate | No |
| 15 | security | encryption_metadata | 50 | Static | No |
| 16 | security | role_assignment_history | 10,000 | Slow | No |
| 17 | security | access_history | 5,000,000 | Fast | No |
| 18 | integration | hospitals | 50 | Very slow | No |
| 19 | integration | departments | 500 | Slow | No |
| 20 | integration | connector_types | 15 | Static | No |
| 21 | integration | connectors | 100 | Slow | No |
| 22 | integration | connector_configurations | 1,000 | Slow | No |
| 23 | integration | field_mappings | 10,000 | Moderate | No |
| 24 | integration | transformation_rules | 5,000 | Moderate | No |
| 25 | integration | validation_rules | 5,000 | Moderate | No |
| 26 | integration | schema_mappings | 1,000 | Slow | No |
| 27 | integration | connector_versions | 500 | Slow | No |
| 28 | integration | sync_jobs | 500,000 | Fast | No |
| 29 | integration | sync_logs | 5,000,000+ | Very fast | **Monthly** |
| 30 | integration | error_queue | 100,000 | Moderate | No |
| 31 | integration | webhook_configurations | 200 | Slow | No |
| 32 | integration | api_credentials | 100 | Slow | No |
| 33 | integration | hospital_metadata | 50 | Very slow | No |
| 34 | core | patients | 500,000 | Moderate | No |
| 35 | core | patient_identifiers | 1,000,000 | Moderate | No |
| 36 | core | patient_contacts | 500,000 | Slow | No |
| 37 | core | patient_insurance | 300,000 | Slow | No |
| 38 | core | patient_merge_history | 5,000 | Slow | No |
| 39 | core | duplicate_detection_queue | 10,000 | Moderate | No |
| 40 | core | doctors | 5,000 | Slow | No |
| 41 | core | encounters | 2,000,000 | Fast | No |
| 42 | core | appointments | 1,000,000 | Fast | No |
| 43 | core | diagnoses | 3,000,000 | Fast | No |
| 44 | core | medications | 50,000 | Slow (reference) | No |
| 45 | core | prescriptions | 2,000,000 | Fast | No |
| 46 | core | prescription_items | 5,000,000 | Fast | No |
| 47 | core | allergies | 500,000 | Slow | No |
| 48 | core | lab_orders | 1,000,000 | Fast | No |
| 49 | core | lab_results | 5,000,000 | Fast | **Yearly** |
| 50 | core | observations | 5,000,000 | Fast | No |
| 51 | core | clinical_notes | 1,000,000 | Moderate | No |
| 52 | core | imaging_studies | 500,000 | Moderate | No |
| 53 | core | medical_documents | 500,000 | Moderate | No |
| 54 | core | notifications | 2,000,000 | Fast | No |
| 55 | ai | model_registry | 50 | Slow | No |
| 56 | ai | disease_predictions | 1,000,000 | Fast | No |
| 57 | ai | readmission_predictions | 200,000 | Moderate | No |
| 58 | ai | risk_scores | 500,000 | Moderate | No |
| 59 | ai | xai_results | 1,500,000 | Fast | No |
| 60 | ai | drug_interaction_results | 500,000 | Moderate | No |
| 61 | ai | ai_patient_summaries | 200,000 | Moderate | No |
| 62 | ai | medical_timelines | 10,000,000 | Very fast | No |
| 63 | ai | ai_chat_sessions | 100,000 | Moderate | No |
| 64 | ai | ai_chat_messages | 1,000,000 | Fast | No |
| 65 | ai | rag_sources | 100 | Very slow | No |
| 66 | ai | rag_chunks | 500,000 | Moderate | No |
| 67 | document | document_metadata | 500,000 | Moderate | No |
| 68 | document | ocr_results | 1,000,000 | Moderate | No |
| 69 | document | document_classifications | 500,000 | Moderate | No |
| 70 | document | extracted_entities | 5,000,000 | Fast | No |
| 71 | document | document_review_queue | 50,000 | Moderate | No |
| 72 | research | consent_records | 500,000 | Slow | No |
| 73 | research | research_requests | 500 | Very slow | No |
| 74 | research | research_approvals | 1,000 | Very slow | No |
| 75 | research | research_datasets | 200 | Very slow | No |
| 76 | research | anonymized_records | 1,000,000 | Moderate (batch) | No |
| 77 | research | dataset_export_history | 1,000 | Very slow | No |
| 78 | research | privacy_validation_reports | 500 | Very slow | No |
| 79 | system | system_settings | 100 | Static | No |
| 80 | system | countries | 250 | Static | No |
| 81 | system | states | 5,000 | Static | No |
| 82 | system | cities | 50,000 | Static | No |
| 83 | system | languages | 100 | Static | No |
| 84 | system | file_storage | 1,000,000 | Moderate | No |
| 85 | system | activity_logs | 5,000,000+ | Very fast | **Monthly** |
| 86 | system | feature_flags | 50 | Static | No |

**Total: 86 tables across 7 schemas**

---

## 6. Table-by-Table Explanation

### Why Each Table Exists

| Table | Why It Exists |
|---|---|
| **security.users** | Central identity store. Every person who accesses the platform — doctors, patients, admins, researchers — must have a user account. Decoupled from clinical roles (a doctor has a `users` row AND a `core.doctors` row). |
| **security.roles / permissions / role_permissions** | Classic RBAC. Permissions are action+resource granular. Roles bundle permissions. `role_permissions` is the junction. System roles are protected; hospitals can create custom roles. |
| **security.user_roles** | Junction with metadata. Includes `assigned_by` for audit and `expires_at` for time-limited roles (e.g., visiting consultant). |
| **security.abac_policies** | RBAC alone cannot express "a doctor can only view patients at their own hospital." ABAC policies store attribute-based conditions evaluated at runtime alongside RBAC. |
| **security.sessions** | Tracks refresh tokens and active sessions. Enables "log out everywhere" and per-device session management. |
| **security.mfa_settings** | Supports TOTP, SMS, and WebAuthn. A user may have multiple MFA methods; the table allows one row per method per user. |
| **security.api_keys** | Service-to-service and hospital integration authentication. Scoped, rate-limited, and expirable. |
| **security.audit_logs** | Tamper-evident, append-only log. Every significant action is recorded with hash chaining for integrity. This is the medicolegal record of who accessed what and when. |
| **security.login_history** | Separate from audit_logs for efficient querying of login patterns, brute-force detection, and compliance reporting. |
| **security.break_glass_events** | Emergency access override. Records the full lifecycle: activation, access during override, expiry, and post-incident review. Critical for healthcare compliance. |
| **security.security_alerts** | Centralized alert store for the IDS and anomaly detection system. Alerts are triaged and resolved by security administrators. |
| **security.user_devices** | Device fingerprinting enables "trusted device" functionality and anomaly detection (login from unknown device). |
| **security.encryption_metadata** | Tracks which columns are encrypted, with which key, and key version — essential for key rotation without downtime. |
| **security.role_assignment_history** | Immutable history of every role assignment/revocation. Required for compliance audits ("who had access to what at time T?"). |
| **security.access_history** | Resource-level access tracking. Unlike audit_logs (which tracks mutations), this tracks reads — essential for "who viewed this patient's data?" queries. |
| **integration.hospitals** | The registry of all connected hospitals. Every clinical record traces back to a hospital. |
| **integration.departments** | Hospital departments. Doctors belong to departments; encounters happen in departments. |
| **integration.connector_types** | Reference table defining the kinds of connectors available. Each type has a JSON Schema defining what configuration it needs. |
| **integration.connectors** | The actual connector instances. One hospital may have multiple connectors (one REST API for patients, one database connector for labs, one file import for legacy data). |
| **integration.connector_configurations** | Key-value configuration for connectors. Separated from the main `connectors` table because configurations can be numerous and some values are encrypted. |
| **integration.field_mappings** | The heart of the integration engine. Maps every source field to a target field in the unified model. Supports direct mapping, transformations, computed fields, constants, and lookups. |
| **integration.transformation_rules** | Defines how to transform data during integration: date format conversion, unit conversion, code mapping, string normalization. |
| **integration.validation_rules** | Rules that incoming data must pass before being accepted into the unified model. Severity levels allow warnings without blocking. |
| **integration.schema_mappings** | Entity-level mapping (e.g., hospital's `tbl_patients` → unified model's `core.patients`). Supports complex scenarios like splitting one source table into multiple target tables. |
| **integration.connector_versions** | Version control for connector configurations. Enables rollback if a mapping change causes data quality issues. |
| **integration.sync_jobs** | Every synchronization run is tracked as a job with complete statistics: records processed, created, updated, failed. |
| **integration.sync_logs** | Detailed per-record logs within a sync job. Essential for debugging integration issues. |
| **integration.error_queue** | Records that failed during sync. Stores the original source data so it can be reprocessed after fixing the issue. |
| **integration.webhook_configurations** | Allows hospitals to push data via webhooks instead of the platform pulling data. |
| **integration.api_credentials** | Stores encrypted credentials for authenticating with hospital APIs. Supports API key, Basic, OAuth2, Bearer, and certificate authentication. |
| **integration.hospital_metadata** | Extended hospital information: HIS vendor, version, supported standards. Used by the AI Connector Generator and monitoring dashboards. |
| **core.patients** | The MPI (Master Patient Index). One canonical record per real patient across all hospitals. Enterprise ID is system-generated and globally unique. |
| **core.patient_identifiers** | A patient may be known by different IDs at different hospitals (MRN at Hospital A, different MRN at Hospital B, national ID, insurance ID). This table maps them all. |
| **core.patient_contacts** | Emergency contacts and next of kin. Separate table because a patient may have multiple contacts. |
| **core.patient_insurance** | Insurance coverage records. Separate table because coverage can change over time and a patient may have multiple policies. |
| **core.patient_merge_history** | When two patient records are identified as the same person, they are merged. This table preserves the full history with pre-merge snapshots for audit and rollback. |
| **core.duplicate_detection_queue** | Potential duplicate patients detected by the matching engine. Queued for human review. |
| **core.doctors** | Clinical profile extending `security.users`. Includes specialization, license, hospital affiliation. |
| **core.encounters** | The FHIR Encounter equivalent. Every clinical interaction (visit, admission, teleconsult) is an encounter. All clinical data (diagnoses, prescriptions, labs) links through encounters. |
| **core.appointments** | Scheduled visits aggregated from all hospitals. May link to an encounter after check-in. |
| **core.diagnoses** | ICD-10 coded diagnoses linked to encounters. Supports primary, secondary, admitting, discharge, and differential types. |
| **core.medications** | Master medication reference table. RxNorm coded. Not patient-specific; prescription_items reference this. |
| **core.prescriptions / prescription_items** | Header + line items pattern. A prescription is a document; items are the individual medications. Supports refill tracking. |
| **core.allergies** | Patient allergy records with severity and clinical status. Input for AI drug interaction detection. |
| **core.lab_orders / lab_results** | Order + results pattern. A lab order may produce multiple test results. LOINC coded. `result_numeric` enables trend analysis. |
| **core.observations** | FHIR Observation equivalent. Vitals (BP, HR, temp), social history, and other clinical observations that don't fit neatly into other tables. |
| **core.clinical_notes** | Free-text clinical notes. Supports addenda (an addendum links to a parent note). |
| **core.imaging_studies** | Metadata only — actual images stay in hospital PACS. Stores study type, modality, report text, and PACS URL. |
| **core.medical_documents** | Metadata for uploaded/imported documents. Links to object storage. Triggers OCR pipeline. |
| **core.notifications** | Multi-channel notification records (in-app, email, SMS, push) with delivery tracking. |
| **ai.*** | See [Section 14: AI Data Model](#14-ai-data-model) |
| **document.*** | See Section 4 above — handles the OCR → classify → extract → review pipeline. |
| **research.*** | See [Section 15: Research Data Model](#15-research-data-model) |
| **system.*** | Reference data (geography, languages), system configuration, file tracking, activity logs, and feature flags. |

---

## 7. Normalization Strategy

### Target: Third Normal Form (3NF) with Justified Exceptions

| Form | Rule | Applied? | Notes |
|---|---|---|---|
| **1NF** | Atomic values, no repeating groups | ✅ Yes | Arrays (`TEXT[]`) used only for truly multi-valued attributes (e.g., `languages_spoken`, `scopes`) where a join table would be over-engineering |
| **2NF** | No partial dependencies | ✅ Yes | All non-key columns depend on the full primary key |
| **3NF** | No transitive dependencies | ✅ Yes | e.g., `icd10_description` in `diagnoses` is denormalized (could be looked up from ICD-10 reference) but justified — see below |

### Justified Denormalizations

| Table | Column | Normal Form Violation | Justification |
|---|---|---|---|
| `core.diagnoses` | `icd10_description` | 3NF (depends on `icd10_code`) | Avoid join to external reference table on every query. Descriptions are immutable for a given code version. |
| `core.lab_results` | `reference_range_text` | 3NF | Reference ranges vary by lab and patient demographics; storing the actual range at time of result is clinically important. |
| `ai.medical_timelines` | Denormalized event data | 3NF | Materialized/denormalized view of data from multiple source tables. Traded for query performance — timelines are read-heavy. |
| `integration.connector_versions` | `config_snapshot`, `mappings_snapshot` | 3NF | Snapshots are point-in-time copies. The original config may have changed; the snapshot preserves what was active at version time. |
| `security.audit_logs` | `old_values`, `new_values` | 3NF | JSONB snapshots of the state before/after change. Cannot be normalized because they represent arbitrary table data. |

### JSONB Usage Policy

JSONB is used only when:
1. The schema is genuinely dynamic (e.g., `abac_policies.conditions`, `connector_configurations.config_schema`)
2. The data is a snapshot that shouldn't be normalized (e.g., `audit_logs.old_values`)
3. The data is AI output with varying structure (e.g., `contributing_factors`, `component_scores`)

JSONB is **NOT** used as a substitute for proper relational modeling of known entities.

---

## 8. Indexing Strategy

### Index Types Used

| Index Type | When Used | PostgreSQL Syntax |
|---|---|---|
| **B-tree** (default) | Equality and range queries on scalar columns | `CREATE INDEX ... ON table (column)` |
| **GIN** | Full-text search, JSONB containment, array operations | `CREATE INDEX ... USING GIN (column)` |
| **GIN + pg_trgm** | Fuzzy text search (patient/medication name search) | `CREATE INDEX ... USING GIN (column gin_trgm_ops)` |
| **GiST** | Exclusion constraints, range types | `CREATE INDEX ... USING GiST (column)` |
| **HNSW (pgvector)** | Approximate nearest neighbor for embeddings | `CREATE INDEX ... USING hnsw (column vector_cosine_ops)` |
| **Partial indexes** | Queries that filter on a constant condition | `CREATE INDEX ... WHERE condition` |

### Key Indexing Decisions

| Table | Index | Type | Rationale |
|---|---|---|---|
| `core.patients` | `(first_name \|\| ' ' \|\| last_name)` | GIN pg_trgm | Fuzzy patient name search ("Smith" matches "Smyth") |
| `core.patients` | `(last_name, first_name, date_of_birth)` | B-tree | Deterministic patient matching |
| `core.patient_identifiers` | `(hospital_id, identifier_type, identifier_value)` | B-tree UNIQUE | Fast lookup by hospital-local ID |
| `core.encounters` | `(source_hospital_id, source_system_id)` | B-tree | Deduplication during sync |
| `core.lab_results` | `abnormal_flag WHERE NOT IN ('normal')` | Partial B-tree | Dashboard: "show all abnormal results" |
| `security.audit_logs` | `created_at` | B-tree | Time-range queries (partitioned) |
| `security.sessions` | `refresh_token_hash` | B-tree | Token lookup during refresh |
| `ai.rag_chunks` | `embedding` | HNSW | Vector similarity search for RAG |
| `core.notifications` | `(user_id, is_read) WHERE is_read = FALSE` | Partial B-tree | "Unread notifications" badge count |

### Indexes NOT Created (By Design)

- No index on `is_deleted` alone — too low cardinality. Instead, partial indexes `WHERE is_deleted = FALSE` on the columns actually queried.
- No index on `created_by`/`updated_by` — rarely queried directly; audit_logs serve this purpose.
- No full-text index on clinical notes initially — Elasticsearch handles full-text search.

---

## 9. Partitioning Strategy

### Partitioned Tables

| Table | Partition Key | Partition Interval | Rationale |
|---|---|---|---|
| `security.audit_logs` | `created_at` | Monthly | Highest write volume; queries almost always include time range; easy archival of old partitions |
| `integration.sync_logs` | `created_at` | Monthly | High write volume during sync; debugging queries are time-scoped |
| `system.activity_logs` | `created_at` | Monthly | High volume; queries are time-scoped |
| `core.lab_results` | `created_at` | Yearly | Accumulates fast; trend queries are typically within a year; oldest data accessed less frequently |

### Partition Management

```
-- Partitioning scheme (declarative, PostgreSQL 11+):
-- CREATE TABLE security.audit_logs (...) PARTITION BY RANGE (created_at);
-- CREATE TABLE security.audit_logs_2026_07 PARTITION OF security.audit_logs
--     FOR VALUES FROM ('2026-07-01') TO ('2026-08-01');
```

- **Auto-creation**: A cron job or `pg_partman` extension creates next month's partition in advance
- **Retention**: Partitions older than the retention period are detached and archived to cold storage
- **No partition pruning overhead**: Queries that include `created_at` in the WHERE clause automatically benefit from partition pruning

### Tables NOT Partitioned (With Rationale)

| Table | Why Not |
|---|---|
| `core.patients` | 500K rows is well within single-table performance; queries are by ID or name, not time range |
| `core.encounters` | 2M rows is manageable; queries are by patient_id (indexed), not time range |
| `ai.disease_predictions` | Moderate volume; queries are by patient_id |

---

## 10. Audit Strategy

### Audit Levels

| Level | What's Tracked | Where | Tables Affected |
|---|---|---|---|
| **Level 1: Row-level audit** | `created_at`, `created_by`, `updated_at`, `updated_by` | On every table | All 86 tables |
| **Level 2: Change history** | `old_values` / `new_values` as JSONB | `security.audit_logs` | Security-critical + clinical tables |
| **Level 3: Access tracking** | Who read which resource | `security.access_history` | Patient data, medical records |
| **Level 4: Tamper-evident** | Hash chain of audit entries | `security.audit_logs.chain_hash` | Audit log itself |

### Which Tables Trigger Level 2 Audit Entries?

| Category | Tables |
|---|---|
| **Always audited (every CUD)** | `users`, `roles`, `user_roles`, `permissions`, `abac_policies`, `patients`, `diagnoses`, `prescriptions`, `lab_results`, `break_glass_events`, `consent_records` |
| **Audited on sensitive changes** | `connectors` (status change), `sync_jobs` (failure), `ai_patient_summaries` (generated), `research_datasets` (exported) |
| **Not individually audited** | `notifications`, `system_settings`, `activity_logs`, `sync_logs` (these are logs themselves) |

### Tamper-Evident Hash Chain

```
Entry N:
  chain_hash = SHA-256(action + resource_type + resource_id + user_id + timestamp + metadata + previous_hash)
  previous_hash = chain_hash of Entry N-1

Verification: Walk the chain from any entry back to the genesis entry, recomputing hashes.
If any hash doesn't match, the chain is broken → alert.
```

---

## 11. Soft Delete Strategy

### Policy

| Category | Soft Delete? | Rationale |
|---|---|---|
| Clinical data (patients, encounters, diagnoses, prescriptions, lab results, imaging) | ✅ **Always** | Medicolegal requirement — clinical records must never be physically destroyed |
| User accounts | ✅ Yes | May need to restore, and historical references (created_by, assigned_by) must remain valid |
| Connectors, mappings, sync jobs | ✅ Yes | Historical integration data is needed for debugging and auditing |
| AI predictions, summaries | ✅ Yes | Clinical decision audit trail |
| Audit logs | ❌ **Never soft-deleted, never deleted at all** | Append-only by design |
| Notifications | ✅ Yes | User may "dismiss" but we retain for analytics |
| Reference data (countries, medications, connector_types) | ✅ Yes (via `is_active` flag) | Reference data uses `is_active` instead of `is_deleted` since it's semantically different |

### Implementation Pattern

```
-- Every query in the application layer includes:
WHERE is_deleted = FALSE

-- Soft delete operation:
UPDATE table SET is_deleted = TRUE, deleted_at = NOW(), updated_by = :user_id WHERE id = :id

-- Partial indexes exclude deleted rows:
CREATE INDEX idx_example ON table (column) WHERE is_deleted = FALSE
```

### Hard Delete (Physical Purge)

Physical deletion is only performed:
1. By a scheduled purge job
2. On tables explicitly marked for purge (e.g., expired sessions, old sync_logs partitions)
3. After the retention period has passed
4. With audit log entry recording the purge

---

## 12. Unified Healthcare Data Model

### FHIR R4 Alignment

| Unified Model Entity | FHIR R4 Resource | Key Mapping |
|---|---|---|
| `core.patients` | `Patient` | `enterprise_id` → `Patient.identifier`, `first_name`+`last_name` → `Patient.name` |
| `core.encounters` | `Encounter` | `encounter_type` → `Encounter.class`, `status` → `Encounter.status` |
| `core.diagnoses` | `Condition` | `icd10_code` → `Condition.code`, `clinical_status` → `Condition.clinicalStatus` |
| `core.prescriptions` / `prescription_items` | `MedicationRequest` | `medication_id` → `MedicationRequest.medicationReference` |
| `core.medications` | `Medication` | `rxnorm_code` → `Medication.code` |
| `core.lab_orders` | `ServiceRequest` | `order_number` → `ServiceRequest.identifier` |
| `core.lab_results` | `Observation` (lab category) | `loinc_code` → `Observation.code`, `result_value` → `Observation.value` |
| `core.observations` | `Observation` (vital-signs category) | `observation_code` → `Observation.code` |
| `core.allergies` | `AllergyIntolerance` | `allergen` → `AllergyIntolerance.code` |
| `core.imaging_studies` | `ImagingStudy` | `modality` → `ImagingStudy.modality` |
| `core.medical_documents` | `DocumentReference` | `file_path` → `DocumentReference.content.attachment` |
| `core.clinical_notes` | `DocumentReference` (clinical note) | `content` → narrative |
| `core.appointments` | `Appointment` | `status` → `Appointment.status` |

### Standard Code Systems Used

| Domain | Code System | Where Used |
|---|---|---|
| Diagnoses | ICD-10-CM | `diagnoses.icd10_code` |
| Diagnoses | SNOMED CT | `diagnoses.snomed_code` |
| Lab tests | LOINC | `lab_results.loinc_code`, `observations.observation_code` |
| Medications | RxNorm | `medications.rxnorm_code` |
| Medications | ATC | `medications.atc_code` |
| Imaging modality | DICOM | `imaging_studies.modality` |

### Data Provenance

Every record in the unified model optionally tracks its source:

| Column | Purpose |
|---|---|
| `source_system_id` | The original ID from the hospital system |
| `source_hospital_id` / `hospital_id` | Which hospital it came from |
| `source_connector_id` | Which connector imported it |
| `created_at` | When it entered the platform |

This enables:
- Deduplication (same record from same hospital won't be inserted twice)
- Traceability (any record can be traced back to its source)
- Conflict resolution (when two hospitals send data about the same patient)

---

## 13. Connector Data Model

### Entity Relationship Summary

```
Hospital 1──* Connector
Connector *──1 ConnectorType
Connector 1──* FieldMapping
Connector 1──* TransformationRule
Connector 1──* ValidationRule
Connector 1──* SchemaMapping
Connector 1──* ConnectorVersion
Connector 1──* SyncJob
Connector 1──1 ConnectorConfiguration (set of K/V pairs)
Connector 1──* WebhookConfiguration
Connector 1──* ApiCredentials
SyncJob 1──* SyncLog
SyncJob 1──* ErrorQueue
ErrorQueue 1──* RetryQueue (error_queue table has retry logic built-in)
```

### Connector Lifecycle States

```mermaid
stateDiagram-v2
    [*] --> draft: Create connector
    draft --> testing: Start testing
    testing --> active: All tests pass
    testing --> draft: Tests fail, fix config
    active --> paused: Manual pause or error threshold
    paused --> active: Resume
    active --> error: Critical failure
    error --> testing: Fix and re-test
    active --> deactivated: Permanently disable
    deactivated --> [*]
```

### Key Design Decisions for Connector Data Model

1. **Why separate `connector_configurations` from `connectors`?** — Connector config can have 20+ key-value pairs. Some values are encrypted. Keeping them in a separate table allows granular encryption and avoids a massive JSONB column.

2. **Why `connector_versions` with snapshots?** — When a connector mapping breaks data quality, we need to know exactly what the mapping looked like at a given point. Snapshots allow rollback without re-deriving history.

3. **Why `error_queue` instead of relying on `sync_logs`?** — Errors need a lifecycle (pending → retrying → resolved/dead_letter). Sync logs are just records of what happened; the error queue is actionable.

4. **Why `field_mappings` stores AI metadata (`ai_confidence`, `ai_suggested`)?** — The AI Connector Generator creates mappings. Storing confidence allows the admin to prioritize review on low-confidence mappings.

---

## 14. AI Data Model

### Design Principles

1. **Every prediction is stored** — enables retrospective accuracy analysis ("did the prediction come true?")
2. **Every prediction links to a model version** — enables A/B testing and model comparison
3. **Every prediction has explainability** — SHAP/LIME results stored alongside for clinical trust
4. **Input features are preserved** — if a model is retrained, we can re-evaluate past predictions with new models
5. **RAG conversations are audited** — every query and response is logged with citations

### AI Data Flow

```
Patient Data (core.*) → Feature Engineering → Model Inference
         ↓                                           ↓
  Input features stored                   Prediction stored
  (ai.*.input_features)                  (ai.disease_predictions,
                                          ai.risk_scores, etc.)
                                                 ↓
                                         Explainability computed
                                         (ai.xai_results)
```

### RAG Data Architecture

```
Knowledge Sources → Chunked → Embedded → Stored in ai.rag_chunks (pgvector)
                                               ↓
Doctor Query → Embedded → Vector Search → Top-K Chunks Retrieved
                                               ↓
Patient Context (from core.*) + Retrieved Chunks → LLM Prompt → Response
                                               ↓
Everything logged in: ai.ai_chat_sessions + ai.ai_chat_messages (with citations)
```

---

## 15. Research Data Model

### Data Access Flow

```
Researcher submits request (research.research_requests)
    ↓
Ethics committee reviews (research.research_approvals, role='ethics_committee')
    ↓
Data steward reviews (research.research_approvals, role='data_steward')
    ↓
Consent check (research.consent_records — only consented patients included)
    ↓
Anonymization pipeline runs (research.anonymized_records created)
    ↓
Privacy validation (research.privacy_validation_reports)
    ↓
Dataset generated (research.research_datasets)
    ↓
Researcher downloads (research.dataset_export_history)
```

### Consent Cascade

When a patient revokes consent:
1. `consent_records.status` → `'revoked'`
2. All active `research_datasets` containing that patient's data are flagged
3. Affected `anonymized_records` are marked for removal from active datasets
4. If re-identification risk changes, `privacy_validation_reports` are regenerated
5. Researchers are notified that their dataset must be refreshed

---

## 16. Security Data Model

### Authentication Flow Through Tables

```
User logs in → security.users (verify password)
            → security.mfa_settings (if MFA enabled, verify TOTP)
            → security.sessions (create session + refresh token)
            → security.login_history (log the attempt)
            → security.user_devices (track device)
            → security.audit_logs (log the event)
```

### Authorization Flow Through Tables

```
Request arrives with JWT → security.sessions (validate refresh lineage)
                        → security.user_roles (get user's roles)
                        → security.role_permissions (get permissions for roles)
                        → security.abac_policies (evaluate attribute conditions)
                        → Allow/Deny
                        → security.access_history (log the access)
```

### Break-Glass Flow Through Tables

```
Doctor triggers break-glass → security.break_glass_events (create record, status='active')
                            → security.audit_logs (severity='critical')
                            → security.security_alerts (alert_type='break_glass')
                            → core.notifications (notify patient + security team)
Doctor accesses data        → security.break_glass_events.resources_accessed (append)
                            → security.access_history (access_context='break_glass')
Token expires               → security.break_glass_events (status='expired')
Security reviews            → security.break_glass_events (status='reviewed', reviewed_by, review_notes)
```

---

## 17. Migration Folder Structure

```
backend/
└── src/
    └── database/
        ├── migrations/                           # TypeORM migrations (auto-generated + manual)
        │   ├── 0001_create_schemas.ts             # Create all 7 schemas
        │   ├── 0002_security_users.ts             # Users table
        │   ├── 0003_security_roles_permissions.ts  # Roles, permissions, junction tables
        │   ├── 0004_security_auth.ts              # Sessions, MFA, API keys, login history
        │   ├── 0005_security_audit.ts             # Audit logs (partitioned), access history
        │   ├── 0006_security_advanced.ts          # Break-glass, alerts, devices, encryption meta
        │   │
        │   ├── 0010_integration_hospitals.ts      # Hospitals, departments
        │   ├── 0011_integration_connectors.ts     # Connector types, connectors, configurations
        │   ├── 0012_integration_mappings.ts       # Field mappings, transformations, validations, schema mappings
        │   ├── 0013_integration_sync.ts           # Sync jobs, sync logs (partitioned), error queue
        │   ├── 0014_integration_advanced.ts       # Webhooks, API credentials, hospital metadata, versions
        │   │
        │   ├── 0020_core_patients.ts              # Patients, identifiers, contacts, insurance
        │   ├── 0021_core_patient_matching.ts      # Merge history, duplicate detection
        │   ├── 0022_core_doctors.ts               # Doctors
        │   ├── 0023_core_encounters.ts            # Encounters
        │   ├── 0024_core_appointments.ts          # Appointments
        │   ├── 0025_core_clinical.ts              # Diagnoses, allergies, observations, clinical notes
        │   ├── 0026_core_medications.ts           # Medications, prescriptions, prescription items
        │   ├── 0027_core_lab.ts                   # Lab orders, lab results (partitioned)
        │   ├── 0028_core_imaging.ts               # Imaging studies
        │   ├── 0029_core_documents.ts             # Medical documents
        │   ├── 0030_core_notifications.ts         # Notifications
        │   │
        │   ├── 0040_ai_models.ts                  # Model registry
        │   ├── 0041_ai_predictions.ts             # Disease, readmission, risk scores
        │   ├── 0042_ai_explainability.ts          # XAI results, drug interactions
        │   ├── 0043_ai_summaries_timelines.ts     # Patient summaries, medical timelines
        │   ├── 0044_ai_rag.ts                     # RAG sources, chunks (pgvector), chat sessions, messages
        │   │
        │   ├── 0050_document_intelligence.ts      # Document metadata, OCR, classifications, entities, review queue
        │   │
        │   ├── 0060_research.ts                   # Consent, requests, approvals, datasets, anonymized, exports, privacy
        │   │
        │   ├── 0070_system.ts                     # Settings, geography, languages, files, activity logs, feature flags
        │   │
        │   └── 0080_create_indexes.ts             # All non-inline indexes (GIN, trigram, partial, HNSW)
        │
        ├── seeds/
        │   ├── 001_roles.seed.ts                  # System roles
        │   ├── 002_permissions.seed.ts            # All permissions
        │   ├── 003_role_permissions.seed.ts       # Role-permission mappings
        │   ├── 004_connector_types.seed.ts        # Connector type definitions
        │   ├── 005_countries_states_cities.seed.ts
        │   ├── 006_languages.seed.ts
        │   ├── 007_medications.seed.ts            # Common medications from RxNorm
        │   ├── 008_system_settings.seed.ts
        │   ├── 009_super_admin.seed.ts            # Default super admin account
        │   └── 010_feature_flags.seed.ts
        │
        └── subscribers/                           # TypeORM entity subscribers
            ├── audit.subscriber.ts                # Auto-generate audit log entries
            └── soft-delete.subscriber.ts          # Auto-set deleted_at on soft delete
```

### Numbering Convention

- `0001–0009`: Security schema
- `0010–0019`: Integration schema
- `0020–0039`: Core schema
- `0040–0049`: AI schema
- `0050–0059`: Document schema
- `0060–0069`: Research schema
- `0070–0079`: System schema
- `0080+`: Cross-cutting (indexes, triggers, views)

---

## 18. Migration Strategy

### Principles

| Principle | Detail |
|---|---|
| **Forward-only with rollback capability** | Every migration has an `up()` and `down()` method. The `down()` reverses the `up()`. |
| **Idempotent where possible** | Use `IF NOT EXISTS` for schema/table/index creation. |
| **No data loss in rollbacks** | `down()` drops tables (early stages) or removes columns (later stages). Never drops data that can't be recreated. |
| **Dependency order** | Migrations execute in numbered order. FKs reference only tables created in earlier migrations. |
| **Schema-first** | Migration 0001 creates all 7 schemas before any tables. |
| **Extensions before tables** | `uuid-ossp`, `pgvector`, `pg_trgm`, `btree_gist`, `citext` are enabled in migration 0001. |

### Migration Environments

| Environment | Behavior |
|---|---|
| **Development** | `synchronize: true` — TypeORM auto-syncs entity changes (for rapid iteration). Migrations run manually. |
| **Staging** | Migrations run automatically on deploy. Seeds run once (idempotent). |
| **Production** | Migrations run via CI/CD pipeline with manual approval gate. No `synchronize`. Full backup before migration. |

### Zero-Downtime Migration Rules

For production, these rules prevent downtime:
1. **Adding a column**: Always add with a DEFAULT or as NULLable — never NOT NULL without default on existing table
2. **Removing a column**: First deploy code that doesn't use the column, then remove in a subsequent migration
3. **Renaming a column**: Create new column → backfill → update code → drop old column (3-step)
4. **Adding an index**: Use `CONCURRENTLY` to avoid locking

---

## 19. Sample Data Flow

### Hospital → Connector → Unified Model → Database

```mermaid
flowchart TD
    A["Hospital A (MySQL Database)<br/>Table: tbl_patients<br/>Columns: pat_id, pat_nm, pat_dob, pat_gender, pat_addr"] -->|"DB Connector reads via SQL query"| B["Raw Extraction"]

    B -->|"Raw Record:<br/>{pat_id: 1001, pat_nm: 'JOHN DOE',<br/>pat_dob: '03/15/1985', pat_gender: 'M',<br/>pat_addr: '123 Main St, NYC'}"| C["Field Mapping Engine"]

    C -->|"Apply field_mappings table:<br/>pat_id → patient_identifiers.identifier_value<br/>pat_nm → patients.first_name + last_name (SPLIT)<br/>pat_dob → patients.date_of_birth<br/>pat_gender → patients.gender<br/>pat_addr → patients.address_line_1 + city (SPLIT)"| D["Transformation Engine"]

    D -->|"Apply transformation_rules:<br/>1. pat_nm: SPLIT by space → first_name='John', last_name='Doe'<br/>2. pat_nm: TITLE_CASE → 'JOHN DOE' → 'John Doe'<br/>3. pat_dob: DATE_FORMAT MM/DD/YYYY → ISO 8601 '1985-03-15'<br/>4. pat_gender: CODE_MAP 'M' → 'male'<br/>5. pat_addr: SPLIT by comma → address_line_1='123 Main St', city='NYC'"| E["Validation Engine"]

    E -->|"Apply validation_rules:<br/>✓ first_name: required, non-empty<br/>✓ date_of_birth: valid date, not in future<br/>✓ gender: IN ('male','female','other','unknown')<br/>⚠ phone: missing (WARNING, not ERROR)"| F{"Validation<br/>Passed?"}

    F -->|"Yes"| G["Patient Matching Engine"]
    F -->|"No (ERROR)"| H["integration.error_queue<br/>(status: 'pending')"]

    G -->|"Search core.patients by:<br/>1. Exact: identifier_value=1001 at Hospital A<br/>2. Fuzzy: name+DOB match (score > 0.85)"| I{"Match<br/>Found?"}

    I -->|"Yes (existing patient)"| J["UPDATE core.patients<br/>SET updated_at = NOW()<br/><br/>UPSERT core.patient_identifiers<br/>(hospital_id=A, type='mrn', value='1001')"]

    I -->|"No (new patient)"| K["INSERT core.patients<br/>(enterprise_id='EP-000042',<br/>first_name='John', last_name='Doe',<br/>date_of_birth='1985-03-15',<br/>gender='male', ...)<br/><br/>INSERT core.patient_identifiers<br/>(patient_id=NEW_ID, hospital_id=A,<br/>type='mrn', value='1001')"]

    I -->|"Maybe (score 0.6-0.85)"| L["INSERT core.duplicate_detection_queue<br/>(patient_a_id, patient_b_id,<br/>match_score, status='pending')"]

    J & K --> M["UPDATE integration.sync_jobs<br/>records_processed += 1"]
    M --> N["Emit Event: PatientUpdated / PatientCreated"]
    N --> O["ai.medical_timelines: Insert timeline entry<br/>core.notifications: Notify relevant parties<br/>Elasticsearch: Update search index"]
```

### Data Flow Summary Table

| Step | Input | Process | Output | Tables Touched |
|---|---|---|---|---|
| 1. Extract | Hospital DB | SQL query via connector config | Raw JSON records | `integration.sync_jobs` (status='running') |
| 2. Map | Raw JSON | Apply `field_mappings` | Mapped field pairs | — |
| 3. Transform | Mapped pairs | Apply `transformation_rules` | Transformed values | — |
| 4. Validate | Transformed values | Apply `validation_rules` | Valid records + error records | `integration.error_queue` (for failures) |
| 5. Match | Valid patient record | Probabilistic matching | Match/No match/Potential | `core.duplicate_detection_queue` (for potentials) |
| 6. Persist | Matched record | INSERT or UPDATE | Stored record | `core.patients`, `core.patient_identifiers` |
| 7. Log | Sync result | Update job stats | — | `integration.sync_jobs`, `integration.sync_logs` |
| 8. Event | Stored record | Emit domain event | Downstream processing | `ai.medical_timelines`, `core.notifications` |

---

## 20. Future Scalability Recommendations

### Database-Level Scaling

| Scaling Need | Solution | When to Apply |
|---|---|---|
| Read-heavy workload | **Read replicas** — route read queries to replicas | > 1000 concurrent queries/sec |
| Write-heavy audit/sync logs | **Partitioning** (already designed) + detach old partitions | Already in place |
| Large table scans | **Materialized views** for dashboard aggregations | When dashboard queries exceed 2s |
| Full-text search | **Elasticsearch offloading** (already planned) | > 100K patient search queries/day |
| Vector search scale | **Upgrade pgvector index** — switch from IVFFlat to HNSW as collection grows | > 1M vectors |
| Cross-region availability | **Logical replication** to secondary region | Multi-region deployment |
| Tenant isolation | **Row-Level Security (RLS)** with `hospital_id` | If moving to multi-tenant SaaS |

### Schema Evolution Path

| Phase | Changes |
|---|---|
| **Phase 2** | Add `core.immunizations`, `core.procedures`, `core.care_plans` tables |
| **Phase 3** | Add `iot.device_readings` (partitioned by device_id + time) for wearable data |
| **Phase 4** | Add `analytics.*` schema with pre-aggregated population health tables |
| **Phase 5** | Schema-per-tenant if moving to true multi-tenancy |

### Performance Monitoring Queries to Establish Early

| Query | Purpose |
|---|---|
| `pg_stat_user_tables` | Monitor table sizes, dead tuples, last vacuum |
| `pg_stat_user_indexes` | Identify unused indexes (candidates for removal) |
| `pg_stat_statements` | Identify slow queries (need optimization) |
| `pg_stat_activity` | Monitor active connections and long-running queries |
| Custom: partition size tracking | Alert when partitions grow beyond expected size |

### Data Lifecycle Management

| Data Type | Hot (PostgreSQL) | Warm (Archive DB) | Cold (Object Storage) |
|---|---|---|---|
| Active patient data | Indefinite | — | — |
| Audit logs | 1 year | 3 years | 7 years |
| Sync logs | 3 months | 1 year | 3 years |
| Activity logs | 3 months | 1 year | 3 years |
| AI predictions | 2 years | 5 years | — |
| Research datasets | Until expiry | 1 year post-expiry | 5 years |
| OCR raw results | 1 year | 3 years | — |

---

> [!IMPORTANT]
> **Total: 86 tables across 7 schemas**, fully normalized to 3NF with justified denormalizations, UUID primary keys, comprehensive indexing, partitioning for high-volume tables, tamper-evident audit logging, and FHIR R4 alignment. This database design is the single source of truth for the entire platform.

---

*Document Version: 1.0*
*Created: 2026-07-30*
*Status: Pending Review*
