# AI Healthcare Platform — Backend Skeleton (Sprint 1)

Production-ready FastAPI backend template adhering to the approved Enterprise Healthcare Platform System Architecture & Database Blueprint.

---

## 📁 Directory Structure

```text
backend/
├── app/                        # Application Source Code
│   ├── api/                    # API Routing & Controllers
│   │   ├── v1/                 # API Version 1 Endpoints
│   │   │   └── endpoints/      # Resource Route Handlers (health, etc.)
│   │   └── router.py           # Root Router Configuration
│   ├── config/                 # App Settings & Environment Configuration (Pydantic)
│   │   └── settings.py
│   ├── core/                   # Application Factory & Core Infrastructure
│   │   └── application.py
│   ├── database/               # Database Engine, Session & Connection Setup (Sprint 2+)
│   ├── middleware/             # Custom FastAPI Middleware (CORS, Logging, Auth)
│   ├── migrations/             # Alembic Database Migrations (Sprint 2+)
│   ├── models/                 # SQLAlchemy ORM Models (Core, Integration, Security, etc.)
│   │   ├── ai/
│   │   ├── core/
│   │   ├── document/
│   │   ├── integration/
│   │   ├── research/
│   │   ├── security/
│   │   └── system/
│   ├── repositories/           # Data Access Layer / Repository Pattern (Sprint 2+)
│   ├── schemas/                # Pydantic DTO Schemas for API Request/Response
│   │   ├── ai/
│   │   ├── core/
│   │   ├── integration/
│   │   └── security/
│   ├── security/               # Auth, Policy Engine (RBAC/ABAC), Encryption & Audit
│   ├── services/               # Business Logic Services
│   └── utils/                  # Shared Helpers & Utilities
├── docs/                       # API Specs & Developer Documentation
├── scripts/                    # Management & Setup Scripts
├── tests/                      # Pytest Test Suite
│   ├── conftest.py             # Shared Test Fixtures (httpx AsyncClient)
│   ├── e2e/                    # End-to-End Tests
│   ├── integration/            # Integration Tests
│   └── unit/                   # Unit Tests (health check tests)
├── .env                        # Local Environment Configuration
├── .env.example                # Environment Variable Template
├── .gitignore                  # Git Ignore Rules
├── main.py                     # Application Entry Point
├── pyproject.toml              # Project Config, Tool Settings (Ruff, Black, isort, Pytest)
├── README.md                   # Backend Architecture & Setup Guide
└── requirements.txt            # Python Dependencies
```

---

## 🛠️ Code Quality & Tooling Configuration

The project utilizes `pyproject.toml` for unified configuration of formatting and linting tools:

- **Ruff**: Fast Python linter enforcing PEP8, PyFlakes, Bandit security rules, and import sorting.
- **Black**: Opinionated code formatter with line length 100.
- **isort**: Import sorting profile aligned with Black.
- **Pytest**: Async testing framework using `pytest-asyncio` and `httpx`.

---

## 🚀 Getting Started

### 1. Environment Setup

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

### 2. Running the Application

```bash
# Run with python
python main.py

# Or run with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. API Documentation & Endpoints

Once running, access:
- **Liveness Probe**: `GET http://localhost:8000/health`
- **Readiness Probe**: `GET http://localhost:8000/health/details`
- **Interactive Swagger Docs**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

---

## 🧪 Running Tests & Quality Checks

```bash
# Run Pytest test suite
pytest

# Code formatting check
black --check app tests main.py

# Linting check
ruff check app tests main.py
```
