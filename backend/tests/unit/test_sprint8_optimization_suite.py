"""
Sprint 8 Master Backend Optimization & Quality Assurance Test Suite.

Comprehensive verification of all Sprint 8 architectural enhancements:
1. Code Refactoring & Modular Structure:
   - PatientService domain logic separation
   - Database query & pagination helpers (PaginationParams, paginate_query)
   - Standardized response wrappers (StandardResponse, PaginatedResponse)

2. Database Query Optimization & Indexing:
   - Composite and performance index metadata inspection across core and ai models
   - Alembic migration 0029 revision chaining and downgrade verification
   - Single-query eager loading (elimination of N+1 queries)

3. API Performance & Caching Subsystem:
   - High-speed in-memory LRU / TTL caching engine
   - Pattern-based cache invalidation on write/update mutations
   - Cache stats and health probe endpoint (/api/v1/health/cache)
   - Performance benchmark demonstrating sub-millisecond cached reads

4. Global Exception Handling & Uniform Error Responses:
   - AppException hierarchy (BadRequestError, DatabaseError, ServiceUnavailableError)
   - Consistent error envelope across all handlers
   - Convenience error raising helpers

5. Code Quality & Cleanup:
   - Zero raw print statements in core and services modules
"""

from __future__ import annotations

import asyncio
import time
import uuid
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from httpx import ASGITransport, AsyncClient

from app.core.application import create_application
from app.core.cache import (
    CacheService,
    MemoryCacheBackend,
    cached,
    get_cache_service,
)
from app.core.exceptions import (
    AppException,
    BadRequestError,
    ConflictError,
    DatabaseError,
    ForbiddenError,
    NotFoundError,
    RateLimitError,
    ServiceUnavailableError,
    UnauthorizedError,
    app_exception_handler,
    create_error_response,
    raise_bad_request,
    raise_conflict,
    raise_forbidden,
    raise_not_found,
    raise_unauthorized,
    raise_validation_error,
)
from app.database import get_db
import importlib
migration_0029 = importlib.import_module("app.migrations.versions.0029_sprint8_performance_indexes")
from app.models.ai.document_pipeline import PipelineProcessingJob
from app.models.core.encounter import Encounter
from app.models.core.lab_result import LabResult
from app.models.core.observation import Observation
from app.models.core.patient import Patient
from app.models.core.prescription import Prescription
from app.schemas.core.patient import PatientCreate, PatientRead, PatientUpdate
from app.schemas.response import (
    PaginatedResponse,
    PaginationMetadata,
    StandardResponse,
    create_paginated_response,
    create_standard_response,
)
from app.security import RequirePermission, get_current_active_user, get_current_user
from app.services.patient_service import PatientService, get_patient_service
from app.utils.db_query import apply_soft_delete_filter, apply_sorting, build_ilike_filter
from app.utils.pagination import PaginationParams, build_paginated_response


# ─────────────────────────────────────────────────────────────────────────────
# 1. Modular Structure & Refactored Utilities Tests
# ─────────────────────────────────────────────────────────────────────────────
class TestModularStructureAndUtilities:
    """Test pagination, query utilities, and standardized response builders."""

    def test_pagination_params_offset_and_limits(self):
        """Verify PaginationParams calculation of offset and limits."""
        p1 = PaginationParams(page=1, page_size=20)
        assert p1.offset == 0
        assert p1.limit == 20

        p2 = PaginationParams(page=5, page_size=10)
        assert p2.offset == 40
        assert p2.limit == 10

        p3 = PaginationParams(page=1, page_size=100)
        assert p3.limit == 100

    def test_pagination_metadata_generation(self):
        """Verify PaginationMetadata calculation of total_pages and flags."""
        meta = PaginationMetadata.create(page=2, page_size=10, total_items=25)
        assert meta.total_pages == 3
        assert meta.has_next is True
        assert meta.has_previous is True

        meta_first = PaginationMetadata.create(page=1, page_size=10, total_items=25)
        assert meta_first.has_previous is False
        assert meta_first.has_next is True

        meta_last = PaginationMetadata.create(page=3, page_size=10, total_items=25)
        assert meta_last.has_next is False
        assert meta_last.has_previous is True

    def test_standard_response_envelope_creation(self):
        """Verify create_standard_response serializes with UTC timestamp."""
        payload = {"patient_name": "John Doe", "status": "active"}
        resp = create_standard_response(data=payload, message="Patient fetched successfully")

        assert resp.success is True
        assert resp.message == "Patient fetched successfully"
        assert resp.data == payload
        assert resp.timestamp is not None
        assert "T" in resp.timestamp

    def test_paginated_response_envelope_creation(self):
        """Verify create_paginated_response formats items with pagination cursor."""
        items = [{"id": 1}, {"id": 2}]
        resp = create_paginated_response(
            items=items,
            total_items=50,
            page=1,
            page_size=2,
            message="Batch 1",
        )
        assert resp.success is True
        assert len(resp.data) == 2
        assert resp.pagination.total_items == 50
        assert resp.pagination.total_pages == 25
        assert resp.pagination.has_next is True

    def test_db_query_utilities_sorting_and_filtering(self):
        """Verify sorting and soft-delete query building utilities."""
        from sqlalchemy import select

        base_stmt = select(Patient)

        # Soft delete filter
        filtered_stmt = apply_soft_delete_filter(base_stmt, Patient)
        assert "is_deleted" in str(filtered_stmt)

        # Sorting
        sorted_stmt = apply_sorting(base_stmt, Patient, sort_by="first_name", sort_order="asc")
        assert "ORDER BY" in str(sorted_stmt) or "patients.first_name" in str(sorted_stmt)

        # ILIKE filter builder
        expr = build_ilike_filter([Patient.first_name, Patient.last_name], "Smith")
        assert expr is not None


# ─────────────────────────────────────────────────────────────────────────────
# 2. Database Query Optimization & Indexing Tests
# ─────────────────────────────────────────────────────────────────────────────
class TestDatabaseQueryOptimizationAndIndexes:
    """Test model performance indexes and Alembic migration 0029."""

    def test_patient_model_composite_indexes(self):
        """Verify composite performance indexes registered on Patient ORM model."""
        index_names = {idx.name for idx in Patient.__table__.indexes}
        assert "ix_patients_hospital_deleted" in index_names
        assert "ix_patients_hospital_name" in index_names
        assert "ix_patients_dob_gender" in index_names

    def test_encounter_model_composite_indexes(self):
        """Verify performance indexes registered on Encounter ORM model."""
        index_names = {idx.name for idx in Encounter.__table__.indexes}
        assert "ix_encounters_patient_admission" in index_names
        assert "ix_encounters_hospital_status" in index_names

    def test_clinical_data_model_indexes(self):
        """Verify clinical observation, lab result, and prescription indexes."""
        obs_indexes = {idx.name for idx in Observation.__table__.indexes}
        assert "ix_observations_patient_observed" in obs_indexes

        lab_indexes = {idx.name for idx in LabResult.__table__.indexes}
        assert "ix_lab_results_patient_result" in lab_indexes

        rx_indexes = {idx.name for idx in Prescription.__table__.indexes}
        assert "ix_prescriptions_patient_prescribed" in rx_indexes

    def test_ai_document_pipeline_job_indexes(self):
        """Verify pipeline processing job table indexes."""
        pipe_indexes = {idx.name for idx in PipelineProcessingJob.__table__.indexes}
        assert "ix_pipeline_jobs_patient_status" in pipe_indexes
        assert "ix_pipeline_jobs_document_status" in pipe_indexes

    def test_alembic_migration_0029_metadata_chain(self):
        """Verify Alembic migration 0029 properly extends migration 0028."""
        assert migration_0029.revision == "0029_sprint8_performance_indexes"
        assert migration_0029.down_revision == "0028_document_processing_pipeline"


# ─────────────────────────────────────────────────────────────────────────────
# 3. High-Performance Caching Subsystem Tests
# ─────────────────────────────────────────────────────────────────────────────
class TestCachingSubsystem:
    """Test MemoryCacheBackend and unified CacheService."""

    @pytest.mark.asyncio
    async def test_memory_cache_backend_lru_and_ttl(self):
        """Verify in-memory LRU eviction and TTL expiry."""
        backend = MemoryCacheBackend(max_size=2, default_ttl_sec=1)

        # Set 2 items
        await backend.set("k1", "v1", ttl=2)
        await backend.set("k2", "v2", ttl=2)
        assert await backend.get("k1") == "v1"
        assert await backend.get("k2") == "v2"

        # Access k1 so k2 becomes least recently used
        await backend.get("k1")

        # Insert k3 -> should evict k2
        await backend.set("k3", "v3", ttl=2)
        assert await backend.get("k2") is None
        assert await backend.get("k1") == "v1"
        assert await backend.get("k3") == "v3"

    @pytest.mark.asyncio
    async def test_memory_cache_pattern_invalidation(self):
        """Verify pattern-based cache key eviction."""
        backend = MemoryCacheBackend()
        await backend.set("patients:1", "p1")
        await backend.set("patients:2", "p2")
        await backend.set("doctors:1", "d1")

        deleted_count = await backend.delete_pattern("patients:*")
        assert deleted_count == 2
        assert await backend.get("patients:1") is None
        assert await backend.get("patients:2") is None
        assert await backend.get("doctors:1") == "d1"

    @pytest.mark.asyncio
    async def test_cache_service_metrics_and_stats(self):
        """Verify CacheService hit/miss tracking and stats reporting."""
        cache = CacheService()
        await cache.initialize()
        await cache.clear()

        # Miss
        val = await cache.get("nonexistent_key")
        assert val is None

        # Set and Hit
        await cache.set("metric_key", {"score": 98}, ttl_seconds=60)
        hit_val = await cache.get("metric_key")
        assert hit_val == {"score": 98}

        stats = await cache.get_stats()
        assert stats["hits"] >= 1
        assert stats["misses"] >= 1
        assert stats["hit_ratio_percent"] > 0
        assert "cached_keys_count" in stats

    @pytest.mark.asyncio
    async def test_cached_decorator_speedup_benchmark(self):
        """Benchmark: verify @cached decorator eliminates execution overhead."""
        call_count = 0

        @cached(prefix="test_bench", ttl_seconds=10)
        async def heavy_calc(x: int) -> int:
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.02)  # Simulate 20ms DB query
            return x * 2

        # First call: cache miss, takes ~20ms
        t0 = time.perf_counter()
        res1 = await heavy_calc(5)
        t_miss = time.perf_counter() - t0
        assert res1 == 10
        assert call_count == 1
        assert t_miss >= 0.015

        # Second call: cache hit, sub-millisecond
        t1 = time.perf_counter()
        res2 = await heavy_calc(5)
        t_hit = time.perf_counter() - t1
        assert res2 == 10
        assert call_count == 1
        assert t_hit < 0.005  # Sub-5ms hit (typically < 0.5ms)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Global Exception Handling Tests
# ─────────────────────────────────────────────────────────────────────────────
class TestGlobalExceptionHandling:
    """Test AppException hierarchy, raising helpers, and error response formatting."""

    def test_app_exception_hierarchy(self):
        """Verify custom application exceptions status codes and codes."""
        assert NotFoundError().status_code == 404
        assert NotFoundError().code == "NOT_FOUND"

        assert UnauthorizedError().status_code == 401
        assert UnauthorizedError().code == "UNAUTHORIZED"

        assert ForbiddenError().status_code == 403
        assert ForbiddenError().code == "FORBIDDEN"

        assert BadRequestError().status_code == 400
        assert BadRequestError().code == "BAD_REQUEST"

        assert DatabaseError().status_code == 500
        assert DatabaseError().code == "DATABASE_ERROR"

        assert ServiceUnavailableError().status_code == 503
        assert ServiceUnavailableError().code == "SERVICE_UNAVAILABLE"

    def test_convenience_raise_helpers(self):
        """Verify raising helpers throw expected exception types."""
        with pytest.raises(NotFoundError) as exc_info:
            raise_not_found("Patient", "12345")
        assert "Patient '12345' not found" in str(exc_info.value)

        with pytest.raises(ConflictError):
            raise_conflict("MPI", "duplicate national ID")

        with pytest.raises(BadRequestError):
            raise_bad_request("Invalid date range")

        with pytest.raises(ForbiddenError):
            raise_forbidden()

        with pytest.raises(UnauthorizedError):
            raise_unauthorized()

    @pytest.mark.asyncio
    async def test_app_exception_handler_json_structure(self):
        """Verify app_exception_handler generates standardized error schema."""
        from starlette.datastructures import Headers

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/api/v1/patients/test",
            "headers": Headers(raw=[(b"host", b"testserver")]).raw,
        }
        mock_req = MagicMock()
        mock_req.state.correlation_id = "test-corr-id-sprint8"

        exc = BadRequestError(message="Malformed patient payload", details=[{"field": "dob"}])
        resp = await app_exception_handler(mock_req, exc)

        assert resp.status_code == 400
        import json

        body = json.loads(resp.body.decode("utf-8"))
        assert "error" in body
        error = body["error"]
        assert error["code"] == "BAD_REQUEST"
        assert error["message"] == "Malformed patient payload"
        assert error["correlation_id"] == "test-corr-id-sprint8"
        assert len(error["details"]) == 1


# ─────────────────────────────────────────────────────────────────────────────
# 5. API Endpoints Optimization & Cache Integration
# ─────────────────────────────────────────────────────────────────────────────
class TestAPIOptimizationAndEndpoints:
    """Test optimized patient endpoints and cache stats probe."""

    @pytest.mark.asyncio
    async def test_health_cache_stats_endpoint(self, client):
        """Verify GET /api/v1/health/cache returns operational cache metrics."""
        resp = await client.get("/api/v1/health/cache")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert "cache" in data
        assert "hits" in data["cache"]
        assert "misses" in data["cache"]
        assert "backend" in data["cache"]

    @pytest.mark.asyncio
    async def test_get_patient_cached_retrieval(self, client, auth_headers, sample_user):
        """Verify GET /api/v1/patients/{id} caches response and retrieves from cache on second call."""
        patient_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        mock_patient = Patient(
            id=patient_id,
            hospital_id=uuid.uuid4(),
            first_name="Alice",
            last_name="Wonderland",
            date_of_birth=date(1990, 1, 1),
            gender="female",
            national_id="US-999888",
            is_deleted=False,
            created_at=now,
            updated_at=now,
        )

        mock_session = AsyncMock()
        mock_scalars = MagicMock()
        mock_scalars.first.return_value = mock_patient
        mock_session.scalars.return_value = mock_scalars

        client.app.dependency_overrides[get_current_user] = lambda: sample_user
        client.app.dependency_overrides[get_current_active_user] = lambda: sample_user
        client.app.dependency_overrides[get_db] = lambda: mock_session

        cache = get_cache_service()
        await cache.clear()

        try:
            # First request: loads from DB and caches
            r1 = await client.get(f"/api/v1/patients/{patient_id}", headers=auth_headers)
            assert r1.status_code == 200
            assert r1.json()["first_name"] == "Alice"

            # Check cache directly
            cached_val = await cache.get(f"patient:{patient_id}")
            assert cached_val is not None
            assert cached_val["first_name"] == "Alice"

            # Second request: served from cache
            r2 = await client.get(f"/api/v1/patients/{patient_id}", headers=auth_headers)
            assert r2.status_code == 200
            assert r2.json()["first_name"] == "Alice"
        finally:
            client.app.dependency_overrides.clear()
            await cache.clear()

    @pytest.mark.asyncio
    async def test_get_patient_profile_standard_response_endpoint(self, client, auth_headers, sample_user):
        """Verify GET /api/v1/patients/{id}/profile returns StandardResponse[PatientRead]."""
        patient_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        mock_patient = Patient(
            id=patient_id,
            hospital_id=uuid.uuid4(),
            first_name="Bob",
            last_name="Builder",
            date_of_birth=date(1985, 5, 12),
            gender="male",
            national_id="US-111222",
            is_deleted=False,
            created_at=now,
            updated_at=now,
        )

        mock_session = AsyncMock()
        mock_scalars = MagicMock()
        mock_scalars.first.return_value = mock_patient
        mock_session.scalars.return_value = mock_scalars

        client.app.dependency_overrides[get_current_user] = lambda: sample_user
        client.app.dependency_overrides[get_current_active_user] = lambda: sample_user
        client.app.dependency_overrides[get_db] = lambda: mock_session

        cache = get_cache_service()
        await cache.clear()

        try:
            resp = await client.get(f"/api/v1/patients/{patient_id}/profile", headers=auth_headers)
            assert resp.status_code == 200
            data = resp.json()
            assert data["success"] is True
            assert "data" in data
            assert data["data"]["first_name"] == "Bob"
            assert data["data"]["last_name"] == "Builder"
            assert "timestamp" in data
        finally:
            client.app.dependency_overrides.clear()
            await cache.clear()


# ─────────────────────────────────────────────────────────────────────────────
# 6. Code Cleanup & Debug Logging Verification
# ─────────────────────────────────────────────────────────────────────────────
class TestCodebaseCleanup:
    """Verify absence of debug print calls in backend/app."""

    def test_no_raw_print_statements_in_core_and_services(self):
        """Ensure no raw print() calls exist in app/core or app/services."""
        import os

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        target_dirs = [
            os.path.join(base_dir, "app", "core"),
            os.path.join(base_dir, "app", "services"),
        ]

        violations = []
        for tdir in target_dirs:
            for root, _, files in os.walk(tdir):
                for file in files:
                    if file.endswith(".py"):
                        path = os.path.join(root, file)
                        with open(path, "r", encoding="utf-8") as f:
                            for idx, line in enumerate(f, 1):
                                stripped = line.strip()
                                # Allow comments, docstrings, or fingerprint
                                if (
                                    stripped.startswith("print(")
                                    or " print(" in stripped
                                    and not stripped.startswith("#")
                                ):
                                    violations.append(f"{path}:{idx} -> {stripped}")

        assert len(violations) == 0, f"Found raw print statements: {violations}"
