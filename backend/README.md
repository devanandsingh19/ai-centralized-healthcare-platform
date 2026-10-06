# AI Healthcare Platform — Enterprise Backend Architecture (Sprint 4)

Production-ready FastAPI backend architecture adhering to the approved Enterprise Healthcare Platform System Architecture & Database Blueprint.

---

## 📁 Directory Structure

```text
backend/
├── app/                        # Application Source Code
│   ├── api/                    # API Routing & Controllers
│   │   ├── v1/                 # API Version 1 Endpoints
│   │   │   └── endpoints/      # Handlers (auth, users, profile, organizations, departments, patients, mpi, timeline, integration, health)
│   │   └── router.py           # Root API Router Configuration
│   ├── config/                 # Pydantic Application Settings
│   │   └── settings.py
│   ├── core/                   # Application Factory & Core Infrastructure
│   │   ├── application.py      # FastAPI Factory, Middlewares & Exception Handlers
│   │   └── exceptions.py       # Custom Exceptions & Uniform JSON Error Handlers
│   ├── database/               # Database Engine, Session Scope & Seeding
│   │   ├── base.py             # Declarative Base & Common Mixins
│   │   ├── seed.py             # Centralized Idempotent Database Seeder
│   │   ├── session.py          # Async Engine & Session Scope
│   │   └── utils.py            # Database Health Checks & Connectivity Utilities
│   ├── middleware/             # Custom FastAPI Middlewares
│   │   ├── correlation.py      # X-Correlation-ID Context Middleware
│   │   ├── logging.py          # Structured Request & Response Latency Logger
│   │   ├── rate_limit.py       # Sliding Window Rate Limiter
│   │   └── security.py         # HSTS, CSP, X-Frame-Options Security Headers
│   ├── migrations/             # Alembic Migration Environment
│   │   ├── versions/           # Migration Scripts (0001 through 0010_enterprise_patient_search_indexes.py)
│   │   └── env.py              # Alembic Environment Setup
│   ├── models/                 # SQLAlchemy 2.0 ORM Entities (`core`, `security` & `integration` schemas)
│   │   ├── core/               # MasterPatientIndex, Patient, PatientSupportInfo, PatientMergeHistory
│   │   ├── integration/        # Organization (Hospital), Department, Connectors, SyncJobs
│   │   └── security/           # User, Role, Permission, UserRole, RolePermission, UserProfile, AuditLog
│   ├── repositories/           # Data Access Layer / Repository Pattern Interface
│   ├── schemas/                # Pydantic DTO Schemas for API Contracts
│   │   ├── core/               # Patient, MPI, Search, Matching, Support Info DTOs
│   │   ├── integration/        # Organization & Department DTOs
│   │   └── security/           # User, Role, Permission, Auth, Profile DTOs
│   ├── security/               # Authentication, Security Utilities & RBAC Engine
│   │   ├── auth.py             # Current User Resolution & HTTPBearer Integration
│   │   ├── defaults.py         # Default System Roles & Granular Permissions Map
│   │   ├── jwt.py              # JWT Sign, Verify & SHA-256 Token Hashing
│   │   ├── password.py         # Bcrypt Hashing, Complexity Scoring & Password History Policy
│   │   ├── rbac.py             # Permission Checker, Role Checker & Decorators
│   │   └── seed.py             # RBAC Default Seeding Routine
│   ├── services/               # Core Business Services
│   │   ├── mpi/                # PatientMatchingService (Deterministic, Probabilistic, Fellegi-Sunter)
│   │   ├── timeline/           # TimelineService & Clinical Provider Framework
│   │   ├── audit.py            # Centralized Audit Logging Service (`log_audit_event`)
│   │   ├── patient_search_service.py # Enterprise Patient Search Service
│   │   └── email.py            # Email Provider Service
│   └── utils/                  # Shared Utility Functions
├── docs/                       # System Architecture & Database Documentation
├── scripts/                    # Management & Entrypoint Scripts
│   ├── entrypoint.sh           # Docker Container Entrypoint
│   ├── seed_db.py              # Comprehensive Database Seeding CLI Command
│   ├── seed_rbac.py            # RBAC-only Seeding CLI Command
│   └── start.sh                # Uvicorn Server Startup Script
├── tests/                      # Pytest Suite & Test Fixtures
│   ├── conftest.py             # Shared Pytest Fixtures (AsyncClient, Mock Users, Headers)
│   ├── fixtures/               # Test Data Generators (`sample_data.py`)
│   └── unit/                   # Unit & API Endpoint Test Modules (33 test modules)
├── .dockerignore               # Docker Context Exclusion Rules
├── .env.example                # Environment Variable Template
├── Dockerfile                  # Multi-stage Docker Container Image (Non-root user)
├── docker-compose.yml          # Container Orchestration (API, PostgreSQL, Redis)
├── alembic.ini                 # Alembic Configuration Settings
├── main.py                     # ASGI Application Entrypoint
├── pyproject.toml              # Project Tooling Config (Ruff, Black, isort, Pytest)
└── README.md                   # System Documentation
```

---

## 🔐 Key Features Implemented (Sprint 1 through Sprint 4)

### 1. Master Patient Index (MPI) & Patient Management (Sprint 4):
- **Canonical Enterprise Patient Identification (EUPID)**: Automatic assignment of `EUP-XXXXXX` enterprise identifier linking multi-hospital patient records.
- **Patient Management CRUD**:
  - `POST /api/v1/patients`: Create patient profile with automatic canonical MPI linkage.
  - `GET /api/v1/patients`: Paginated list of patients with hospital, demographic, soft-delete, and multi-column sorting.
  - `GET /api/v1/patients/{id}`: Detailed profile with eager-loaded nested relationships (MPI, identifiers, emergency contacts, insurance policies).
  - `PUT /api/v1/patients/{id}`: Update patient demographic profile with audit log tracking.
  - `DELETE /api/v1/patients/{id}`: Soft-delete patient record (`is_deleted=True`).
- **Enterprise Patient Search Service**:
  - `POST & GET /api/v1/patients/search`: Advanced multi-attribute search querying across EUPID, Hospital MRN, Names, Phone, Email, DOB (exact & range), SSN, Gender, Blood Group.
  - Trigram string similarity and Soundex phonetic matching for misspelled name resolution.
  - Performance-indexed database execution.
- **Patient Matching Engine & Merge/Unmerge**:
  - `POST /api/v1/patients/merge`: Merges duplicate source patient profile into target canonical profile with `PatientMergeHistory` audit snapshot and child record re-linking.
  - Deterministic matching (SSN, Hospital MRN) and Probabilistic matching (Jaro-Winkler, Levenshtein, Fellegi-Sunter log-likelihood weighting).
- **Patient Sub-Resource Endpoints**:
  - **Identifiers**: `POST`, `GET`, `DELETE` `/api/v1/patients/{id}/identifiers`.
  - **Emergency Contacts**: `POST`, `GET`, `PUT`, `DELETE` `/api/v1/patients/{id}/emergency-contacts`.
  - **Insurance Policies**: `POST`, `GET`, `PUT`, `DELETE` `/api/v1/patients/{id}/insurance`.
- **Patient Clinical & Administrative Timeline**:
  - `GET /api/v1/timeline/{patient_id}`: Chronological event aggregation across clinical encounters, lab results, prescriptions, and vitals.

### 2. Integration Engine Framework (Sprint 3):
- Multi-hospital integration connectors (Database Connector, REST API Connector, File/FTP Connector).
- Transformation & Sync Engine with job tracking.

### 3. Identity, RBAC & Organization Management (Sprint 1 & Sprint 2):
- Granular Role-Based Access Control (`patient:read`, `patient:write`, `patient:delete`, `patient:merge`, `patient:export`).
- Security infrastructure with JWT rotation, rate limiting, and correlation tracking.

### 4. Intelligent Medical Document Pipeline & OCR (Sprint 5 & Sprint 6):
- Dual OCR Engine (Tesseract & EasyOCR) with asynchronous job processing.
- Medical Document Type Classification (Prescription, Lab Report, Discharge Summary, etc.).
- Clinical Named Entity Recognition (NER) & Structured Extraction.
- AI-Assisted Clinical Anomaly Validation (5 categories) with human-in-the-loop review.

### 5. Production Security Hardening (Sprint 8):
- AES-256-GCM Field-Level Encryption for sensitive PHI (SSN, national IDs).
- Complete Accounting of Disclosures audit trail (`/api/v1/audit/*`).
- Tiered sliding-window rate limiting protecting auth and search endpoints.
- Strict HTTP response security headers (HSTS, CSP, Frame Options, X-Content-Type).

### 6. Clinical AI Diagnostics & Computer Vision (Sprint 8 Final):
- Four calibrated chronic disease models (Diabetes, Heart Disease, Liver Disease, Kidney Disease/CKD).
- Standardized API endpoints (`POST /predict/{disease}` and `POST /predict/image`).
- Additive **SHAP** feature attribution explaining tabular predictions.
- **Grad-CAM** visual saliency maps and lung-field localization overlays for Chest Radiographs.
- Lightweight execution with sub-millisecond tabular inference and sub-35ms CPU image inference.

---

## 📖 Comprehensive Backend Documentation

Detailed system documentation is available at [docs/BACKEND_DOCUMENTATION.md](../docs/BACKEND_DOCUMENTATION.md), covering:
- Full catalogue of **233 REST API endpoints** across 30 functional domains.
- System architecture and database schema relationships.
- Deep-dive into AI models, datasets, mathematical formulas, and prediction logic.
- Security and HIPAA data privacy technical specifications.
- Complete local and Docker container deployment guide.

---

## 🛠️ Verification & Execution Commands

### 1. Local Execution (Direct Host)

```bash
# 1. Activate virtual environment
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# 2. Install dependencies (including Gunicorn, Uvicorn, Pillow)
pip install -r requirements.txt

# 3. Environment configuration
cp .env.example .env

# 4. Apply database migrations & seed defaults
alembic upgrade head
python scripts/seed_db.py

# 5. Run development server (Uvicorn with auto-reload)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 6. Run production server
# Option A: Gunicorn with UvicornWorker (Multi-process production)
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Option B: High-performance Uvicorn production
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 2. Docker & Docker Compose Execution

```bash
# 1. Build and run multi-container stack (API + PostgreSQL 16 + Redis 7)
docker compose up --build -d

# 2. Check health status of all running containers
docker compose ps

# 3. Inspect real-time backend logs
docker compose logs -f api

# 4. Execute database migrations inside running container
docker compose exec api alembic upgrade head

# 5. Seed default RBAC and system data inside container
docker compose exec api python scripts/seed_db.py

# 6. Run automated test suite inside container
docker compose exec api pytest --tb=short -v

# 7. Stop and clean up containers and networks
docker compose down
```

### 3. Automated Pytest Verification Suite

```bash
# Run complete test suite (38 tests)
pytest tests/unit/test_clinical_predictions.py tests/unit/test_database_operations.py tests/unit/test_security_auth_validation.py tests/integration/test_clinical_workflow.py -v
```

### 4. Live Presentation & Demo Execution (Zero Dependencies)

```bash
# Execute standalone 4-stage clinical demo (Patient -> OCR -> AI Prediction -> Timeline)
python scripts/demo_presentation.py --output-dir ../docs/demo_outputs
```
Detailed presentation guide and sample outputs available at [docs/DEMO_PRESENTATION_WALKTHROUGH.md](../docs/DEMO_PRESENTATION_WALKTHROUGH.md).



