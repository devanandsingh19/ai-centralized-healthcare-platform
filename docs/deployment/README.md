# Deployment & Container Operations Guide

## Overview

The AI Centralized Healthcare Platform backend is fully containerized using Docker and orchestrated with Docker Compose for local development, staging, and production environments.

---

## 🐳 Container Architecture

The containerized stack consists of three isolated services connected via a dedicated internal bridge network (`healthcare_network`):

1. **`api` (FastAPI Application)**:
   - Built via multi-stage [Dockerfile](file:///d:/ai-centralized-healthcare-platform/backend/Dockerfile).
   - Runs under non-root user `appuser` (`UID 1000`) for container security isolation.
   - Listens on port `8000`.

2. **`postgres` (PostgreSQL 16 Engine)**:
   - Uses image `pgvector/pgvector:pg16` supporting vector search for AI RAG embeddings.
   - Listens on port `5432`.
   - Mounts persistent volume `postgres_data`.

3. **`redis` (Redis 7 In-Memory Store)**:
   - Uses image `redis:7-alpine`.
   - Listens on port `6379`.
   - Configured with healthcheck `redis-cli ping`.

---

## 🚀 Docker Compose Quickstart

```bash
# Navigate to backend directory
cd backend

# Copy environment settings template
cp .env.example .env

# Build images and start container stack in background
docker compose up -d --build

# Verify container health & status
docker compose ps

# View container logs
docker compose logs -f api

# Seed default RBAC permissions and roles
docker compose exec api python -m scripts.seed_rbac

# Stop and remove containers
docker compose down
```

---

## 🛡️ Production Deployment Hardening Checklist

- [x] Set `APP_ENV=production` and `DEBUG=False`.
- [x] Change `JWT_SECRET_KEY` from default placeholder to a 64-character random secret.
- [x] Enforce non-root execution user (`USER appuser`) inside container image.
- [x] Enforce HSTS (`Strict-Transport-Security`), CSP, and Frame Options via `SecurityHeadersMiddleware`.
- [x] Configure connection pool limits (`db_pool_size=20`, `db_max_overflow=10`).
- [x] Enable sliding window rate limiting via `RateLimitMiddleware`.
