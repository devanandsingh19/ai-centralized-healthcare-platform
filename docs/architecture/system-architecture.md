# AI-Powered Centralized Healthcare Platform with Hospital Integration Engine

## Complete System Architecture & Implementation Blueprint

---

## Table of Contents

1. [Overall Architecture](#1-overall-architecture)
2. [High-Level Component Diagram](#2-high-level-component-diagram)
3. [Module Breakdown](#3-module-breakdown)
4. [Responsibilities of Every Module](#4-responsibilities-of-every-module)
5. [Data Flow Between Modules](#5-data-flow-between-modules)
6. [Integration Workflow](#6-integration-workflow)
7. [Security Architecture](#7-security-architecture)
8. [AI Architecture](#8-ai-architecture)
9. [Research Workflow](#9-research-workflow)
10. [Folder Structure](#10-folder-structure)
11. [Microservice vs Modular Monolith Recommendation](#11-microservice-vs-modular-monolith-recommendation)
12. [Technology Stack Recommendations](#12-technology-stack-recommendations)
13. [Database Recommendations](#13-database-recommendations)
14. [External Services](#14-external-services)
15. [API Communication Flow](#15-api-communication-flow)
16. [Sequence Diagrams](#16-sequence-diagrams)
17. [Deployment Architecture](#17-deployment-architecture)
18. [Scalability Strategy](#18-scalability-strategy)
19. [Logging Strategy](#19-logging-strategy)
20. [Monitoring Strategy](#20-monitoring-strategy)
21. [Future Extensibility](#21-future-extensibility)

---

## 1. Overall Architecture

### Architecture Style: Modular Monolith with Event-Driven Communication (Migration-Ready for Microservices)

The platform follows a **Modular Monolith** architecture organized around bounded contexts, with an **event bus** enabling loose coupling between modules. Each module is independently deployable in the future without rewriting the core. The system acts as a **Health Information Exchange (HIE)** layer sitting above existing hospital systems.

### Core Architectural Principles

| Principle | Description |
|---|---|
| **Integration-First** | The platform never replaces existing HIS/EMR/EHR — it integrates with them |
| **Connector-Driven Extensibility** | Adding a new hospital = adding/configuring a new connector, not changing the core |
| **Privacy by Design** | HIPAA/GDPR-inspired controls baked into every data path |
| **AI as a Service Layer** | All AI capabilities are exposed as internal services consumable by any module |
| **Zero Trust Security** | Every request is authenticated, authorized, and audited regardless of origin |
| **Event-Driven Decoupling** | Modules communicate via domain events, not direct calls, enabling future decomposition |

### Architectural Layers

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        PRESENTATION LAYER                                   │
│   Patient Portal │ Doctor Portal │ Admin Portal │ Super Admin Portal        │
├─────────────────────────────────────────────────────────────────────────────┤
│                        API GATEWAY LAYER                                    │
│   Rate Limiting │ Auth │ Routing │ Request Validation │ Response Caching    │
├─────────────────────────────────────────────────────────────────────────────┤
│                        APPLICATION LAYER                                    │
│   Hospital Integration │ Patient Repository │ AI Module │ Document Intel   │
│   Research Platform │ Security Framework │ Notification Engine              │
├─────────────────────────────────────────────────────────────────────────────┤
│                        DOMAIN LAYER                                         │
│   Unified Healthcare Data Model │ Domain Events │ Business Rules            │
├─────────────────────────────────────────────────────────────────────────────┤
│                        INFRASTRUCTURE LAYER                                 │
│   Database │ Message Queue │ Object Storage │ Cache │ Search Index          │
├─────────────────────────────────────────────────────────────────────────────┤
│                        EXTERNAL SYSTEMS LAYER                               │
│   Hospital HIS/EMR │ Lab Systems │ Pharmacy Systems │ Imaging Systems       │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. High-Level Component Diagram

```mermaid
graph TB
    subgraph "External Hospital Systems"
        H1["Hospital A<br/>HIS/EMR"]
        H2["Hospital B<br/>EMR/EHR"]
        H3["Hospital C<br/>Lab System"]
        H4["Hospital D<br/>Pharmacy"]
    end

    subgraph "Integration Layer"
        IE["Hospital Integration Engine"]
        CG["AI Connector Generator"]
        DTE["Data Transformation Engine"]
        VE["Validation Engine"]
        SE["Synchronization Engine"]
        RQ["Retry Queue"]
    end

    subgraph "Core Platform"
        CPR["Centralized Patient Repository"]
        AI["AI Module"]
        MDI["Medical Document Intelligence"]
        RPP["Research Platform"]
        SF["Security Framework"]
        NE["Notification Engine"]
    end

    subgraph "Presentation Layer"
        PP["Patient Portal"]
        DP["Doctor Portal"]
        HAP["Hospital Admin Portal"]
        SAP["Super Admin Portal"]
    end

    subgraph "Infrastructure"
        DB[("Primary Database<br/>PostgreSQL")]
        TS[("Time-Series DB<br/>TimescaleDB")]
        CACHE[("Cache<br/>Redis")]
        MQ["Message Queue<br/>RabbitMQ"]
        SEARCH["Search<br/>Elasticsearch"]
        OBJ["Object Storage<br/>MinIO/S3"]
    end

    H1 & H2 & H3 & H4 --> IE
    IE --> DTE --> VE --> SE
    CG --> IE
    SE --> RQ
    IE --> CPR
    CPR --> AI
    CPR --> MDI
    CPR --> RPP
    SF --> CPR & AI & MDI & RPP
    CPR & AI --> PP & DP & HAP
    SF & RPP --> SAP
    CPR --> DB & TS
    AI --> CACHE
    IE --> MQ
    CPR --> SEARCH
    MDI --> OBJ
    NE --> PP & DP
```

### Component Interaction Overview

```mermaid
graph LR
    subgraph "Inbound Data Flow"
        A["Hospital Systems"] -->|"REST/FHIR/HL7/File"| B["Integration Engine"]
        B -->|"Transformed & Validated"| C["Patient Repository"]
    end

    subgraph "AI Processing"
        C -->|"Patient Data"| D["AI Module"]
        D -->|"Predictions & Insights"| C
    end

    subgraph "Document Processing"
        E["Uploaded Documents"] -->|"OCR + Classification"| F["Document Intelligence"]
        F -->|"Structured Data"| C
    end

    subgraph "Research Flow"
        C -->|"Anonymized Data"| G["Research Platform"]
        G -->|"Datasets"| H["Researchers"]
    end

    subgraph "User Access"
        C & D -->|"Secured APIs"| I["Portals"]
    end
```

---

## 3. Module Breakdown

### Module Dependency Matrix

| Module | Depends On | Depended On By |
|---|---|---|
| Hospital Integration Engine | Security Framework | Patient Repository |
| Centralized Patient Repository | Security Framework | AI Module, Document Intelligence, Research Platform, All Portals |
| AI Module | Patient Repository, Security Framework | Doctor Portal, Patient Portal |
| Medical Document Intelligence | Patient Repository, Security Framework, AI Module | Patient Repository (feedback loop) |
| Research Platform | Patient Repository, Security Framework | Super Admin Portal |
| Security Framework | *(none — foundational)* | All other modules |
| Patient Portal | Patient Repository, AI Module, Security Framework | *(end-user facing)* |
| Doctor Portal | Patient Repository, AI Module, Security Framework | *(end-user facing)* |
| Hospital Admin Portal | Integration Engine, Security Framework | *(end-user facing)* |
| Super Admin Portal | All modules, Security Framework | *(end-user facing)* |
| Notification Engine | Security Framework | All Portals |

### Module Boundary Diagram

```mermaid
graph TB
    subgraph "Module 1: Hospital Integration Engine"
        M1A["REST API Connectors"]
        M1B["Database Connectors"]
        M1C["File Import Engine"]
        M1D["FHIR Adapter"]
        M1E["HL7 Parser"]
        M1F["Data Transformation Engine"]
        M1G["Field Mapping Engine"]
        M1H["Validation Engine"]
        M1I["Synchronization Engine"]
        M1J["Error Handler + Retry Queue"]
        M1K["AI Connector Generator"]
    end

    subgraph "Module 2: Centralized Patient Repository"
        M2A["Unified Data Model"]
        M2B["Medical History Service"]
        M2C["Appointment Service"]
        M2D["Prescription Service"]
        M2E["Lab Report Service"]
        M2F["Medical Imaging Metadata"]
        M2G["Timeline Service"]
        M2H["Patient Matching Engine"]
    end

    subgraph "Module 3: AI Module"
        M3A["Disease Prediction"]
        M3B["Patient Summary Generator"]
        M3C["Drug Interaction Detector"]
        M3D["Readmission Predictor"]
        M3E["Health Risk Scorer"]
        M3F["Explainable AI Engine"]
        M3G["Clinical Decision Support"]
        M3H["Medical Timeline Generator"]
        M3I["RAG-based AI Assistant"]
    end

    subgraph "Module 4: Document Intelligence"
        M4A["OCR Engine"]
        M4B["Document Classifier"]
        M4C["Structured Data Extractor"]
        M4D["Auto Database Updater"]
    end

    subgraph "Module 5: Research Platform"
        M5A["Data Anonymizer"]
        M5B["Pseudonymizer"]
        M5C["Consent Manager"]
        M5D["Dataset Generator"]
        M5E["Research Approval Workflow"]
        M5F["Privacy Validator"]
    end

    subgraph "Module 6: Security Framework"
        M6A["Authentication (JWT + OAuth2 + MFA)"]
        M6B["Authorization (RBAC + ABAC)"]
        M6C["Encryption (AES-256 + TLS)"]
        M6D["Audit Logger"]
        M6E["API Gateway"]
        M6F["Rate Limiter"]
        M6G["Intrusion Detector"]
        M6H["Break-Glass Access"]
        M6I["Tamper-Evident Logs"]
    end
```

---

## 4. Responsibilities of Every Module

### Module 1: Hospital Integration Engine

> [!IMPORTANT]
> This is the most critical module. It is the **single point of contact** between external hospital systems and the centralized platform.

#### 1.1 REST API Connectors
- Connect to hospital-exposed REST APIs to pull/push clinical data
- Support configurable endpoint definitions (URL, method, headers, auth, pagination)
- Handle OAuth2, API Key, and Basic Auth for outbound requests
- Support webhook receivers for real-time push from hospitals

#### 1.2 Database Connectors
- Direct read-only connections to hospital databases (MySQL, PostgreSQL, SQL Server, Oracle)
- Configurable query templates with parameterized extraction
- Change Data Capture (CDC) support via polling or database triggers
- Connection pooling and timeout management
- **Read-only by design** — never write to hospital databases

#### 1.3 CSV/Excel/XML/JSON File Import
- Watch folders or accept file uploads via SFTP/API
- Auto-detect file format and encoding
- Schema inference for unknown formats
- Batch processing with progress tracking
- Support for scheduled imports (cron-based)

#### 1.4 FHIR Support
- FHIR R4 resource parsing and generation
- Support for Patient, Observation, Condition, MedicationRequest, DiagnosticReport, Encounter, AllergyIntolerance resources
- FHIR Bundle processing (transaction and batch)
- FHIR search parameter support
- Capability statement generation

#### 1.5 HL7 v2.x Support (Basic)
- Parse HL7 v2.x messages (ADT, ORM, ORU, MDM)
- Extract segments: MSH, PID, PV1, OBX, OBR, DG1
- Message acknowledgment (ACK/NAK)
- TCP/IP MLLP listener for real-time HL7 feeds

#### 1.6 Data Transformation Engine
- Configurable transformation pipelines (chain of transforms)
- Built-in transforms: date format conversion, unit conversion, code system mapping, string normalization
- Custom JavaScript/Python transform scripts (sandboxed)
- Data type coercion and validation
- Support for lookup tables (e.g., hospital-local codes → SNOMED-CT / ICD-10)

#### 1.7 Field Mapping Engine
- Visual and configuration-based field mapping (source field → unified model field)
- One-to-one, one-to-many, many-to-one, computed field mappings
- Default values and fallback strategies
- Mapping version control and rollback
- Mapping template library for common EMR systems

#### 1.8 Validation Engine
- Schema validation against the unified data model
- Business rule validation (e.g., date of birth not in the future, valid ICD-10 codes)
- Cross-field validation (e.g., discharge date after admission date)
- Configurable validation severity: ERROR (reject), WARNING (accept with flag), INFO (log only)
- Validation report generation per sync batch

#### 1.9 Synchronization Engine
- Full sync (initial onboarding) and incremental sync (delta updates)
- Conflict resolution strategies: last-write-wins, manual review, source-priority
- Idempotent operations with deduplication
- Sync scheduling (cron) and on-demand triggers
- Sync state tracking per hospital per resource type

#### 1.10 Error Handling & Retry Queue
- Dead letter queue for permanently failed records
- Configurable retry policies: exponential backoff, max retries, retry intervals
- Error classification: transient (retry) vs. permanent (quarantine)
- Alert generation on repeated failures
- Manual review and reprocessing UI in Admin Portal

#### 1.11 AI-Assisted Connector Generator *(Unique Feature)*
- Accept uploads: database schema (DDL), OpenAPI/Swagger specs, sample data files (JSON/XML/CSV)
- AI analysis pipeline:
  1. **Schema Analysis** — Identify entities, relationships, data types, primary/foreign keys
  2. **Semantic Matching** — Map source fields to the unified healthcare data model using NLP + embeddings
  3. **Transformation Suggestion** — Recommend required data transformations
  4. **Validation Rule Inference** — Suggest validation rules based on data patterns
  5. **Connector Config Generation** — Output a ready-to-use connector configuration file
- Human-in-the-loop review and override
- Learning from accepted/rejected suggestions to improve future accuracy

---

### Module 2: Centralized Patient Repository

#### 2.1 Unified Healthcare Data Model
- Single, canonical representation of a patient across all connected hospitals
- Master Patient Index (MPI) with probabilistic and deterministic matching
- Support for multiple identifiers per patient (hospital MRN, national ID, etc.)
- Versioned records with full audit trail
- Soft deletes (never hard delete clinical data)

#### 2.2 Medical History Service
- Diagnoses (ICD-10 coded), procedures (CPT coded)
- Allergies and adverse reactions
- Immunization records
- Surgical history
- Family medical history
- Social history (smoking, alcohol — as clinically relevant)

#### 2.3 Appointment Service
- Appointments aggregated from all connected hospitals
- Status tracking: scheduled, confirmed, checked-in, completed, cancelled, no-show
- Provider and facility association
- Appointment notifications and reminders

#### 2.4 Prescription Service
- Active and historical medications
- Dosage, frequency, route, duration
- Prescribing provider and facility
- Refill tracking
- Integration point for AI drug interaction detection

#### 2.5 Lab Report Service
- Lab orders and results from all sources
- LOINC code mapping for standardization
- Reference range association
- Abnormal result flagging
- Trend analysis data for time-series visualization

#### 2.6 Medical Imaging Metadata
- Store metadata only (not DICOM pixels — those stay at the hospital PACS)
- Study type, body part, modality, date, facility
- Links/references to original images at source (if accessible)
- Radiology report text association

#### 2.7 Timeline Service
- Chronological aggregation of all clinical events
- Filterable by event type, facility, provider, date range
- AI-enhanced summarization of timeline periods
- Visual timeline rendering data for portals

#### 2.8 Patient Matching Engine
- Probabilistic matching using name, DOB, gender, identifiers, address, phone
- Configurable matching thresholds
- Manual review queue for potential duplicates
- Merge and unmerge capabilities with full audit trail

---

### Module 3: AI Module

> [!NOTE]
> All AI models operate on **de-identified or minimally-necessary** data. No model training occurs on raw PHI without consent and anonymization.

#### 3.1 Disease Prediction
- Predict risk for chronic conditions (diabetes, hypertension, cardiovascular disease)
- Input: demographics, vitals history, lab trends, diagnoses, medications
- Output: risk probability + contributing factors + confidence interval
- Models: Gradient Boosted Trees (XGBoost/LightGBM) for tabular clinical data

#### 3.2 AI-Generated Patient Summary
- Generate natural language summaries of a patient's clinical history
- Configurable detail levels: brief (for quick review), detailed (for case handoff)
- Temporal summarization: "last 6 months," "since last visit," "complete history"
- LLM-powered with structured clinical data as input context

#### 3.3 Drug Interaction Detection
- Check prescribed medications against known interaction databases
- Severity classification: contraindicated, major, moderate, minor
- Integration with RxNorm/RxNav for drug normalization
- Real-time alerting during prescription entry
- Support for drug-allergy and drug-condition interactions

#### 3.4 Readmission Prediction
- Predict 30-day readmission risk post-discharge
- Input: discharge diagnosis, LOS, comorbidities, prior admissions, social factors
- Output: risk score + top risk factors
- Model: Logistic Regression or Random Forest (interpretable by design)

#### 3.5 Health Risk Scoring
- Composite health risk score per patient (0-100 scale)
- Factor in: age, chronic conditions, medication burden, recent hospitalizations, lab trends
- Risk stratification: low, moderate, high, critical
- Population health dashboard data

#### 3.6 Explainable AI (XAI)
- SHAP values for feature importance on every prediction
- LIME explanations for individual predictions
- Natural language explanation generation ("The high risk score is primarily driven by...")
- Audit-ready explanation logs for every AI decision
- Confidence scores and uncertainty quantification

#### 3.7 Clinical Decision Support (CDS)
- Rule-based + ML-based clinical alerts
- Preventive care reminders (screening schedules, vaccination due dates)
- Evidence-based treatment recommendations with citation links
- Clinical guideline adherence checking
- Alert fatigue management: prioritization and suppression of low-value alerts

#### 3.8 Medical Timeline Generation
- AI-curated timeline highlighting clinically significant events
- Pattern detection across timeline (e.g., recurring symptoms, escalating lab values)
- Automated narrative generation for timeline segments

#### 3.9 RAG-Based AI Assistant for Doctors
- Retrieval-Augmented Generation using:
  - Patient's own clinical data (with access control)
  - Medical knowledge bases (PubMed abstracts, clinical guidelines, drug references)
  - Platform's curated medical ontology
- Conversational interface for clinical queries
- Citation of sources for every response
- Guardrails: no definitive diagnoses, always defer to clinical judgment
- Conversation history per session with audit logging

---

### Module 4: Medical Document Intelligence

#### 4.1 OCR Engine
- Process scanned documents: lab reports, discharge summaries, prescriptions, referral letters
- Support formats: PDF, JPEG, PNG, TIFF
- Pre-processing: deskew, denoise, contrast enhancement
- Multi-language support (English primary, extensible)
- Confidence scoring per extracted text region

#### 4.2 Document Classification
- Classify documents into types: lab report, prescription, discharge summary, imaging report, consent form, insurance document
- ML classifier trained on labeled healthcare documents
- Multi-label support (a single document may contain multiple types)
- Routing to appropriate extraction pipeline based on classification

#### 4.3 Structured Data Extraction
- Named Entity Recognition (NER) for medical entities: medications, dosages, diagnoses, lab values, dates, provider names
- Relation extraction: link medications to dosages, diagnoses to dates
- Table extraction from structured reports
- Template-based extraction for known document formats

#### 4.4 Automatic Database Updates
- Map extracted entities to the unified data model
- Confidence-based auto-update: high confidence → auto-insert, low confidence → review queue
- Human-in-the-loop verification for low-confidence extractions
- Provenance tracking: every auto-inserted record links back to its source document

---

### Module 5: Privacy-Preserving Research Platform

#### 5.1 Data Anonymization
- Remove or generalize all 18 HIPAA identifiers
- k-anonymity, l-diversity, t-closeness enforcement
- Generalization hierarchies for quasi-identifiers (age → age range, zip → first 3 digits)
- Suppression of rare values that could enable re-identification

#### 5.2 Pseudonymization
- Replace identifiers with consistent pseudonyms (reversible only by authorized personnel)
- Cryptographic pseudonym generation (HMAC-based)
- Key management with HSM or vault integration
- Support for longitudinal research (same patient → same pseudonym across datasets)

#### 5.3 Consent Management
- Granular consent tracking per patient per data use category
- Consent types: treatment, research (general), research (specific study), data sharing
- Consent withdrawal with cascade effect (remove from active datasets)
- Consent audit trail

#### 5.4 Dataset Generation
- Query builder for research cohort selection
- Configurable output formats: CSV, Parquet, FHIR Bundles
- Synthetic data generation for testing and education (using differential privacy or generative models)
- Dataset versioning and reproducibility

#### 5.5 Research Approval Workflow
- Multi-step approval: researcher request → ethics committee review → data steward approval → dataset generation
- Approval status tracking and notifications
- Expiration dates on dataset access
- Usage reporting and compliance monitoring

#### 5.6 Privacy Validation
- Automated re-identification risk assessment before dataset release
- Statistical disclosure control checks
- Minimum cell size enforcement for aggregated data
- Privacy impact assessment generation

---

### Module 6: Security Framework

#### 6.1 Authentication
- **JWT tokens**: short-lived access tokens (15 min) + long-lived refresh tokens (7 days)
- **OAuth2**: Authorization Code flow for web apps, Client Credentials for service-to-service
- **MFA**: TOTP (authenticator app), SMS OTP (fallback), WebAuthn/FIDO2 (passwordless)
- Session management with device tracking
- Account lockout after configurable failed attempts

#### 6.2 Authorization
- **RBAC** (Role-Based Access Control):
  - Roles: super_admin, hospital_admin, doctor, nurse, lab_tech, pharmacist, patient, researcher
  - Permissions: read, write, delete, approve, export — per resource type
- **ABAC** (Attribute-Based Access Control):
  - Policies based on: user department, patient's treating hospital, data sensitivity level, time of day, IP range
  - Example: "A doctor can only view patients from their own hospital unless emergency access is invoked"
- Policy engine evaluating RBAC + ABAC in combination

#### 6.3 Encryption
- **Data at rest**: AES-256-GCM for sensitive fields (SSN, diagnosis text, genetic data)
- **Data in transit**: TLS 1.3 for all communications
- **Key management**: Vault-based key rotation, envelope encryption
- **Database-level**: Transparent Data Encryption (TDE) on primary database

#### 6.4 Audit Logging
- Immutable, append-only audit log
- Captures: who, what, when, where (IP), why (action context), on which resource
- Tamper-evident: hash-chained log entries (each entry includes hash of previous entry)
- Separate audit database — not modifiable by application code
- Retention: minimum 7 years (healthcare compliance standard)

#### 6.5 API Gateway
- Single entry point for all API requests
- Request authentication and token validation
- Request/response logging
- API versioning support (URL path: `/api/v1/`, `/api/v2/`)
- Request transformation and routing

#### 6.6 Rate Limiting
- Per-user, per-IP, and per-API-key rate limits
- Tiered limits by role (system integrations get higher limits)
- Sliding window algorithm
- 429 responses with Retry-After header
- DDoS mitigation at the gateway level

#### 6.7 Intrusion Detection
- Anomaly detection on API access patterns
- Alert on: unusual data access volumes, off-hours access, geographic anomalies
- Integration with SIEM (Security Information and Event Management)
- Automated response: temporary account suspension on confirmed anomalies

#### 6.8 Emergency Break-Glass Access
- Override normal access controls in clinical emergencies
- Requires: reason documentation, is logged with elevated audit priority
- Automatic notification to security team and patient
- Time-limited (auto-revokes after configurable duration, e.g., 4 hours)
- Post-incident review workflow

#### 6.9 Tamper-Evident Audit Logs
- Hash chain: `hash(entry_n) = SHA-256(entry_n_data + hash(entry_{n-1}))`
- Periodic integrity verification (cron job checks chain validity)
- External witness: periodic hash anchoring to an immutable store
- Alerts on chain breakage

---

### Modules 7–10: Portal Responsibilities

#### Module 7: Patient Portal

| Feature | Description |
|---|---|
| Medical Records | View unified medical records from all connected hospitals |
| Timeline | Interactive visual timeline of all clinical events |
| Appointments | View upcoming/past appointments from all hospitals |
| Consent Management | Grant/revoke consent for data sharing and research participation |
| Notifications | Appointment reminders, lab result availability, prescription refills |
| Profile | Manage personal details, emergency contacts, insurance info |
| Document Upload | Upload external documents for OCR processing |

#### Module 8: Doctor Portal

| Feature | Description |
|---|---|
| Patient Search | Search across the unified patient repository with filters |
| AI Assistant | RAG-based conversational AI for clinical queries about a patient |
| Patient Summary | AI-generated summaries at configurable detail levels |
| Prescriptions | View prescription history; drug interaction alerts on new prescriptions |
| Lab Reports | View lab results with trends, abnormal flags, and AI interpretations |
| Medical History | Complete cross-hospital medical history with timeline |
| Clinical Recommendations | AI-powered CDS alerts and preventive care reminders |
| Referral Management | Create and track referrals across connected hospitals |

#### Module 9: Hospital Administration Portal

| Feature | Description |
|---|---|
| User Management | CRUD for hospital staff accounts, role assignment |
| Department Management | Manage hospital departments and their data access policies |
| Integration Monitoring | Real-time status of all connectors, sync jobs, error rates |
| Sync Dashboard | Visual dashboard of synchronization status per data type |
| API Management | View API usage, manage API keys, configure webhooks |
| Data Quality | Dashboard showing validation errors, data completeness metrics |

#### Module 10: Super Admin Portal

| Feature | Description |
|---|---|
| Hospital Onboarding | Guided workflow to onboard new hospitals (create connectors, map fields, test sync) |
| Connector Management | CRUD connectors, view status, configure sync schedules |
| AI Connector Generator | Upload schemas/docs and use AI to generate connector configs |
| Security Monitoring | Real-time security dashboard: failed logins, anomalies, active sessions |
| Research Approvals | Review and approve/reject research dataset requests |
| AI Model Management | View model performance metrics, retrain triggers, A/B test configurations |
| Audit Monitoring | Search and review audit logs, integrity verification status |
| System Health | Infrastructure monitoring: CPU, memory, disk, queue depths, error rates |

---

## 5. Data Flow Between Modules

### Primary Data Flow Diagram

```mermaid
flowchart TD
    A["Hospital Systems"] -->|"Raw Data<br/>(REST/DB/File/FHIR/HL7)"| B["Integration Engine"]
    B -->|"Transform + Validate"| C{"Validation<br/>Passed?"}
    C -->|"Yes"| D["Patient Repository"]
    C -->|"No"| E["Error Queue"]
    E -->|"Retry / Manual Fix"| B

    D -->|"Clinical Events"| F["Event Bus"]
    F -->|"New Lab Result"| G["AI Module"]
    F -->|"New Document"| H["Document Intelligence"]
    F -->|"Data Available"| I["Notification Engine"]

    G -->|"Predictions + Insights"| D
    H -->|"Structured Data"| D

    D -->|"Query API"| J["Patient Portal"]
    D -->|"Query API"| K["Doctor Portal"]
    D -->|"Admin API"| L["Admin Portal"]

    D -->|"Anonymized Query"| M["Research Platform"]
    M -->|"Approved Dataset"| N["Researcher"]

    O["Security Framework"] -.->|"Auth + Authz + Audit"| B & D & G & H & M & J & K & L
```

### Data Flow Descriptions

| Flow | Source | Destination | Data | Protocol | Security |
|---|---|---|---|---|---|
| Hospital → Integration | Hospital HIS | Integration Engine | Clinical records, lab results, prescriptions | REST, JDBC, SFTP, MLLP | API keys, TLS, VPN |
| Integration → Repository | Integration Engine | Patient Repository | Transformed, validated, mapped records | Internal event bus | Service-to-service auth |
| Repository → AI | Patient Repository | AI Module | De-identified or authorized clinical data | Internal API call | ABAC policy check |
| AI → Repository | AI Module | Patient Repository | Predictions, risk scores, summaries | Internal event bus | Signed payloads |
| Documents → Intelligence | Upload / Integration | Document Intelligence | Scanned documents, PDFs | Internal file queue | Encrypted at rest |
| Intelligence → Repository | Document Intelligence | Patient Repository | Extracted structured data | Internal event bus | Confidence-gated |
| Repository → Research | Patient Repository | Research Platform | Anonymized/pseudonymized datasets | Internal API | Consent + anonymization check |
| Repository → Portals | Patient Repository | All Portals | User-authorized clinical data | REST API via Gateway | JWT + RBAC + ABAC |
| Security → All | Security Framework | All Modules | Auth tokens, policy decisions, audit events | Middleware injection | N/A (is the security layer) |

---

## 6. Integration Workflow

### Hospital Onboarding Workflow

```mermaid
sequenceDiagram
    participant SA as Super Admin
    participant CG as AI Connector Generator
    participant IE as Integration Engine
    participant VE as Validation Engine
    participant CPR as Patient Repository
    participant AM as Admin Monitoring

    SA->>CG: Upload hospital schema/API docs/sample data
    CG->>CG: AI Analysis (schema analysis, semantic matching)
    CG->>SA: Suggest field mappings + transformations + validation rules
    SA->>SA: Review and adjust suggestions
    SA->>IE: Save connector configuration
    IE->>IE: Initialize connector (test connection)
    IE->>SA: Connection test results
    SA->>IE: Trigger test sync (small batch)
    IE->>VE: Validate transformed records
    VE->>SA: Validation report (errors/warnings)
    SA->>SA: Fix mapping issues (if any)
    SA->>IE: Trigger full initial sync
    IE->>CPR: Load historical data
    CPR->>CPR: Patient matching + merge
    IE->>AM: Sync status + metrics
    SA->>IE: Configure sync schedule (e.g., every 15 min)
    IE->>IE: Start scheduled incremental sync
```

### Ongoing Synchronization Workflow

```mermaid
sequenceDiagram
    participant HS as Hospital System
    participant IE as Integration Engine
    participant DTE as Data Transform Engine
    participant VE as Validation Engine
    participant SE as Sync Engine
    participant CPR as Patient Repository
    participant EB as Event Bus
    participant AI as AI Module

    Note over IE: Scheduled sync trigger (or webhook from hospital)
    IE->>HS: Pull delta changes since last sync
    HS-->>IE: Raw data (API response / DB query result / file)
    IE->>DTE: Raw data
    DTE->>DTE: Apply transformation pipeline
    DTE->>VE: Transformed data
    VE->>VE: Schema + business rule validation
    alt Validation Passed
        VE->>SE: Valid records
        SE->>SE: Deduplication + conflict resolution
        SE->>CPR: Upsert into unified repository
        CPR->>EB: Emit domain events (PatientUpdated, LabResultAdded, etc.)
        EB->>AI: Trigger relevant AI processing
    else Validation Failed
        VE->>IE: Error records + error details
        IE->>IE: Route to retry queue or dead letter queue
        IE->>EB: Emit SyncError event
    end
```

---

## 7. Security Architecture

### Zero Trust Architecture Diagram

```mermaid
graph TB
    subgraph "Perimeter"
        WAF["Web Application Firewall"]
        CDN["CDN / DDoS Protection"]
    end

    subgraph "API Gateway Layer"
        GW["API Gateway"]
        RL["Rate Limiter"]
        TV["Token Validator"]
    end

    subgraph "Authentication"
        IDP["Identity Provider"]
        MFA_S["MFA Service"]
        JWT_S["JWT Service"]
        OAUTH["OAuth2 Server"]
    end

    subgraph "Authorization"
        PE["Policy Engine"]
        RBAC_S["RBAC Store"]
        ABAC_S["ABAC Policy Store"]
    end

    subgraph "Data Protection"
        ENC["Encryption Service"]
        KMS["Key Management (Vault)"]
        MASK["Data Masking Service"]
    end

    subgraph "Monitoring"
        AUDIT["Audit Logger"]
        IDS["Intrusion Detection"]
        SIEM_S["SIEM Integration"]
        ALERT["Alert Engine"]
    end

    CDN --> WAF --> GW
    GW --> RL --> TV
    TV --> IDP
    IDP --> MFA_S
    IDP --> JWT_S
    IDP --> OAUTH
    TV -->|"Valid Token"| PE
    PE --> RBAC_S & ABAC_S
    PE -->|"Authorized"| ENC
    ENC --> KMS

    GW --> AUDIT
    AUDIT --> IDS
    IDS --> SIEM_S
    IDS --> ALERT
```

### Security Layers Detail

| Layer | Component | Purpose |
|---|---|---|
| **Network** | WAF + CDN | Block common attacks (SQLi, XSS, DDoS) |
| **Transport** | TLS 1.3 | Encrypt all data in transit |
| **Gateway** | API Gateway + Rate Limiter | Request validation, throttling, routing |
| **Identity** | JWT + OAuth2 + MFA | Prove who you are |
| **Access** | RBAC + ABAC Policy Engine | Determine what you can do |
| **Data** | AES-256 + Masking + Tokenization | Protect sensitive data at rest and in display |
| **Audit** | Tamper-evident logs | Record everything that happened |
| **Detection** | IDS + Anomaly Detection | Identify suspicious behavior |
| **Response** | Automated alerts + account suspension | React to threats |

### RBAC Role Hierarchy

```mermaid
graph TD
    SA["Super Admin<br/>Full system access"]
    HA["Hospital Admin<br/>Hospital-scoped management"]
    DR["Doctor<br/>Clinical data access (own patients)"]
    NR["Nurse<br/>Clinical data access (limited)"]
    LT["Lab Tech<br/>Lab data only"]
    PH["Pharmacist<br/>Prescription data only"]
    PT["Patient<br/>Own data only"]
    RS["Researcher<br/>Anonymized data only"]

    SA --> HA
    HA --> DR & NR & LT & PH
    DR --> PT
```

### ABAC Policy Examples

| Policy Name | Subject | Action | Resource | Condition |
|---|---|---|---|---|
| DoctorViewOwnPatients | role=doctor | read | patient_record | patient.hospital = doctor.hospital |
| LabTechViewLabOnly | role=lab_tech | read | lab_report | lab.hospital = tech.hospital |
| ResearcherAnonymizedOnly | role=researcher | read | dataset | dataset.is_anonymized = true |
| BreakGlassOverride | role=doctor | read | any_patient_record | emergency_flag = true AND reason_documented = true |
| TimeRestrictedAccess | role=nurse | write | patient_record | time_of_day BETWEEN shift_start AND shift_end |

---

## 8. AI Architecture

### AI System Architecture

```mermaid
graph TB
    subgraph "Data Layer"
        CPR_D["Patient Repository"]
        KB["Medical Knowledge Base<br/>(PubMed, Clinical Guidelines, Drug DB)"]
        VDB["Vector Database<br/>(pgvector)"]
    end

    subgraph "Feature Engineering"
        FE["Feature Store"]
        DP["Data Preprocessing"]
        EMB["Embedding Service"]
    end

    subgraph "Model Layer"
        subgraph "Traditional ML Models"
            M1["Disease Prediction<br/>(XGBoost)"]
            M2["Readmission Prediction<br/>(Random Forest)"]
            M3["Health Risk Scoring<br/>(Gradient Boosting)"]
            M4["Document Classifier<br/>(Fine-tuned BERT)"]
        end
        subgraph "LLM Services"
            M5["Patient Summary<br/>(LLM)"]
            M6["RAG Assistant<br/>(LLM + Retrieval)"]
            M7["Timeline Narrator<br/>(LLM)"]
        end
        subgraph "Specialized Models"
            M8["NER Model<br/>(BioBERT / scispaCy)"]
            M9["Drug Interaction<br/>(Rules + ML)"]
        end
    end

    subgraph "Explainability"
        SHAP["SHAP Explainer"]
        LIME["LIME Explainer"]
        NLE["Natural Language<br/>Explanation Generator"]
    end

    subgraph "AI Serving"
        API_AI["AI API Layer"]
        CACHE_AI["Prediction Cache"]
        QUEUE_AI["Async Prediction Queue"]
    end

    subgraph "Model Management"
        REG["Model Registry"]
        MON_AI["Model Monitoring"]
        RETRAIN["Retraining Pipeline"]
    end

    CPR_D --> DP --> FE
    KB --> EMB --> VDB
    FE --> M1 & M2 & M3
    FE --> M4
    CPR_D --> M5 & M7
    VDB --> M6
    CPR_D --> M8
    CPR_D --> M9

    M1 & M2 & M3 --> SHAP & LIME
    SHAP & LIME --> NLE

    M1 & M2 & M3 & M4 & M5 & M6 & M7 & M8 & M9 --> API_AI
    API_AI --> CACHE_AI
    API_AI --> QUEUE_AI

    API_AI --> REG
    REG --> MON_AI --> RETRAIN
    RETRAIN --> REG
```

### AI Model Catalog

| Model | Type | Framework | Input | Output | Latency Target |
|---|---|---|---|---|---|
| Disease Prediction | Tabular ML | XGBoost / scikit-learn | Demographics, vitals, labs, diagnoses | Risk probability + SHAP values | < 200ms |
| Readmission Prediction | Tabular ML | Random Forest / LightGBM | Discharge data, comorbidities, history | 30-day readmission risk score | < 200ms |
| Health Risk Scoring | Tabular ML | Gradient Boosting | Composite clinical features | 0-100 risk score + factors | < 200ms |
| Document Classifier | NLP | Fine-tuned BERT | Document text (from OCR) | Document type label + confidence | < 500ms |
| NER / Entity Extraction | NLP | BioBERT / scispaCy | Clinical text | Medical entities + relations | < 1s |
| Patient Summary | LLM | Gemini API / OpenAI API | Structured clinical data (JSON) | Natural language summary | < 5s |
| RAG Assistant | LLM + Retrieval | LangChain + LLM API | Doctor query + patient context + KB | Answer + citations | < 8s |
| Drug Interaction | Rules + ML | Custom rules engine + classifier | Medication list | Interactions + severity | < 100ms |
| Timeline Generator | LLM | Gemini API / OpenAI API | Chronological clinical events | Narrative timeline | < 5s |
| AI Connector Generator | LLM | Gemini API / OpenAI API | Schema/API docs/sample data | Mapping config + transforms | < 30s |

### RAG Architecture (AI Assistant for Doctors)

```mermaid
sequenceDiagram
    participant Dr as Doctor
    participant UI as Doctor Portal
    participant RAG as RAG Service
    participant VDB as Vector DB
    participant CPR as Patient Repository
    participant LLM as LLM Service
    participant AUDIT as Audit Logger

    Dr->>UI: Ask clinical question about patient
    UI->>RAG: Query + patient_id + session_id
    RAG->>CPR: Fetch patient clinical context (authorized data only)
    RAG->>RAG: Generate query embedding
    RAG->>VDB: Semantic search (medical KB + patient data)
    VDB-->>RAG: Top-K relevant chunks + sources
    RAG->>RAG: Construct prompt (system instructions + context + query)
    RAG->>LLM: Send augmented prompt
    LLM-->>RAG: Generated response
    RAG->>RAG: Post-process (add citations, apply guardrails)
    RAG->>AUDIT: Log query + response + sources
    RAG-->>UI: Response with citations
    UI-->>Dr: Display answer with source references
```

---

## 9. Research Workflow

### End-to-End Research Data Access Workflow

```mermaid
sequenceDiagram
    participant R as Researcher
    participant RP as Research Portal
    participant AW as Approval Workflow
    participant EC as Ethics Committee
    participant DS as Data Steward
    participant CM as Consent Manager
    participant AN as Anonymization Engine
    participant PV as Privacy Validator
    participant DG as Dataset Generator
    participant AL as Audit Logger

    R->>RP: Submit research data request
    Note over RP: Request includes: study purpose, data elements needed,<br/>cohort criteria, intended use, expected duration

    RP->>AW: Create approval request
    AW->>EC: Route for ethics review
    EC->>AW: Approve / Request changes / Reject
    alt Ethics Approved
        AW->>DS: Route for data steward review
        DS->>AW: Approve / Reject
    end

    alt Fully Approved
        AW->>CM: Check patient consent status for requested data
        CM-->>AW: Consent coverage report
        Note over AW: Only include patients who have consented

        AW->>AN: Trigger anonymization pipeline
        AN->>AN: Apply k-anonymity, l-diversity
        AN->>AN: Remove/generalize HIPAA identifiers
        AN->>PV: Validate privacy guarantees
        PV->>PV: Re-identification risk assessment
        PV-->>AN: Privacy validation result

        alt Privacy Valid
            AN->>DG: Generate anonymized dataset
            DG->>DG: Apply output format (CSV/Parquet/FHIR)
            DG-->>RP: Dataset ready for download
            RP->>R: Notify: dataset available (time-limited access)
            AL->>AL: Log entire workflow with hash
        else Privacy Risk Too High
            PV->>AW: Reject with risk report
            AW->>R: Notify: additional anonymization needed
        end
    end
```

### Research Data Access Levels

| Level | Data Type | Anonymization | Approval Required | Use Case |
|---|---|---|---|---|
| Level 1 | Aggregate statistics | Fully anonymized | Auto-approved | Population health dashboards |
| Level 2 | Anonymized individual records | k-anonymity (k≥5) | Ethics committee | Epidemiological research |
| Level 3 | Pseudonymized records | Pseudonyms, quasi-identifiers generalized | Ethics + Data steward | Longitudinal studies |
| Level 4 | Limited dataset | Dates, zip (3-digit) retained | Ethics + Data steward + patient consent | Clinical trials |

---

## 10. Folder Structure

> [!TIP]
> The structure follows **screaming architecture** — the folder names tell you what the system does, not what framework it uses.

```
ai-centralized-healthcare-platform/
│
├── docs/                                    # Documentation
│   ├── architecture/                        # Architecture diagrams and decisions
│   │   ├── system-architecture.md
│   │   ├── security-architecture.md
│   │   ├── ai-architecture.md
│   │   └── diagrams/                        # Draw.io / Mermaid source files
│   ├── api/                                 # API documentation
│   │   ├── openapi/                         # OpenAPI specs per module
│   │   └── postman/                         # Postman collections
│   ├── runbooks/                            # Operational runbooks
│   └── onboarding/                          # Developer onboarding guides
│
├── backend/                                 # Backend (Node.js / NestJS)
│   ├── src/
│   │   ├── main.ts                          # Application entry point
│   │   ├── app.module.ts                    # Root module
│   │   │
│   │   ├── common/                          # Shared utilities and base classes
│   │   │   ├── decorators/                  # Custom decorators
│   │   │   ├── filters/                     # Exception filters
│   │   │   ├── guards/                      # Auth guards
│   │   │   ├── interceptors/                # Logging, transform interceptors
│   │   │   ├── pipes/                       # Validation pipes
│   │   │   ├── interfaces/                  # Shared interfaces
│   │   │   ├── constants/                   # App-wide constants
│   │   │   ├── utils/                       # Utility functions
│   │   │   └── dto/                         # Shared DTOs
│   │   │
│   │   ├── config/                          # Configuration module
│   │   │   ├── config.module.ts
│   │   │   ├── database.config.ts
│   │   │   ├── redis.config.ts
│   │   │   ├── queue.config.ts
│   │   │   └── ai.config.ts
│   │   │
│   │   ├── modules/                         # Feature modules (bounded contexts)
│   │   │   │
│   │   │   ├── integration-engine/          # Module 1: Hospital Integration
│   │   │   │   ├── integration.module.ts
│   │   │   │   ├── connectors/
│   │   │   │   │   ├── rest-api/
│   │   │   │   │   │   ├── rest-connector.service.ts
│   │   │   │   │   │   ├── rest-connector.factory.ts
│   │   │   │   │   │   └── rest-connector.interface.ts
│   │   │   │   │   ├── database/
│   │   │   │   │   │   ├── db-connector.service.ts
│   │   │   │   │   │   ├── db-connector.factory.ts
│   │   │   │   │   │   ├── adapters/
│   │   │   │   │   │   │   ├── mysql.adapter.ts
│   │   │   │   │   │   │   ├── postgres.adapter.ts
│   │   │   │   │   │   │   ├── mssql.adapter.ts
│   │   │   │   │   │   │   └── oracle.adapter.ts
│   │   │   │   │   │   └── db-connector.interface.ts
│   │   │   │   │   ├── file-import/
│   │   │   │   │   │   ├── file-import.service.ts
│   │   │   │   │   │   ├── parsers/
│   │   │   │   │   │   │   ├── csv.parser.ts
│   │   │   │   │   │   │   ├── excel.parser.ts
│   │   │   │   │   │   │   ├── xml.parser.ts
│   │   │   │   │   │   │   └── json.parser.ts
│   │   │   │   │   │   └── file-import.interface.ts
│   │   │   │   │   ├── fhir/
│   │   │   │   │   │   ├── fhir.adapter.ts
│   │   │   │   │   │   ├── fhir-resource.mapper.ts
│   │   │   │   │   │   └── fhir.interface.ts
│   │   │   │   │   └── hl7/
│   │   │   │   │       ├── hl7.parser.ts
│   │   │   │   │       ├── hl7-mllp.listener.ts
│   │   │   │   │       └── hl7.interface.ts
│   │   │   │   ├── transformation/
│   │   │   │   │   ├── transformation.service.ts
│   │   │   │   │   ├── transformation.pipeline.ts
│   │   │   │   │   ├── transforms/                # Built-in transforms
│   │   │   │   │   │   ├── date-format.transform.ts
│   │   │   │   │   │   ├── unit-conversion.transform.ts
│   │   │   │   │   │   ├── code-mapping.transform.ts
│   │   │   │   │   │   └── string-normalize.transform.ts
│   │   │   │   │   └── transformation.interface.ts
│   │   │   │   ├── mapping/
│   │   │   │   │   ├── field-mapping.service.ts
│   │   │   │   │   ├── mapping-template.repository.ts
│   │   │   │   │   └── field-mapping.interface.ts
│   │   │   │   ├── validation/
│   │   │   │   │   ├── validation.service.ts
│   │   │   │   │   ├── validators/
│   │   │   │   │   │   ├── schema.validator.ts
│   │   │   │   │   │   ├── business-rule.validator.ts
│   │   │   │   │   │   └── cross-field.validator.ts
│   │   │   │   │   └── validation.interface.ts
│   │   │   │   ├── sync/
│   │   │   │   │   ├── sync.service.ts
│   │   │   │   │   ├── sync-scheduler.service.ts
│   │   │   │   │   ├── conflict-resolver.service.ts
│   │   │   │   │   └── sync.interface.ts
│   │   │   │   ├── error-handling/
│   │   │   │   │   ├── retry-queue.service.ts
│   │   │   │   │   ├── dead-letter.service.ts
│   │   │   │   │   └── error-handler.service.ts
│   │   │   │   ├── ai-connector-generator/
│   │   │   │   │   ├── connector-generator.service.ts
│   │   │   │   │   ├── schema-analyzer.service.ts
│   │   │   │   │   ├── semantic-matcher.service.ts
│   │   │   │   │   └── config-generator.service.ts
│   │   │   │   ├── entities/
│   │   │   │   │   ├── connector.entity.ts
│   │   │   │   │   ├── sync-job.entity.ts
│   │   │   │   │   ├── field-mapping.entity.ts
│   │   │   │   │   └── sync-error.entity.ts
│   │   │   │   ├── dto/
│   │   │   │   └── controllers/
│   │   │   │       ├── connector.controller.ts
│   │   │   │       ├── sync.controller.ts
│   │   │   │       └── connector-generator.controller.ts
│   │   │   │
│   │   │   ├── patient-repository/            # Module 2: Patient Repository
│   │   │   │   ├── patient-repository.module.ts
│   │   │   │   ├── services/
│   │   │   │   │   ├── patient.service.ts
│   │   │   │   │   ├── medical-history.service.ts
│   │   │   │   │   ├── appointment.service.ts
│   │   │   │   │   ├── prescription.service.ts
│   │   │   │   │   ├── lab-report.service.ts
│   │   │   │   │   ├── imaging-metadata.service.ts
│   │   │   │   │   ├── timeline.service.ts
│   │   │   │   │   └── patient-matching.service.ts
│   │   │   │   ├── entities/
│   │   │   │   │   ├── patient.entity.ts
│   │   │   │   │   ├── medical-history.entity.ts
│   │   │   │   │   ├── appointment.entity.ts
│   │   │   │   │   ├── prescription.entity.ts
│   │   │   │   │   ├── lab-report.entity.ts
│   │   │   │   │   ├── imaging-metadata.entity.ts
│   │   │   │   │   └── patient-identifier.entity.ts
│   │   │   │   ├── dto/
│   │   │   │   └── controllers/
│   │   │   │
│   │   │   ├── ai-module/                     # Module 3: AI
│   │   │   │   ├── ai.module.ts
│   │   │   │   ├── services/
│   │   │   │   │   ├── disease-prediction.service.ts
│   │   │   │   │   ├── patient-summary.service.ts
│   │   │   │   │   ├── drug-interaction.service.ts
│   │   │   │   │   ├── readmission-prediction.service.ts
│   │   │   │   │   ├── health-risk-scoring.service.ts
│   │   │   │   │   ├── explainable-ai.service.ts
│   │   │   │   │   ├── clinical-decision-support.service.ts
│   │   │   │   │   ├── timeline-generator.service.ts
│   │   │   │   │   └── rag-assistant.service.ts
│   │   │   │   ├── models/                    # Model configuration & loading
│   │   │   │   │   ├── model-registry.service.ts
│   │   │   │   │   └── model-monitor.service.ts
│   │   │   │   ├── rag/
│   │   │   │   │   ├── retriever.service.ts
│   │   │   │   │   ├── prompt-builder.service.ts
│   │   │   │   │   ├── response-processor.service.ts
│   │   │   │   │   └── guardrails.service.ts
│   │   │   │   ├── feature-engineering/
│   │   │   │   │   └── feature-store.service.ts
│   │   │   │   ├── dto/
│   │   │   │   └── controllers/
│   │   │   │       ├── ai-prediction.controller.ts
│   │   │   │       └── ai-assistant.controller.ts
│   │   │   │
│   │   │   ├── document-intelligence/         # Module 4: Document Intelligence
│   │   │   │   ├── document-intelligence.module.ts
│   │   │   │   ├── services/
│   │   │   │   │   ├── ocr.service.ts
│   │   │   │   │   ├── document-classifier.service.ts
│   │   │   │   │   ├── data-extractor.service.ts
│   │   │   │   │   └── auto-updater.service.ts
│   │   │   │   ├── dto/
│   │   │   │   └── controllers/
│   │   │   │
│   │   │   ├── research-platform/             # Module 5: Research
│   │   │   │   ├── research.module.ts
│   │   │   │   ├── services/
│   │   │   │   │   ├── anonymization.service.ts
│   │   │   │   │   ├── pseudonymization.service.ts
│   │   │   │   │   ├── consent-manager.service.ts
│   │   │   │   │   ├── dataset-generator.service.ts
│   │   │   │   │   ├── approval-workflow.service.ts
│   │   │   │   │   └── privacy-validator.service.ts
│   │   │   │   ├── entities/
│   │   │   │   ├── dto/
│   │   │   │   └── controllers/
│   │   │   │
│   │   │   ├── security/                      # Module 6: Security Framework
│   │   │   │   ├── security.module.ts
│   │   │   │   ├── authentication/
│   │   │   │   │   ├── auth.service.ts
│   │   │   │   │   ├── jwt.strategy.ts
│   │   │   │   │   ├── oauth2.strategy.ts
│   │   │   │   │   ├── mfa.service.ts
│   │   │   │   │   └── session.service.ts
│   │   │   │   ├── authorization/
│   │   │   │   │   ├── rbac.guard.ts
│   │   │   │   │   ├── abac.guard.ts
│   │   │   │   │   ├── policy-engine.service.ts
│   │   │   │   │   └── policies/
│   │   │   │   │       ├── doctor.policy.ts
│   │   │   │   │       ├── patient.policy.ts
│   │   │   │   │       ├── admin.policy.ts
│   │   │   │   │       └── break-glass.policy.ts
│   │   │   │   ├── encryption/
│   │   │   │   │   ├── encryption.service.ts
│   │   │   │   │   └── key-management.service.ts
│   │   │   │   ├── audit/
│   │   │   │   │   ├── audit-logger.service.ts
│   │   │   │   │   ├── tamper-evident.service.ts
│   │   │   │   │   └── audit.entity.ts
│   │   │   │   ├── gateway/
│   │   │   │   │   ├── api-gateway.middleware.ts
│   │   │   │   │   └── rate-limiter.service.ts
│   │   │   │   ├── intrusion-detection/
│   │   │   │   │   ├── anomaly-detector.service.ts
│   │   │   │   │   └── ids.service.ts
│   │   │   │   └── controllers/
│   │   │   │       ├── auth.controller.ts
│   │   │   │       └── user.controller.ts
│   │   │   │
│   │   │   └── notification/                  # Notification Engine
│   │   │       ├── notification.module.ts
│   │   │       ├── services/
│   │   │       │   ├── notification.service.ts
│   │   │       │   ├── email.service.ts
│   │   │       │   ├── sms.service.ts
│   │   │       │   └── push.service.ts
│   │   │       ├── templates/
│   │   │       └── controllers/
│   │   │
│   │   ├── database/                          # Database infrastructure
│   │   │   ├── migrations/                    # TypeORM migrations
│   │   │   ├── seeds/                         # Seed data
│   │   │   └── subscribers/                   # Entity subscribers (for events)
│   │   │
│   │   └── events/                            # Domain event bus
│   │       ├── event-bus.service.ts
│   │       ├── events/                        # Event definitions
│   │       │   ├── patient-updated.event.ts
│   │       │   ├── lab-result-added.event.ts
│   │       │   ├── sync-completed.event.ts
│   │       │   └── document-processed.event.ts
│   │       └── handlers/                      # Event handlers
│   │
│   ├── test/                                  # Test suites
│   │   ├── unit/
│   │   ├── integration/
│   │   └── e2e/
│   │
│   ├── package.json
│   ├── tsconfig.json
│   ├── nest-cli.json
│   └── .env.example
│
├── frontend/                                  # Frontend (Next.js)
│   ├── src/
│   │   ├── app/                               # Next.js App Router
│   │   │   ├── (auth)/                        # Auth layout group
│   │   │   │   ├── login/
│   │   │   │   ├── register/
│   │   │   │   └── mfa/
│   │   │   ├── (patient)/                     # Patient Portal
│   │   │   │   ├── dashboard/
│   │   │   │   ├── records/
│   │   │   │   ├── timeline/
│   │   │   │   ├── appointments/
│   │   │   │   ├── consent/
│   │   │   │   └── notifications/
│   │   │   ├── (doctor)/                      # Doctor Portal
│   │   │   │   ├── dashboard/
│   │   │   │   ├── patients/
│   │   │   │   │   └── [patientId]/
│   │   │   │   ├── ai-assistant/
│   │   │   │   ├── prescriptions/
│   │   │   │   └── lab-reports/
│   │   │   ├── (admin)/                       # Hospital Admin Portal
│   │   │   │   ├── dashboard/
│   │   │   │   ├── users/
│   │   │   │   ├── departments/
│   │   │   │   ├── integrations/
│   │   │   │   └── sync/
│   │   │   └── (super-admin)/                 # Super Admin Portal
│   │   │       ├── dashboard/
│   │   │       ├── hospitals/
│   │   │       ├── connectors/
│   │   │       ├── ai-connector-generator/
│   │   │       ├── security/
│   │   │       ├── research/
│   │   │       ├── ai-models/
│   │   │       └── audit/
│   │   │
│   │   ├── components/                        # Reusable UI components
│   │   │   ├── ui/                            # Primitives (button, card, input, etc.)
│   │   │   ├── layout/                        # Layout components (sidebar, header, etc.)
│   │   │   ├── charts/                        # Chart/visualization components
│   │   │   ├── timeline/                      # Timeline visualization
│   │   │   ├── forms/                         # Form components
│   │   │   └── ai/                            # AI-specific components (chat, predictions)
│   │   │
│   │   ├── hooks/                             # Custom React hooks
│   │   ├── lib/                               # Utility libraries
│   │   │   ├── api/                           # API client (Axios/fetch wrappers)
│   │   │   ├── auth/                          # Auth utilities
│   │   │   └── utils/                         # General utilities
│   │   │
│   │   ├── stores/                            # State management (Zustand)
│   │   ├── types/                             # TypeScript type definitions
│   │   └── styles/                            # Global styles and theme
│   │
│   ├── public/                                # Static assets
│   ├── package.json
│   ├── next.config.js
│   └── tsconfig.json
│
├── ai-services/                               # Python AI/ML services
│   ├── src/
│   │   ├── api/                               # FastAPI endpoints
│   │   │   ├── main.py
│   │   │   ├── routes/
│   │   │   │   ├── prediction.py
│   │   │   │   ├── summary.py
│   │   │   │   ├── rag.py
│   │   │   │   └── document.py
│   │   │   └── middleware/
│   │   ├── models/                            # ML model definitions
│   │   │   ├── disease_prediction/
│   │   │   ├── readmission/
│   │   │   ├── risk_scoring/
│   │   │   ├── document_classifier/
│   │   │   └── ner_extractor/
│   │   ├── rag/                               # RAG pipeline
│   │   │   ├── retriever.py
│   │   │   ├── embeddings.py
│   │   │   ├── prompt_templates.py
│   │   │   └── guardrails.py
│   │   ├── feature_engineering/               # Feature pipelines
│   │   ├── explainability/                    # SHAP/LIME wrappers
│   │   ├── ocr/                               # OCR pipeline
│   │   └── utils/
│   ├── models/                                # Serialized model files (.pkl, .onnx)
│   ├── data/                                  # Training data and reference datasets
│   ├── notebooks/                             # Jupyter notebooks for experimentation
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── pyproject.toml
│
├── infrastructure/                            # IaC and deployment
│   ├── docker/
│   │   ├── docker-compose.yml                 # Local development
│   │   ├── docker-compose.prod.yml            # Production
│   │   ├── Dockerfile.backend
│   │   ├── Dockerfile.frontend
│   │   └── Dockerfile.ai-services
│   ├── kubernetes/                            # K8s manifests (future)
│   │   ├── base/
│   │   └── overlays/
│   │       ├── dev/
│   │       ├── staging/
│   │       └── production/
│   ├── terraform/                             # Infrastructure as Code (optional)
│   ├── nginx/                                 # Reverse proxy config
│   │   └── nginx.conf
│   └── scripts/
│       ├── setup.sh                           # Initial setup script
│       ├── seed-db.sh                         # Database seeding
│       └── backup.sh                          # Backup script
│
├── shared/                                    # Shared types and utilities
│   ├── types/                                 # TypeScript types shared between FE/BE
│   │   ├── patient.types.ts
│   │   ├── connector.types.ts
│   │   ├── ai.types.ts
│   │   └── auth.types.ts
│   └── constants/
│       ├── fhir-resources.ts
│       ├── icd10-codes.ts
│       └── roles.ts
│
├── .github/                                   # CI/CD
│   └── workflows/
│       ├── ci.yml
│       ├── deploy-staging.yml
│       └── deploy-production.yml
│
├── .env.example
├── .gitignore
├── README.md
├── LICENSE
└── package.json                               # Root workspace package.json
```

---

## 11. Microservice vs Modular Monolith Recommendation

### Recommendation: **Modular Monolith** (with microservice migration path)

### Justification

| Factor | Microservices | Modular Monolith | Verdict |
|---|---|---|---|
| **Team Size** | Needs 3-5 devs per service | 1-3 devs can manage | ✅ Monolith (final-year project = small team) |
| **Operational Complexity** | Service mesh, distributed tracing, 10+ deployments | Single deployment, simple debugging | ✅ Monolith |
| **Development Speed** | Slow initial setup, fast later | Fast initial setup, manageable at project scale | ✅ Monolith |
| **Debugging** | Distributed debugging is painful | Stack trace works across modules | ✅ Monolith |
| **Data Consistency** | Eventual consistency, sagas, distributed transactions | ACID transactions across modules | ✅ Monolith |
| **Infrastructure Cost** | Multiple containers, orchestration, service discovery | Single process (or 2-3 at most) | ✅ Monolith |
| **Scalability** | Independent scaling per service | Scale entire app (sufficient for project scale) | Microservices (but not needed yet) |
| **Future Migration** | Already there | Module boundaries = future service boundaries | ✅ Monolith (designed for migration) |

### Architecture Decision

```
┌─────────────────────────────────────────────────────┐
│                  MODULAR MONOLITH                    │
│                                                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐            │
│  │Integration│ │Patient   │ │Security  │            │
│  │Engine    │ │Repository│ │Framework │            │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘            │
│       │             │            │                   │
│       └─────────────┼────────────┘                   │
│                     │                                │
│              Event Bus (In-Process)                  │
│                     │                                │
│       ┌─────────────┼────────────┐                   │
│  ┌────┴─────┐ ┌─────┴────┐ ┌────┴─────┐            │
│  │AI Module │ │Document  │ │Research  │            │
│  │          │ │Intel     │ │Platform  │            │
│  └──────────┘ └──────────┘ └──────────┘            │
│                                                     │
│  EXCEPTION: AI Services run as a separate           │
│  Python process (FastAPI) due to Python ML stack    │
└─────────────────────────────────────────────────────┘
```

### Why the Exception for AI Services?

The AI/ML module runs as a **separate Python service** (FastAPI) because:
1. Python is the ecosystem standard for ML (scikit-learn, PyTorch, SHAP, LangChain, Tesseract)
2. Different resource profile (GPU for inference, high memory for models)
3. Different scaling needs (can scale AI inference independently)
4. Different deployment cadence (model updates ≠ app updates)

### Module Communication Rules

| Communication Type | When to Use | Implementation |
|---|---|---|
| Direct method call | Synchronous, within same bounded context | TypeScript service injection |
| In-process event bus | Asynchronous, cross-module notifications | NestJS EventEmitter or custom event bus |
| Message queue | Async work that can be delayed or retried | RabbitMQ (for AI job queue, sync jobs) |
| HTTP API | Backend ↔ AI Services (cross-process) | REST API with internal auth token |

---

## 12. Technology Stack Recommendations

### Backend

| Component | Technology | Justification |
|---|---|---|
| **Runtime** | Node.js 20 LTS | Excellent async I/O for integration-heavy workloads |
| **Framework** | NestJS | Enterprise-grade, modular architecture, TypeScript-native, built-in support for guards, interceptors, pipes |
| **Language** | TypeScript 5.x | Type safety critical for healthcare data, great DX |
| **ORM** | TypeORM | Supports PostgreSQL, MySQL, SQL Server, Oracle (needed for DB connectors); migration support |
| **Validation** | class-validator + class-transformer | DTO validation, integrates with NestJS pipes |
| **Queue** | BullMQ (Redis-backed) | Job queues for sync jobs, retry queues, async processing |
| **WebSocket** | Socket.io (via NestJS Gateway) | Real-time notifications, live sync status |
| **API Docs** | Swagger (via @nestjs/swagger) | Auto-generated OpenAPI documentation |

### Frontend

| Component | Technology | Justification |
|---|---|---|
| **Framework** | Next.js 14+ (App Router) | SSR for SEO, RSC for performance, file-based routing |
| **Language** | TypeScript | Shared types with backend |
| **UI Library** | shadcn/ui + Radix Primitives | Accessible, customizable, beautiful components |
| **Styling** | Tailwind CSS 4 | Rapid UI development, consistent design system |
| **State** | Zustand | Lightweight, simple, performant global state |
| **Data Fetching** | TanStack Query (React Query) | Caching, background refetch, optimistic updates |
| **Charts** | Recharts or Tremor | Healthcare dashboards need excellent data visualization |
| **Forms** | React Hook Form + Zod | Performant forms with schema validation |

### AI / ML Services

| Component | Technology | Justification |
|---|---|---|
| **Framework** | FastAPI | High-performance Python API framework, async support |
| **ML Models** | scikit-learn, XGBoost, LightGBM | Tabular data prediction (disease, readmission, risk) |
| **NLP** | spaCy + scispaCy + BioBERT | Medical NER, entity extraction |
| **LLM Integration** | LangChain + Google Gemini API | RAG pipeline, patient summaries, timeline generation |
| **Explainability** | SHAP + LIME | Model explanation for clinical trust |
| **OCR** | Tesseract OCR (pytesseract) + Google Vision API (optional) | Document text extraction |
| **Embeddings** | sentence-transformers (all-MiniLM) or Google Embedding API | Vector search for RAG |
| **Vector Store** | pgvector (PostgreSQL extension) | Keeps vector search in same DB, no extra infra |
| **Model Serving** | ONNX Runtime | Optimized inference for trained models |
| **Drug Interaction** | RxNorm API + custom rules engine | FDA-standard drug normalization |

### Infrastructure

| Component | Technology | Justification |
|---|---|---|
| **Containerization** | Docker + Docker Compose | Consistent development and deployment |
| **Reverse Proxy** | Nginx | SSL termination, load balancing, static file serving |
| **CI/CD** | GitHub Actions | Integrated with Git workflow, free for open source |
| **Orchestration** | Kubernetes (future) | Production scaling when needed |
| **IaC** | Terraform (optional) | Reproducible cloud infrastructure |

---

## 13. Database Recommendations

### Database Architecture

```mermaid
graph TB
    subgraph "Primary Database: PostgreSQL 16"
        PG["PostgreSQL<br/>+ pgvector extension<br/>+ TimescaleDB extension"]
        PG_SCHEMAS["Schemas:<br/>core (patients, records)<br/>integration (connectors, sync)<br/>security (users, audit)<br/>research (datasets, consent)<br/>ai (predictions, models)"]
    end

    subgraph "Cache Layer: Redis 7"
        REDIS["Redis"]
        REDIS_USE["Uses:<br/>Session store<br/>Rate limiting counters<br/>API response cache<br/>AI prediction cache<br/>BullMQ job queues<br/>Real-time pub/sub"]
    end

    subgraph "Search: Elasticsearch 8"
        ES["Elasticsearch"]
        ES_USE["Uses:<br/>Patient search (full-text)<br/>Audit log search<br/>Medical record search<br/>Clinical term search"]
    end

    subgraph "Object Storage: MinIO (dev) / S3 (prod)"
        OBJ["Object Storage"]
        OBJ_USE["Uses:<br/>Uploaded documents (pre/post OCR)<br/>Generated datasets<br/>ML model artifacts<br/>Report exports"]
    end
```

### PostgreSQL Schema Design (Key Tables)

| Schema | Table | Purpose |
|---|---|---|
| **core** | `patients` | Master patient records (MPI) |
| **core** | `patient_identifiers` | Hospital-specific IDs per patient |
| **core** | `medical_histories` | Diagnoses, procedures, allergies |
| **core** | `appointments` | All appointments across hospitals |
| **core** | `prescriptions` | Medication records |
| **core** | `lab_reports` | Lab orders and results |
| **core** | `lab_report_items` | Individual test results within a lab report |
| **core** | `imaging_metadata` | Radiology/imaging study metadata |
| **core** | `clinical_documents` | Uploaded/imported document metadata |
| **integration** | `hospitals` | Registered hospitals |
| **integration** | `connectors` | Connector configurations |
| **integration** | `field_mappings` | Source-to-target field mappings |
| **integration** | `sync_jobs` | Sync job runs and status |
| **integration** | `sync_errors` | Failed records and error details |
| **integration** | `transformation_rules` | Data transformation configurations |
| **security** | `users` | User accounts |
| **security** | `roles` | Role definitions |
| **security** | `permissions` | Permission definitions |
| **security** | `user_roles` | User-role assignments |
| **security** | `abac_policies` | Attribute-based access policies |
| **security** | `audit_logs` | Tamper-evident audit trail |
| **security** | `mfa_settings` | User MFA configuration |
| **security** | `sessions` | Active sessions |
| **security** | `api_keys` | API key management |
| **research** | `research_requests` | Dataset access requests |
| **research** | `approvals` | Approval workflow states |
| **research** | `consent_records` | Patient consent tracking |
| **research** | `generated_datasets` | Dataset metadata and access logs |
| **ai** | `predictions` | AI prediction results |
| **ai** | `model_registry` | Registered model versions |
| **ai** | `rag_sessions` | RAG conversation history |
| **ai** | `embeddings` | Vector embeddings (pgvector) |

### Why PostgreSQL as the Single Primary Database?

1. **pgvector** eliminates the need for a separate vector database
2. **TimescaleDB** extension handles time-series lab data efficiently
3. **Schema separation** provides logical isolation without operational complexity
4. **ACID compliance** is essential for healthcare data
5. **JSON/JSONB** support handles semi-structured clinical data
6. **Row-Level Security (RLS)** can enforce ABAC at the database level
7. Single database = simpler backups, simpler transactions, simpler operations

---

## 14. External Services

| Service | Purpose | Self-Hosted Alternative |
|---|---|---|
| **Google Gemini API** | LLM for summaries, RAG, timeline, connector generator | Ollama + Llama 3 (local) |
| **Google Cloud Vision** | High-accuracy OCR (optional, Tesseract as primary) | Tesseract OCR (already included) |
| **RxNav / RxNorm API** | Drug normalization and interaction checking | Downloaded RxNorm database |
| **UMLS Terminology Service** | Medical code validation (ICD-10, SNOMED-CT, LOINC) | Downloaded UMLS subset |
| **SendGrid / Nodemailer** | Email notifications | Self-hosted SMTP |
| **Twilio** | SMS notifications (MFA, appointments) | — |
| **Google Embedding API** | Text embeddings for RAG | sentence-transformers (local) |

> [!TIP]
> For a final-year project, start with **self-hosted alternatives** to avoid API costs. Switch to cloud APIs for production or demo if budget allows.

### External Service Dependency Strategy

```
Priority 1 (Required): PostgreSQL, Redis, RabbitMQ/BullMQ — self-hosted via Docker
Priority 2 (Core AI): Gemini API OR local Ollama — choose based on budget
Priority 3 (OCR): Tesseract (free, local) — upgrade to Vision API if accuracy needed
Priority 4 (Drug Data): RxNorm download (free from NLM) — no API dependency
Priority 5 (Nice-to-have): SendGrid, Twilio — can stub for demo
```

---

## 15. API Communication Flow

### API Layer Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        PP["Patient Portal<br/>(Next.js)"]
        DP["Doctor Portal<br/>(Next.js)"]
        AP["Admin Portal<br/>(Next.js)"]
        SAP["Super Admin Portal<br/>(Next.js)"]
        EXT["External Hospital<br/>Systems"]
    end

    subgraph "Gateway Layer"
        NGINX["Nginx Reverse Proxy<br/>(TLS termination, static files)"]
        GW["API Gateway<br/>(NestJS Middleware)"]
    end

    subgraph "API Routes"
        AUTH["/api/v1/auth/*"]
        PAT["/api/v1/patients/*"]
        AI_API["/api/v1/ai/*"]
        INT["/api/v1/integration/*"]
        RES["/api/v1/research/*"]
        ADM["/api/v1/admin/*"]
        WH["/api/v1/webhooks/*"]
    end

    subgraph "Internal Services"
        BE["NestJS Backend"]
        AI_S["FastAPI AI Service"]
    end

    PP & DP & AP & SAP -->|HTTPS| NGINX
    EXT -->|HTTPS| NGINX
    NGINX -->|HTTP| GW
    GW -->|"Auth + Rate Limit + Route"| AUTH & PAT & AI_API & INT & RES & ADM & WH
    AUTH & PAT & INT & RES & ADM & WH --> BE
    AI_API -->|"Proxy"| BE -->|"Internal HTTP"| AI_S
```

### API Versioning Strategy

```
/api/v1/...    ← Current version
/api/v2/...    ← Future version (when breaking changes needed)

Versioning in URL path (not headers) for simplicity and clarity.
Deprecated versions maintained for minimum 6 months.
```

### Key API Endpoints

| Method | Endpoint | Module | Description | Auth |
|---|---|---|---|---|
| POST | `/api/v1/auth/login` | Security | User login | Public |
| POST | `/api/v1/auth/mfa/verify` | Security | MFA verification | Partial |
| POST | `/api/v1/auth/refresh` | Security | Refresh token | Refresh token |
| GET | `/api/v1/patients` | Repository | List patients (filtered) | Doctor, Admin |
| GET | `/api/v1/patients/:id` | Repository | Get patient details | Doctor, Patient (own) |
| GET | `/api/v1/patients/:id/timeline` | Repository | Get patient timeline | Doctor, Patient (own) |
| GET | `/api/v1/patients/:id/prescriptions` | Repository | Get prescriptions | Doctor, Patient (own) |
| GET | `/api/v1/patients/:id/lab-reports` | Repository | Get lab reports | Doctor, Patient (own) |
| POST | `/api/v1/ai/predict/disease` | AI | Disease risk prediction | Doctor |
| POST | `/api/v1/ai/summary` | AI | Generate patient summary | Doctor |
| POST | `/api/v1/ai/drug-interactions` | AI | Check drug interactions | Doctor |
| POST | `/api/v1/ai/assistant/chat` | AI | RAG assistant query | Doctor |
| GET | `/api/v1/ai/assistant/history/:sessionId` | AI | Chat session history | Doctor |
| POST | `/api/v1/integration/connectors` | Integration | Create connector | Super Admin |
| POST | `/api/v1/integration/sync/:connectorId/trigger` | Integration | Trigger sync | Admin |
| GET | `/api/v1/integration/sync/:connectorId/status` | Integration | Sync status | Admin |
| POST | `/api/v1/integration/ai-generate` | Integration | AI connector generation | Super Admin |
| POST | `/api/v1/documents/upload` | Doc Intelligence | Upload document for OCR | Doctor, Patient |
| POST | `/api/v1/research/requests` | Research | Submit research request | Researcher |
| PATCH | `/api/v1/research/requests/:id/approve` | Research | Approve request | Ethics, Data Steward |
| GET | `/api/v1/admin/audit-logs` | Security | Query audit logs | Super Admin |
| POST | `/api/v1/webhooks/:hospitalId` | Integration | Receive webhook from hospital | API Key |

---

## 16. Sequence Diagrams

### 16.1 User Authentication Flow

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant FE as Frontend (Next.js)
    participant GW as API Gateway
    participant AUTH as Auth Service
    participant MFA as MFA Service
    participant DB as Database
    participant AUDIT as Audit Logger

    U->>FE: Enter credentials
    FE->>GW: POST /api/v1/auth/login {email, password}
    GW->>GW: Rate limit check
    GW->>AUTH: Forward request
    AUTH->>DB: Find user by email
    DB-->>AUTH: User record
    AUTH->>AUTH: Verify password (bcrypt)

    alt Password Valid
        AUTH->>DB: Check MFA enabled for user
        alt MFA Enabled
            AUTH->>MFA: Generate TOTP challenge
            AUTH-->>FE: 200 {mfa_required: true, mfa_token: "..."}
            FE->>U: Show MFA input
            U->>FE: Enter TOTP code
            FE->>GW: POST /api/v1/auth/mfa/verify {mfa_token, code}
            GW->>MFA: Verify TOTP
            alt TOTP Valid
                MFA->>AUTH: MFA verified
                AUTH->>AUTH: Generate JWT access + refresh tokens
                AUTH->>DB: Create session record
                AUTH->>AUDIT: Log successful login
                AUTH-->>FE: 200 {access_token, refresh_token, user}
            else TOTP Invalid
                MFA->>AUDIT: Log failed MFA attempt
                MFA-->>FE: 401 {error: "Invalid MFA code"}
            end
        else MFA Not Enabled
            AUTH->>AUTH: Generate JWT access + refresh tokens
            AUTH->>DB: Create session record
            AUTH->>AUDIT: Log successful login
            AUTH-->>FE: 200 {access_token, refresh_token, user}
        end
    else Password Invalid
        AUTH->>DB: Increment failed_attempts
        AUTH->>AUDIT: Log failed login
        alt Account Locked
            AUTH-->>FE: 423 {error: "Account locked"}
        else
            AUTH-->>FE: 401 {error: "Invalid credentials"}
        end
    end
```

### 16.2 Doctor Views Patient with AI Summary

```mermaid
sequenceDiagram
    participant Dr as Doctor (Browser)
    participant FE as Frontend
    participant GW as API Gateway
    participant PE as Policy Engine
    participant PS as Patient Service
    participant AI as AI Service
    participant CACHE as Redis Cache
    participant DB as Database
    participant AUDIT as Audit Logger

    Dr->>FE: Navigate to patient profile
    FE->>GW: GET /api/v1/patients/P123 [JWT in header]
    GW->>GW: Validate JWT (not expired, valid signature)
    GW->>PE: Check authorization
    PE->>PE: RBAC: role=doctor → has patient:read
    PE->>PE: ABAC: doctor.hospital = patient.hospital? ✓
    PE-->>GW: Authorized

    par Fetch patient data
        GW->>PS: Get patient P123
        PS->>DB: Query patient + related data
        DB-->>PS: Patient record
    and Fetch AI summary
        GW->>AI: POST /ai/summary {patient_id: P123, level: "brief"}
        AI->>CACHE: Check cache for recent summary
        alt Cache Hit
            CACHE-->>AI: Cached summary
        else Cache Miss
            AI->>DB: Fetch patient clinical data
            AI->>AI: Generate summary (LLM call)
            AI->>CACHE: Store in cache (TTL: 1 hour)
        end
    end

    PS-->>GW: Patient data
    AI-->>GW: AI summary
    GW->>AUDIT: Log data access (who, what, when)
    GW-->>FE: 200 {patient, aiSummary}
    FE-->>Dr: Render patient profile with AI summary
```

### 16.3 Document Upload & OCR Processing

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant GW as API Gateway
    participant DOC as Document Intelligence
    participant OCR as OCR Engine
    participant CLS as Document Classifier
    participant EXT as Data Extractor
    participant CPR as Patient Repository
    participant NE as Notification Engine
    participant QUEUE as Job Queue

    U->>FE: Upload scanned lab report PDF
    FE->>GW: POST /api/v1/documents/upload (multipart)
    GW->>DOC: Save file + create processing job
    DOC->>QUEUE: Enqueue OCR job
    DOC-->>FE: 202 {job_id, status: "processing"}

    Note over QUEUE: Async processing begins
    QUEUE->>OCR: Process document
    OCR->>OCR: Pre-process image (deskew, denoise)
    OCR->>OCR: Extract text (Tesseract)
    OCR-->>DOC: Raw text + confidence scores

    DOC->>CLS: Classify document
    CLS->>CLS: ML classification
    CLS-->>DOC: Type: "lab_report" (confidence: 0.94)

    DOC->>EXT: Extract structured data
    EXT->>EXT: NER: medications, lab values, dates
    EXT->>EXT: Relation extraction
    EXT-->>DOC: Structured entities

    alt High Confidence (> 0.85)
        DOC->>CPR: Auto-insert extracted data
        CPR->>CPR: Upsert lab results
        DOC->>NE: Notify user: "Lab report processed automatically"
    else Low Confidence
        DOC->>DOC: Add to human review queue
        DOC->>NE: Notify user: "Lab report needs manual review"
    end

    NE->>U: Push notification
```

### 16.4 AI Connector Generator Flow

```mermaid
sequenceDiagram
    participant SA as Super Admin
    participant FE as Frontend
    participant CG as Connector Generator
    participant AI_LLM as LLM Service
    participant VDB as Vector DB
    participant UDM as Unified Data Model Schema

    SA->>FE: Upload hospital DB schema (DDL file)
    FE->>CG: POST /api/v1/integration/ai-generate {file: schema.sql}

    CG->>CG: Parse DDL → extract tables, columns, types, keys
    CG->>UDM: Load unified healthcare data model schema
    CG->>VDB: Load embeddings of UDM field descriptions

    loop For each source table/column
        CG->>AI_LLM: "Given source column 'pat_nm' (VARCHAR) in table 'tbl_patients',<br/>which unified model field does this map to?"
        CG->>VDB: Semantic similarity search (pat_nm → patient.name?)
        AI_LLM-->>CG: Suggested mapping + confidence
    end

    CG->>AI_LLM: "Generate transformation rules for:<br/>date columns (source: MM/DD/YYYY → target: ISO 8601)"
    AI_LLM-->>CG: Transformation configs

    CG->>AI_LLM: "Suggest validation rules based on data types and medical context"
    AI_LLM-->>CG: Validation rules

    CG->>CG: Compile connector configuration JSON
    CG-->>FE: Suggested connector config
    Note over FE: {field_mappings, transformations,<br/>validation_rules, connector_settings}
    FE-->>SA: Display for review and adjustment
    SA->>FE: Adjust mappings, approve
    FE->>CG: POST /api/v1/integration/connectors {config}
    CG->>CG: Save connector, test connection
    CG-->>SA: Connector created successfully
```

### 16.5 Break-Glass Emergency Access

```mermaid
sequenceDiagram
    participant Dr as Doctor (ER)
    participant FE as Frontend
    participant GW as API Gateway
    participant PE as Policy Engine
    participant BG as Break-Glass Service
    participant CPR as Patient Repository
    participant AUDIT as Audit Logger
    participant SEC as Security Team
    participant PT as Patient

    Dr->>FE: Search for patient (not in doctor's hospital)
    FE->>GW: GET /api/v1/patients/P456
    GW->>PE: Check authorization
    PE->>PE: ABAC: doctor.hospital ≠ patient.hospital → DENY
    PE-->>GW: 403 Forbidden
    GW-->>FE: 403 "Access denied: patient not in your hospital"

    Dr->>FE: Request emergency break-glass access
    FE->>Dr: Prompt for reason and acknowledgment
    Dr->>FE: Submit {reason: "ER patient, unconscious, need medication history", acknowledge: true}
    FE->>GW: POST /api/v1/auth/break-glass {patient_id: P456, reason: "..."}
    GW->>BG: Process break-glass request
    BG->>BG: Generate time-limited override token (4 hours)
    BG->>AUDIT: Log break-glass activation (HIGH PRIORITY)
    BG->>SEC: Alert security team
    BG->>PT: Queue notification to patient
    BG-->>FE: 200 {override_token, expires_at}

    FE->>GW: GET /api/v1/patients/P456 [override_token in header]
    GW->>PE: Check override token → VALID + NOT EXPIRED
    GW->>CPR: Fetch patient data
    CPR-->>GW: Patient data
    GW->>AUDIT: Log break-glass data access (every access logged)
    GW-->>FE: 200 {patient data}

    Note over BG: After 4 hours
    BG->>BG: Revoke override token
    BG->>SEC: Generate break-glass review request
```

---

## 17. Deployment Architecture

### Development Environment

```mermaid
graph TB
    subgraph "Developer Machine (Docker Compose)"
        DC["docker-compose.yml"]
        BE["Backend Container<br/>(NestJS, port 3000)"]
        FE["Frontend Container<br/>(Next.js, port 3001)"]
        AI["AI Service Container<br/>(FastAPI, port 8000)"]
        PG["PostgreSQL Container<br/>(port 5432)"]
        RD["Redis Container<br/>(port 6379)"]
        ES["Elasticsearch Container<br/>(port 9200)"]
        MN["MinIO Container<br/>(port 9000)"]
        NG["Nginx Container<br/>(port 80/443)"]

        NG --> BE & FE
        BE --> PG & RD & ES & AI
        AI --> PG & RD
    end
```

### Production Architecture (Cloud-Ready)

```mermaid
graph TB
    subgraph "CDN / Edge"
        CF["Cloudflare / Cloud CDN<br/>(DDoS, caching, WAF)"]
    end

    subgraph "Load Balancer"
        LB["Application Load Balancer<br/>(TLS termination)"]
    end

    subgraph "Application Tier"
        subgraph "Web Servers (Nginx)"
            NG1["Nginx 1"]
            NG2["Nginx 2"]
        end
        subgraph "Backend Instances"
            BE1["NestJS Instance 1"]
            BE2["NestJS Instance 2"]
        end
        subgraph "Frontend (SSR)"
            FE1["Next.js Instance 1"]
            FE2["Next.js Instance 2"]
        end
        subgraph "AI Instances"
            AI1["FastAPI Instance 1<br/>(GPU optional)"]
            AI2["FastAPI Instance 2"]
        end
    end

    subgraph "Data Tier"
        subgraph "PostgreSQL (Primary-Replica)"
            PG_P["Primary (Write)"]
            PG_R["Replica (Read)"]
        end
        RD_C["Redis Cluster"]
        ES_C["Elasticsearch Cluster"]
        S3["Object Storage (S3/MinIO)"]
    end

    subgraph "Monitoring"
        PROM["Prometheus"]
        GRAF["Grafana"]
        LOKI["Loki (Logs)"]
    end

    CF --> LB
    LB --> NG1 & NG2
    NG1 & NG2 --> BE1 & BE2 & FE1 & FE2
    BE1 & BE2 --> AI1 & AI2
    BE1 & BE2 --> PG_P & PG_R & RD_C & ES_C & S3
    AI1 & AI2 --> PG_R & RD_C
    PG_P --> PG_R
    BE1 & BE2 & AI1 & AI2 --> PROM
    PROM --> GRAF
    BE1 & BE2 & AI1 & AI2 --> LOKI
```

### Deployment Environments

| Environment | Purpose | Infrastructure |
|---|---|---|
| **Local Dev** | Development and debugging | Docker Compose on developer machine |
| **CI/Test** | Automated testing | GitHub Actions runners |
| **Staging** | Pre-production testing, demo | Single VM or small cloud instance |
| **Production** | Live system | Cloud VMs / Kubernetes cluster |

### Docker Compose Configuration (Overview)

| Service | Image | Ports | Volumes | Depends On |
|---|---|---|---|---|
| `nginx` | nginx:alpine | 80, 443 | nginx.conf, SSL certs | backend, frontend |
| `backend` | Custom (NestJS) | 3000 | — | postgres, redis, elasticsearch |
| `frontend` | Custom (Next.js) | 3001 | — | backend |
| `ai-services` | Custom (FastAPI) | 8000 | model files | postgres, redis |
| `postgres` | postgres:16 + pgvector | 5432 | data volume | — |
| `redis` | redis:7-alpine | 6379 | data volume | — |
| `elasticsearch` | elasticsearch:8 | 9200 | data volume | — |
| `minio` | minio/minio | 9000, 9001 | data volume | — |

---

## 18. Scalability Strategy

### Scaling Dimensions

```mermaid
graph TB
    subgraph "Horizontal Scaling"
        HS1["Backend: Add more NestJS instances behind load balancer"]
        HS2["AI: Add more FastAPI instances (with/without GPU)"]
        HS3["Frontend: Add more Next.js SSR instances"]
        HS4["Database: Read replicas for query distribution"]
    end

    subgraph "Vertical Scaling"
        VS1["Database: Increase CPU/RAM for PostgreSQL primary"]
        VS2["AI: Add GPU for faster model inference"]
        VS3["Redis: Increase memory for larger cache"]
    end

    subgraph "Data Scaling"
        DS1["Table partitioning: audit_logs by month, lab_reports by year"]
        DS2["Archive old data to cold storage"]
        DS3["Elasticsearch for search offloading"]
    end

    subgraph "Caching Strategy"
        CS1["Redis L1: API response cache (patient data TTL 5min)"]
        CS2["Redis L2: AI prediction cache (TTL 1hr)"]
        CS3["CDN: Static assets, frontend bundles"]
        CS4["Database query cache via materialized views"]
    end
```

### Scalability Metrics & Targets

| Metric | Initial Target | Scaled Target | Strategy |
|---|---|---|---|
| Concurrent Users | 100 | 10,000 | Horizontal scaling + caching |
| Connected Hospitals | 5 | 100+ | Connector isolation, queue-based sync |
| Patient Records | 100K | 10M+ | Table partitioning, read replicas |
| API Requests/sec | 50 | 5,000 | Load balancing, caching, rate limiting |
| AI Predictions/sec | 5 | 500 | GPU scaling, prediction caching, batching |
| Document OCR/hour | 10 | 1,000 | Worker pool scaling, async queue |
| Audit Log Events/day | 10K | 10M | TimescaleDB partitioning, archival |

### Bottleneck Mitigation

| Bottleneck | Mitigation |
|---|---|
| Database writes during sync | Batch upserts, write-ahead buffering in Redis |
| AI model inference latency | Prediction caching, ONNX optimization, async queues |
| Large file uploads (OCR) | Streaming uploads, chunked processing, queue-based |
| Audit log volume | Separate audit database, time-based partitioning |
| Patient search | Elasticsearch offloading, denormalized search index |

---

## 19. Logging Strategy

### Log Architecture

```mermaid
graph LR
    subgraph "Log Sources"
        BE["Backend (NestJS)<br/>Winston logger"]
        FE["Frontend (Next.js)<br/>Client-side error logger"]
        AI["AI Services (FastAPI)<br/>Python logging"]
        DB["Database (PostgreSQL)<br/>pg_log"]
        NG["Nginx<br/>Access + Error logs"]
    end

    subgraph "Log Collection"
        FD["Fluentd / Fluent Bit<br/>(Log aggregator)"]
    end

    subgraph "Log Storage & Analysis"
        LOKI["Grafana Loki<br/>(Log storage)"]
        GRAF["Grafana<br/>(Log visualization)"]
    end

    subgraph "Separate Audit Storage"
        AUDIT_DB["Audit Database<br/>(Append-only PostgreSQL)"]
    end

    BE & FE & AI & DB & NG --> FD
    FD --> LOKI
    LOKI --> GRAF
    BE -->|"Audit events"| AUDIT_DB
```

### Log Levels and Usage

| Level | When | Example |
|---|---|---|
| **ERROR** | Unrecoverable failures | Database connection lost, unhandled exception |
| **WARN** | Recoverable issues | Retry queue growing, validation warnings, deprecated API use |
| **INFO** | Normal operations | Sync completed, user logged in, API request served |
| **DEBUG** | Development debugging | SQL queries, transformation steps, cache hits/misses |
| **TRACE** | Deep debugging | Raw request/response payloads (never in production for PHI) |

### Structured Log Format

```json
{
  "timestamp": "2026-07-30T12:00:00.000Z",
  "level": "INFO",
  "service": "integration-engine",
  "module": "sync",
  "correlationId": "uuid-v4",
  "userId": "U123",
  "action": "sync.completed",
  "hospitalId": "H456",
  "connectorId": "C789",
  "recordsProcessed": 150,
  "recordsFailed": 2,
  "durationMs": 3420,
  "message": "Incremental sync completed for Hospital Alpha"
}
```

### Log Retention Policy

| Log Type | Hot Storage | Warm Storage | Cold/Archive |
|---|---|---|---|
| Application logs | 7 days | 30 days | 1 year |
| Audit logs | 1 year (online) | 3 years (nearline) | 7 years (archive) |
| Security logs | 30 days | 1 year | 7 years |
| AI inference logs | 7 days | 30 days | 1 year |
| Access logs (Nginx) | 7 days | 30 days | 6 months |

> [!IMPORTANT]
> **PHI in logs**: No Protected Health Information (PHI) should appear in application logs. Patient IDs are logged, but never names, SSNs, or diagnosis text. Audit logs may reference PHI access but store only record IDs, not content.

---

## 20. Monitoring Strategy

### Monitoring Stack

```mermaid
graph TB
    subgraph "Metrics Collection"
        PROM["Prometheus<br/>(Metrics scraping)"]
        NE["Node Exporter<br/>(Host metrics)"]
        PGE["PostgreSQL Exporter"]
        RE["Redis Exporter"]
    end

    subgraph "Visualization"
        GRAF["Grafana<br/>(Dashboards)"]
    end

    subgraph "Alerting"
        AM["Alertmanager<br/>(Alert routing)"]
        SLACK["Slack / Email<br/>(Notifications)"]
    end

    subgraph "Application Metrics"
        BE_M["Backend: request latency, error rate, active connections"]
        AI_M["AI: prediction latency, model accuracy, cache hit rate"]
        SYNC_M["Sync: records/sec, error rate, queue depth"]
        SEC_M["Security: failed logins, active sessions, blocked requests"]
    end

    BE_M & AI_M & SYNC_M & SEC_M --> PROM
    NE & PGE & RE --> PROM
    PROM --> GRAF
    PROM --> AM --> SLACK
```

### Key Dashboards

| Dashboard | Metrics | Purpose |
|---|---|---|
| **System Overview** | CPU, memory, disk, network across all services | Infrastructure health |
| **API Performance** | Request count, latency (p50/p95/p99), error rate by endpoint | API health |
| **Integration Status** | Sync jobs running/failed, records processed, queue depth, connector status | Integration health |
| **AI Performance** | Prediction latency, model accuracy, cache hit rate, LLM token usage | AI health |
| **Security** | Failed logins, MFA challenges, break-glass activations, anomaly alerts | Security posture |
| **Database** | Query latency, connection pool, replication lag, table sizes | Database health |
| **Patient Data Quality** | Completeness scores, validation error rates, duplicate detection rate | Data quality |

### Alert Rules

| Alert | Condition | Severity | Action |
|---|---|---|---|
| High API Error Rate | 5xx rate > 5% for 5 min | Critical | Page on-call |
| Sync Job Failure | Same connector fails 3 times consecutively | High | Notify admin |
| Database Connection Pool Exhausted | Active connections > 90% capacity | Critical | Scale or investigate |
| Redis Memory > 85% | Memory usage exceeds threshold | Warning | Review eviction policy |
| AI Model Latency | p95 > 10s for 10 min | Warning | Check model, scale AI instances |
| Break-Glass Activation | Any break-glass event | High | Notify security team immediately |
| Audit Log Chain Break | Hash chain verification fails | Critical | Investigate tampering |
| Disk Space < 10% | Any volume | Critical | Expand or archive |
| Failed Login Spike | > 50 failed logins in 5 min from same IP | High | Potential brute force — block IP |

### Health Check Endpoints

| Service | Endpoint | Checks |
|---|---|---|
| Backend | `GET /health` | Database connectivity, Redis connectivity, queue accessibility |
| Backend | `GET /health/detailed` | Per-module health (admin-only) |
| AI Services | `GET /health` | Model loaded, database accessible |
| Frontend | `GET /api/health` | Backend reachability |

---

## 21. Future Extensibility

### Extension Points Built Into the Architecture

| Extension Point | Mechanism | Example |
|---|---|---|
| **New Hospital Connector** | Connector configuration + mapping (no code change) | Add Hospital E via AI Connector Generator |
| **New Data Source Type** | Implement `ConnectorAdapter` interface | Add support for DICOM, X12 EDI |
| **New AI Model** | Register in Model Registry, expose via AI API | Add sepsis prediction model |
| **New Portal** | Add route group in Next.js, reuse existing API | Nurse Portal, Pharmacist Portal |
| **New FHIR Resource** | Add resource mapper in FHIR adapter | Support FHIR Immunization resource |
| **New Auth Provider** | Add strategy in auth module | Add SAML SSO, LDAP integration |
| **New Notification Channel** | Implement notification channel interface | Add WhatsApp, in-app push |
| **New Research Output Format** | Implement dataset formatter interface | Add JSON-LD, RDF export |

### Microservice Migration Path

When the system outgrows the modular monolith:

```mermaid
graph LR
    subgraph "Phase 1: Modular Monolith (Current)"
        MM["Single Deployment<br/>In-process event bus<br/>Shared database"]
    end

    subgraph "Phase 2: Selective Extraction"
        SER1["Integration Engine<br/>(Separate service)"]
        SER2["AI Module<br/>(Already separate)"]
        CORE["Core Monolith<br/>(Repository, Security, Portals)"]
    end

    subgraph "Phase 3: Full Microservices"
        MS1["Integration Service"]
        MS2["Patient Service"]
        MS3["AI Service"]
        MS4["Document Service"]
        MS5["Research Service"]
        MS6["Auth Service"]
        MS7["Notification Service"]
        MQ["Message Broker<br/>(RabbitMQ/Kafka)"]
    end

    MM -->|"When Integration load<br/>becomes bottleneck"| SER1
    MM -->|"Already separate"| SER2
    MM --> CORE

    SER1 & CORE -->|"When team grows to<br/>3+ feature teams"| MS1 & MS2 & MS3 & MS4 & MS5 & MS6 & MS7
    MS1 & MS2 & MS3 & MS4 & MS5 & MS6 & MS7 --- MQ
```

### Future Feature Roadmap (Post-MVP)

| Phase | Features | Effort |
|---|---|---|
| **Phase 2** | Telemedicine integration, patient mobile app, medication adherence tracking | Medium |
| **Phase 3** | IoT/wearable data ingestion, population health analytics dashboard | Large |
| **Phase 4** | Federated learning across hospitals (privacy-preserving ML), blockchain-anchored audit logs | Large |
| **Phase 5** | Multi-region deployment, multi-tenant architecture, marketplace for connectors | Very Large |

---

## Summary: Key Architecture Decisions

| Decision | Choice | Rationale |
|---|---|---|
| **Architecture Style** | Modular Monolith + separate AI service | Right-sized for final-year project; migration-ready |
| **Primary Database** | PostgreSQL (+ pgvector, TimescaleDB) | One database to rule them all; reduces operational complexity |
| **Backend Framework** | NestJS (TypeScript) | Enterprise patterns (DI, modules, guards), TypeScript safety |
| **Frontend Framework** | Next.js (App Router) | SSR, RSC, modern React, great DX |
| **AI/ML Framework** | FastAPI (Python) | Python ML ecosystem, high-performance API |
| **LLM Provider** | Google Gemini API (primary), Ollama (fallback) | Cost-effective, powerful, local fallback option |
| **Message Queue** | BullMQ (Redis-backed) | Simple, reliable, no extra infrastructure (Redis already used) |
| **Search** | Elasticsearch | Full-text search across clinical records |
| **Object Storage** | MinIO (dev) / S3 (prod) | Documents, model artifacts, datasets |
| **Monitoring** | Prometheus + Grafana + Loki | Open-source, industry standard, comprehensive |
| **Security Model** | Zero Trust with RBAC + ABAC | Healthcare compliance, fine-grained access control |
| **Integration Pattern** | Connector-driven, configuration over code | Extensible without platform changes |
| **Event Communication** | In-process event bus + BullMQ for async | Simple now, scalable later |

---

> [!CAUTION]
> This architecture document is a **blueprint**. During implementation, each module should be built incrementally. Start with the Security Framework and Patient Repository as the foundation, then add Integration Engine, then AI Module, and finally the Portals. The Research Platform and Document Intelligence can be implemented in parallel once the core is stable.

---

*Document Version: 1.0*
*Created: 2026-07-30*
*Author: System Architecture Team*
*Status: Pending Review*
