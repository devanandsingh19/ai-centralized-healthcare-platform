# AI Healthcare Platform — Enterprise Backend Architecture (Sprint 1)

Production-ready FastAPI backend architecture adhering to the approved Enterprise Healthcare Platform System Architecture & Database Blueprint.

---

## 📁 Directory Structure

```text
backend/
├── app/                        # Application Source Code
│   ├── api/                    # API Routing & Controllers
│   │   ├── v1/                 # API Version 1 Endpoints
│   │   │   └── endpoints/      # Resource Handlers (auth, health)
│   │   └── router.py           # Root API Router Configuration
│   ├── config/                 # Pydantic Application Settings
│   │   └── settings.py
│   ├── core/                   # Application Factory & Core Infrastructure
│   │   ├── application.py      # FastAPI Factory, Middlewares & Exception Handlers
│   │   └── exceptions.py       # Custom Exceptions & Uniform JSON Error Handlers
│   ├── database/               # Database Engine, Connection Pooling & Session Scope
│   │   ├── base.py             # Declarative Base & Common Mixins
│   │   ├── session.py          # Async Engine & Session Scope
│   │   └── utils.py            # Database Health Checks & Connectivity Utilities
│   ├── middleware/             # Custom FastAPI Middlewares
│   │   ├── correlation.py      # X-Correlation-ID Context Middleware
│   │   ├── logging.py          # Structured Request & Response Latency Logger
│   │   ├── rate_limit.py       # Sliding Window Rate Limiter
│   │   └── security.py         # HSTS, CSP, X-Frame-Options Security Headers
│   ├── migrations/             # Alembic Migration Environment
│   │   ├── versions/           # Migration Scripts (0001_initial_schema.py)
│   │   └── env.py              # Alembic Environment Setup
│   ├── models/                 # SQLAlchemy 2.0 ORM Entities (`security` schema)
│   │   └── security/           # User, Role, Permission, UserRole, RolePermission, RefreshToken
│   ├── repositories/           # Data Access Layer / Repository Pattern Interface
│   ├── schemas/                # Pydantic DTO Schemas for API Contracts
│   │   └── security/           # User, Role, Permission, Auth DTOs
│   ├── security/               # Authentication, Security Utilities & RBAC Engine
│   │   ├── auth.py             # Current User Resolution & HTTPBearer Integration
│   │   ├── defaults.py         # Default System Roles & Granular Permissions Map
│   │   ├── jwt.py              # JWT Sign, Verify & SHA-256 Token Hashing
│   │   ├── password.py         # Passlib Bcrypt Password Hashing & Verification
│   │   ├── rbac.py             # Permission Checker, Role Checker & Decorators
│   │   └── seed.py             # Idempotent System RBAC Database Seeder
│   ├── services/               # Core Business Logic Services
│   └── utils/                  # Shared Utility Functions
├── docs/                       # System Architecture & Database Documentation
├── scripts/                    # Management & Entrypoint Scripts
│   ├── entrypoint.sh           # Docker Container Entrypoint
│   ├── seed_rbac.py            # CLI RBAC Seeding Command (`python -m scripts.seed_rbac`)
│   └── start.sh                # Uvicorn Server Startup Script
├── tests/                      # Pytest Suite & Test Fixtures
│   ├── conftest.py             # Shared Pytest Fixtures (AsyncClient, Mock Users, Headers)
│   ├── fixtures/               # Test Data Generators (`sample_data.py`)
│   └── unit/                   # Unit & API Endpoint Test Modules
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

## 🔐 Key Features Implemented in Sprint 1

1. **Authentication Sub-system**:
   - `POST /api/v1/auth/login`: Validates credentials, issues JWT access tokens and rotated refresh tokens.
   - `POST /api/v1/auth/refresh`: Token rotation security policy (revokes existing refresh token and issues new pair).
   - `POST /api/v1/auth/logout`: Revokes refresh token in database to terminate sessions.
   - `GET /api/v1/auth/me`: Returns user profile, assigned roles, and granted permissions.

2. **Role-Based Access Control (RBAC)**:
   - 8 System Default Roles (`super_admin`, `hospital_admin`, `doctor`, `nurse`, `lab_technician`, `pharmacist`, `patient`, `researcher`) and 30+ granular permissions.
   - Authorization dependency classes (`RequirePermission`, `RequireRole`, `RequireAnyRole`) and `@require_permission` function decorators.
   - Automated seeder command: `python -m scripts.seed_rbac`.

3. **Security Infrastructure**:
   - `SecurityHeadersMiddleware`: HSTS, `nosniff`, `DENY` frame options, XSS protection, and strict referrer policy.
   - `CorrelationIdMiddleware`: Injects unique `X-Correlation-ID` across request lifetime and response headers.
   - `RateLimitMiddleware`: In-memory sliding window rate limiter tracking client IP requests.
   - Global JSON Exception Handlers: Standardized error format for all application, validation, database, and system errors.

4. **Database & Alembic Infrastructure**:
   - SQLAlchemy 2.0 async engine with connection pooling and health checks.
   - Base model with UUID v4 primary keys, soft deletes (`is_deleted`), timestamps, and audit columns.
   - Alembic initial revision `0001_initial_schema.py`.

5. **Docker & Container Security**:
   - Non-root `appuser` container isolation.
   - Multi-container orchestration (`docker-compose.yml`) linking FastAPI backend, PostgreSQL 16 (`pgvector`), and Redis 7.

---

## 🚀 Getting Started

### 1. Local Environment Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Running via Docker Compose (Recommended)

```bash
# Copy environment template
cp .env.example .env

# Build and start services in background
docker compose up -d --build

# View container logs
docker compose logs -f api

# Seed default RBAC roles and permissions inside container
docker compose exec api python -m scripts.seed_rbac
```

### 3. Running Locally (Development Mode)

```bash
# Start backend server with auto-reload
python main.py

# Or using uvicorn directly:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Database Migrations & Seeding Commands

```bash
# Generate Alembic migration
alembic revision --autogenerate -m "Add new tables"

# Apply Alembic migrations
alembic upgrade head

# Seed default RBAC roles and permissions
python -m scripts.seed_rbac
```

---

## 🧪 Testing & Code Quality Assurance

```bash
# Run full Pytest suite (38/38 unit tests)
python -m pytest

# Run Ruff linter (0 errors)
python -m ruff check .

# Run Black code formatter check
python -m black --check .
```

---

## 📑 Interactive API Documentation

Once running, access interactive OpenAPI documentation:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Liveness Probe**: [http://localhost:8000/health](http://localhost:8000/health)
- **Readiness Probe**: [http://localhost:8000/health/details](http://localhost:8000/health/details)
