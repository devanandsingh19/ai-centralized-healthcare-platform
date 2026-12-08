# AI-Powered Centralized Healthcare Platform with Hospital Integration Engine

[![Backend CI](https://github.com/devanandsingh19/ai-centralized-healthcare-platform/actions/workflows/backend.yml/badge.svg)](https://github.com/devanandsingh19/ai-centralized-healthcare-platform/actions/workflows/backend.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?style=flat&logo=python&logoColor=white)](https://www.python.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16--pgvector-4169E1.svg?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-7.0+-DC382D.svg?style=flat&logo=redis&logoColor=white)](https://redis.io)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg?style=flat&logo=docker&logoColor=white)](https://www.docker.com)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

An enterprise-grade, multi-hospital AI-powered centralized healthcare platform. Connects disparate hospital HIS/EMR systems, standardizes clinical records into a single canonical Master Patient Index (MPI), enforces zero-trust Role-Based Access Control (RBAC), and delivers real-time AI predictive insights for healthcare professionals.

---

## 📋 Table of Contents

- [Project Overview & Objectives](#-project-overview--objectives)
- [System Architecture](#-system-architecture)
- [Technology Stack](#-technology-stack)
- [Folder Structure](#-folder-structure)
- [Environment Variables](#-environment-variables)
- [Local Development Setup](#-local-development-setup)
- [Docker Setup & Orchestration](#-docker-setup--orchestration)
- [Database Migrations & RBAC Seeding](#-database-migrations--rbac-seeding)
- [Testing & Quality Assurance](#-testing--quality-assurance)
- [Interactive API Documentation](#-interactive-api-documentation)
- [Sprint Roadmap & Future Features](#-sprint-roadmap--future-features)
- [Contributors & License](#-contributors--license)

---

## 🎯 Project Overview & Objectives

Healthcare data across hospitals, clinics, diagnostic labs, and pharmacies remains fragmented in isolated Electronic Health Record (EHR) and Hospital Information Systems (HIS). This platform acts as a unified integration hub and clinical intelligence center with the following core objectives:

1. **Connector-Driven Hospital Integration Engine**: Seamlessly ingest, map, and synchronize data from external hospital REST APIs, HL7 v2, FHIR R4, and direct database adapters without modifying hospital infrastructure.
2. **Master Patient Index (MPI)**: Aggregate patient records across multiple hospitals into a single canonical patient timeline while maintaining hospital-specific identifiers (MRNs).
3. **Enterprise Zero-Trust RBAC**: Enforce granular role and permission controls (`super_admin`, `hospital_admin`, `doctor`, `nurse`, `lab_technician`, `pharmacist`, `patient`, `researcher`) across 30+ action-resource pairs.
4. **AI-Powered Clinical Assistance**: Run risk stratification models, predictive diagnoses, treatment recommendations, and RAG-based document insights with strict data privacy and consent guards.
5. **High-Performance & Compliance**: Built for HIPAA/GDPR alignment with immutability for clinical records, soft deletes, tamper-evident audit logs, and HSTS/CSP security headers.

---

## 🏗️ System Architecture

The platform follows a **Modular Monolith** architecture organized around bounded context PostgreSQL schemas:

```text
PostgreSQL 16 Engine
├── core          — Unified healthcare model (Patients, Doctors, Encounters, Diagnoses, Prescriptions)
├── integration   — Hospital registry, Connectors, Field Mappings, Sync Jobs, Error Queue
├── ai            — Predictive models, AI inferences, RAG vector embeddings, Explainability
├── document      — OCR extraction, Clinical note processing, Document categorization
├── research      — Anonymized clinical datasets, Patient consent, Ethics board approvals
├── security      — Identity (Users), Roles, Permissions, UserRoles, RolePermissions, RefreshTokens
└── system        — Platform configuration, Audit logs, Geography metadata, File storage
```

### High-Level Request Pipeline

```text
[ Hospital Systems / Clients ]
               │
               ▼
[ Nginx / Traefik Reverse Proxy ]
               │
               ▼
[ FastAPI App (Correlation ID | Rate Limiter | Security Headers) ]
               │
       ┌───────┴───────────────┐
       ▼                       ▼
[ OAuth2 / JWT Auth ]   [ RBAC Permission Guard ]
       │                       │
       └───────┬───────────────┘
               ▼
[ SQLAlchemy 2.0 Async Engine (Connection Pool: 20) ]
       │                       │
       ▼                       ▼
[ PostgreSQL 16 (pgvector) ] [ Redis 7 (Rate Limit & Cache) ]
```

---

## 🛠️ Technology Stack

| Category | Technology | Description |
| :--- | :--- | :--- |
| **Framework** | [FastAPI](https://fastapi.tiangolo.com/) (v0.115+) | High-performance asynchronous Python web framework |
| **Runtime** | Python 3.11+ | Asynchronous I/O with `asyncio` and `uvicorn` |
| **Database** | PostgreSQL 16 | Relational store with `pgvector`, `uuid-ossp`, `citext` extensions |
| **ORM** | SQLAlchemy 2.0 | Asynchronous ORM with strict typing and connection pooling |
| **Migrations** | Alembic (v1.13+) | Database revision control and migration pipeline |
| **Caching/Rate Limit** | Redis 7.0 | In-memory cache & sliding window rate limiter |
| **Security** | PyJWT & Passlib (Bcrypt) | JWT token authentication and passlib password hashing |
| **Code Quality** | Ruff, Black, isort | Automated linting, PEP 8 formatting, and import sorting |
| **Testing** | Pytest & pytest-asyncio | Asynchronous unit and integration test suite |
| **Containerization** | Docker & Docker Compose | Multi-stage production container build with non-root isolation |

---

## 📁 Folder Structure

```text
ai-centralized-healthcare-platform/
├── .github/
│   └── workflows/
│       └── backend.yml         # GitHub Actions CI/CD pipeline
├── backend/
│   ├── app/
│   │   ├── api/                # API controllers and versioned routes
│   │   │   ├── v1/endpoints/   # Resource handlers (auth, health, rbac)
│   │   │   └── router.py       # Root API router
│   │   ├── config/             # Pydantic Settings environment configuration
│   │   ├── core/               # Application factory, middlewares & exceptions
│   │   ├── database/           # Async engine, connection pooling & base model
│   │   ├── middleware/         # Security headers, correlation ID, rate limit, logging
│   │   ├── migrations/         # Alembic migration scripts and env.py
│   │   ├── models/             # SQLAlchemy 2.0 ORM domain entities
│   │   │   └── security/       # User, Role, Permission, UserRole, RefreshToken
│   │   ├── schemas/            # Pydantic DTO request/response contracts
│   │   ├── security/           # JWT, Bcrypt, RBAC guards, seeder script
│   │   ├── services/           # Business logic layer
│   │   └── utils/              # System utilities and health pingers
│   ├── docs/                   # Developer & architecture documentation
│   ├── scripts/                # Utility scripts (seed_rbac.py, entrypoint.sh)
│   ├── tests/                  # Pytest unit & endpoint test suite
│   ├── Dockerfile              # Multi-stage container build (non-root `appuser`)
│   ├── docker-compose.yml      # Local development container stack
│   ├── pyproject.toml          # Ruff, Black, isort, Pytest configuration
│   ├── requirements.txt        # Production & dev python dependencies
│   └── main.py                 # FastAPI application entrypoint
├── docs/                       # Project architecture documentation
│   ├── api/                    # API specifications & contracts
│   ├── architecture/           # System & Database Architecture specs
│   ├── deployment/             # Deployment & Docker operational guides
│   └── sprint-plan/            # Sprint roadmaps & completion reports
├── docker-compose.yml          # Top-level Docker Compose specification
├── LICENSE                     # MIT License
└── README.md                   # Project documentation
```

---

## 🔑 Environment Variables

Copy `.env.example` to `.env` in the `backend/` directory:

```bash
cp backend/.env.example backend/.env
```

Key environment configuration variables:

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `APP_ENV` | `development` | Environment mode (`development`, `testing`, `production`) |
| `DEBUG` | `True` | Enables detailed debug logs and interactive docs |
| `HOST` | `0.0.0.0` | Server host binding |
| `PORT` | `8000` | Server listening port |
| `POSTGRES_USER` | `postgres` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `postgres` | PostgreSQL password |
| `POSTGRES_DB` | `healthcare_db` | Main database name |
| `POSTGRES_HOST` | `postgres` | Database host (`localhost` for local, `postgres` for Docker) |
| `POSTGRES_PORT` | `5432` | Database port |
| `REDIS_HOST` | `redis` | Redis server host (`localhost` for local, `redis` for Docker) |
| `REDIS_PORT` | `6379` | Redis server port |
| `JWT_SECRET_KEY` | *(change in prod)* | Min 32-byte secret key for signing JWT tokens |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access token lifespan in minutes |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifespan in days |

---

## 🚀 Local Development Setup

### Prerequisites

- **Python 3.11+** installed
- **PostgreSQL 16** (or Docker container running PostgreSQL)
- **Redis 7** (optional for local standalone, included in Docker)

### Step-by-Step Instructions

1. **Clone Repository & Navigate to Backend**:
   ```bash
   git clone https://github.com/devanandsingh19/ai-centralized-healthcare-platform.git
   cd ai-centralized-healthcare-platform/backend
   ```

2. **Create & Activate Virtual Environment**:
   ```bash
   # Windows (PowerShell)
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1

   # Linux / macOS
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Database Migrations & Seeding**:
   ```bash
   alembic upgrade head
   python scripts/seed_db.py
   ```

5. **Run Application**:
   ```bash
   # Development mode (Uvicorn with reload)
   uvicorn main:app --reload --host 0.0.0.0 --port 8000

   # Production mode (Gunicorn multi-worker)
   gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   ```

---

## 🐳 Docker Setup & Orchestration

Run the complete multi-container stack (FastAPI Backend + PostgreSQL 16 `pgvector` + Redis 7) using Docker Compose from the root or `backend/` directory:

```bash
# Build and start containers in detached mode
docker compose up -d --build

# Inspect status and container healthchecks
docker compose ps

# View real-time container logs
docker compose logs -f api

# Execute database migrations inside running container
docker compose exec api alembic upgrade head

# Seed default RBAC, organization, and super admin inside container
docker compose exec api python scripts/seed_db.py

# Run test suite inside container
docker compose exec api pytest --tb=short -v

# Stop and clean up containers and networks
docker compose down
```

---

## 🗄️ Database Migrations & RBAC Seeding

Alembic handles database migrations. Run migrations locally or inside the Docker container:

```bash
# Apply migrations to update database schema to latest revision
alembic upgrade head

# Rollback last applied migration (if needed)
alembic downgrade -1

# Generate a new migration revision after model changes
alembic revision --autogenerate -m "Description of changes"

# Seed default system roles (super_admin, doctor, etc.) and granular permissions
python -m scripts.seed_rbac
```

---

## 🧪 Testing & Quality Assurance

The backend repository includes unit tests covering authentication, database connectivity, health probes, security models, RBAC, organization identity, profile management, database connectors, file connectors, REST connectors, transformation engine, validation engine, synchronization engine, and integration REST APIs.

```bash
# Run full Pytest test suite (393/393 passing)
python -m pytest

# Run Pytest with detailed verbosity
python -m pytest -v

# Run Ruff linter check (0 lint errors)
python -m ruff check .

# Check Black code formatting
python -m black --check .
```

---

## 📑 Interactive API Documentation

When the FastAPI server is running, interactive OpenAPI documentation is automatically served:

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Liveness Probe**: [http://localhost:8000/health](http://localhost:8000/health)
- **Readiness Probe**: [http://localhost:8000/health/details](http://localhost:8000/health/details)

---

## 🗺️ Sprint Roadmap & Completed Modules

```text
[Sprint 1] ──► [Sprint 2] ──► [Sprint 3] ──► [Sprint 4] ──► [Sprint 5] ──► [Sprint 6]
 Foundation     Org/Identity    Integration      MPI/Core       AI Engine     Clinical &
 (COMPLETE)     (COMPLETE)      (COMPLETE)      (COMPLETE)     (COMPLETE)    Diagnostics
                                                                             (COMPLETE)
```

- **Sprint 1 (COMPLETED)**: Project skeleton, FastAPI app initialization, PostgreSQL 16 engine, Alembic migrations, Auth models & schemas, RBAC engine, JWT authentication, security middlewares, Docker orchestration, and Pytest suite.
- **Sprint 2 (COMPLETED)**: Organization & Identity domain models (`Organization`, `Department`, `OrganizationSettings`, `UserProfile`, `UserPreferences`), hospital onboarding management, profile API, account management, and database seed scripts.
- **Sprint 3 (COMPLETED)**: Hospital Integration Engine & Framework (Database Connectors, File Connectors, REST API Connector, Data Transformation Engine, Validation Engine, Sync Engine, Integration REST APIs).
- **Sprint 4 (COMPLETED)**: Master Patient Index (MPI), patient clinical timeline (`Encounter`, `Diagnosis`, `Prescription`, `LabOrder`), and FHIR R4 mapping.
- **Sprint 5 (COMPLETED)**: AI Predictive Intelligence & Clinical Decision Support:
  - **Implemented Tabular Disease Prediction (4 Models)**:
    - *Diabetes Mellitus*: Pima Indians Dataset (Random Forest + TreeSHAP)
    - *Heart Disease*: UCI Heart Disease Dataset (Gradient Boosting + TreeSHAP)
    - *Chronic Kidney Disease*: UCI CKD Dataset (Random Forest + TreeSHAP)
    - *Liver Disease*: Indian Liver Patient Dataset (Random Forest + TreeSHAP)
  - **Implemented Medical Imaging**:
    - *Chest X-ray Pneumonia Detection*: Authentic PyTorch CNN trained on RSNA Pneumonia Detection Challenge dataset (`dataset/raw/imaging/RSNA/`) with layer-4 Grad-CAM activation mapping.
  - **Future Work (Not Implemented)**:
    - Brain MRI analysis & tumor detection, Retinal imaging, Dermatological skin lesion screening, Standalone hypertension & sepsis models.
- **Sprint 6 (COMPLETED)**: Clinical Diagnostics, Pharmacy, Medical Documents & Extended Timeline Integration:
  - **Laboratory Module**: Facilities, Accreditation metadata, Department taxonomy, Test catalog (LOINC Coded), Orders, Results, Result items, Critical value alert logs (`/api/v1/laboratory/*`).
  - **Pharmacy & Medication Module**: Formulary catalog, Controlled substance schedules (Schedules II-V), Inventory references, Prescriptions / Medication Dispenses (Pending, Dispensed, Cancelled), Status transition history, Medication Administration Records (MAR) (`/api/v1/pharmacy/*`).
  - **Medical Document Management**: Document categories (Discharge Summary, Referral Letter, Prescription Documents, Lab Reports, Scanned Reports), Document metadata & file references (PDF, Images, Word, Scanned Reports), Version history, Access audit logs, Sharing permissions (`/api/v1/documents/*`).
  - **Medical Imaging Metadata**: Imaging studies (X-Ray, CT, MRI, Ultrasound, PET, ECG), Series, SOP Instance file references, Diagnostic Radiology text reports (`/api/v1/imaging/*`).
  - **Extended Patient Timeline Integration**: Unified chronological timeline aggregating all clinical events with multi-criteria filtering by Date Range, Hospital, Doctor, and Category (`/api/v1/patients/{patient_id}/timeline`).

---

## 🔬 AI Clinical Scope: Implemented vs Future Work

| Modality / Target | Status | Algorithm Architecture | Training Dataset | Explainability |
| :--- | :--- | :--- | :--- | :--- |
| **Diabetes Prediction** | **IMPLEMENTED** | Random Forest Classifier | Pima Indians Diabetes | TreeSHAP |
| **Heart Disease Prediction** | **IMPLEMENTED** | Gradient Boosting Classifier | UCI Heart Disease | TreeSHAP |
| **Kidney Disease (CKD)** | **IMPLEMENTED** | Random Forest Classifier | UCI Chronic Kidney Disease | TreeSHAP |
| **Liver Disease** | **IMPLEMENTED** | Random Forest Classifier | Indian Liver Patient Dataset | TreeSHAP |
| **Chest X-Ray Pneumonia** | **IMPLEMENTED** | Deep CNN (`MedicalVisionCNN`) | RSNA Pneumonia Detection Challenge | Grad-CAM Heatmap |
| **Brain MRI / Tumor** | *Future Work* | Planned 3D U-Net / Segmentation | BraTS (Roadmap Only) | *Not Implemented* |
| **Retinal Fundus Imaging** | *Future Work* | Planned ResNet / Vision | EyePACS / MESSIDOR (Roadmap Only) | *Not Implemented* |
| **Skin Lesion Screening** | *Future Work* | Planned EfficientNet | ISIC Archive (Roadmap Only) | *Not Implemented* |
| **Hypertension (Standalone)** | *Future Work* | Evaluated as risk biomarker in CKD | Non-standalone | *Not Implemented* |
| **Sepsis Prediction** | *Future Work* | Planned temporal LSTM / Transformer | PhysioNet Challenge (Roadmap Only) | *Not Implemented* |

---

## 🤝 Contributors & License

- **Lead Architect & Developer**: Dev Anand ([@devanandsingh19](https://github.com/devanandsingh19))
- **License**: Released under the [MIT License](LICENSE).