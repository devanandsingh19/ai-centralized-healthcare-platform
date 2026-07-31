# AI Healthcare Platform — Enterprise Backend Architecture (Sprint 2)

Production-ready FastAPI backend architecture adhering to the approved Enterprise Healthcare Platform System Architecture & Database Blueprint.

---

## 📁 Directory Structure

```text
backend/
├── app/                        # Application Source Code
│   ├── api/                    # API Routing & Controllers
│   │   ├── v1/                 # API Version 1 Endpoints
│   │   │   └── endpoints/      # Handlers (auth, users, profile, organizations, departments, health)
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
│   │   ├── versions/           # Migration Scripts (0001 through 0005_audit_logging.py)
│   │   └── env.py              # Alembic Environment Setup
│   ├── models/                 # SQLAlchemy 2.0 ORM Entities (`security` & `integration` schemas)
│   │   ├── integration/        # Organization (Hospital), Department, OrganizationSettings
│   │   └── security/           # User, Role, Permission, UserRole, RolePermission, UserProfile, RefreshToken, PasswordHistory, AuditLog
│   ├── repositories/           # Data Access Layer / Repository Pattern Interface
│   ├── schemas/                # Pydantic DTO Schemas for API Contracts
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
│   │   ├── audit.py            # Centralized Audit Logging Service (`log_audit_event`)
│   │   └── email.py            # Email Provider Service (Console & SMTP interface)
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
│   └── unit/                   # Unit & API Endpoint Test Modules (16 test modules)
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

## 🔐 Key Features Implemented (Sprint 1 & Sprint 2)

1. **Authentication & Account Management**:
   - `POST /api/v1/auth/login`: Credential validation with account lockout policy after 5 failed login attempts (15-min lockout).
   - `POST /api/v1/auth/refresh`: Token rotation security policy.
   - `POST /api/v1/auth/logout`: Revokes refresh token to invalidate active session.
   - `GET /api/v1/auth/me`: Profile, role hierarchy, and granted permission list.
   - `POST /api/v1/auth/forgot-password`: Generates secure password reset token and dispatches email.
   - `POST /api/v1/auth/reset-password`: Resets password with complexity score check and 5-password history reuse policy.
   - `POST /api/v1/auth/change-password`: Password change for authenticated users.
   - `POST /api/v1/auth/verify-email`: Verifies account email token.

2. **User Management CRUD**:
   - `POST /api/v1/users`: Creates user account with initial roles and hospital linkage.
   - `GET /api/v1/users`: Paginated user list with role, status, and hospital filtering.
   - `GET /api/v1/users/search`: User search by first name, last name, or email.
   - `GET /api/v1/users/{user_id}`: Retrieves complete user profile.
   - `PUT /api/v1/users/{user_id}`: Updates user details.
   - `DELETE /api/v1/users/{user_id}`: Soft deletes user.
   - `POST/DELETE /api/v1/users/{user_id}/roles`: Assigns and revokes user roles.
   - `POST /api/v1/users/{user_id}/enable` & `disable`: Suspends or activates user login access.

3. **User Profile & Preferences**:
   - `GET/PUT /api/v1/profile`: Retrieves/updates personal, professional, license, and bio details.
   - `POST /api/v1/profile/picture`: Avatar image upload (JPG, PNG, WEBP, max 5MB).
   - `PUT /api/v1/profile/preferences`: Updates timezone, language, and notification settings.

4. **Organization & Department Management**:
   - `POST/GET/PUT/DELETE /api/v1/organizations`: Multi-tenant hospital organization management.
   - `GET/PUT /api/v1/organizations/{org_id}/settings`: Organization settings (theme, session timeout, MFA rules, feature flags).
   - `POST/GET/PUT/DELETE /api/v1/departments`: Department management (`EMERGENCY`, `CARDIOLOGY`, `RADIOLOGY`, `PEDIATRICS`, `IT_SUPPORT`).

5. **Audit Logging Service**:
   - `log_audit_event`: System-wide audit log recorder in `security.audit_logs` tracking IP, user-agent, action, resource, module, and state changes.

6. **Automated Database Seeding**:
   - Idempotent database seeder (`python -m scripts.seed_db`): Seeds permissions, 8 default roles, primary organization (`CHS-001`), default settings, 5 departments, and Super Admin user (`admin@healthcare.org`).

---

## 🚀 Getting Started

### 1. Running via Docker Compose (Recommended)

```bash
# Copy environment template
cp .env.example .env

# Build and start services
docker compose up -d --build

# View container logs
docker compose logs -f api

# Seed default database defaults (RBAC, Org, Departments, Admin)
docker compose exec api python -m scripts.seed_db
```

### 2. Database Migrations & Seeding Commands

```bash
# Apply all Alembic migrations
alembic upgrade head

# Seed complete database defaults (idempotent)
python -m scripts.seed_db

# Seed RBAC defaults only
python -m scripts.seed_rbac
```

---

## 🧪 Testing & Quality Assurance

```bash
# Run full Pytest suite (89/89 unit tests passing)
python -m pytest

# Run Ruff linter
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
