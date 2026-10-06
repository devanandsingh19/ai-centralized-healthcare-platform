"""
Unit tests for Sprint 7 OCR Infrastructure.

Verifies:
- OCR Format Handlers (PDF, JPEG, PNG, TIFF, BMP)
- OCR Engines (Tesseract, EasyOCR, Mock)
- OCR Factory
- OCR Storage Service & DB persistence
- OCR Job Queue & Async processing
- OCR Service facade orchestrator
- REST API Endpoint router mounts and endpoints
- Migration head revision 0023_ocr_infrastructure
"""

import os
import uuid
from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient

from alembic.config import Config
from alembic.script import ScriptDirectory
from app.api.router import api_router
from app.core.application import create_application
from unittest.mock import AsyncMock, MagicMock

from app.database.session import get_db
from app.models.document.ocr_result import OCRProcessingResult
from app.models.security import Role, User
from app.schemas.document.ocr import (
    OCRConfig,
    OCREngineType,
    OCRJobStatus,
    OCRPageResult,
    OCRResult,
    OCRStatus,
)
from app.security import RequirePermission, create_access_token
from app.services.ocr.factory import OCRFactory, get_ocr_factory
from app.services.ocr.format_handlers import (
    detect_file_format,
    extract_pdf_page_frames,
)
from app.services.ocr.job_queue import OCRJobQueue, get_ocr_job_queue
from app.services.ocr.mock_engine import MockOCREngine
from app.services.ocr.ocr_service import OCRService, get_ocr_service
from app.services.ocr.storage import OCRStorageService, get_ocr_storage_service


from app.security.auth import get_current_active_user, get_current_user


@pytest.fixture
def auth_headers():
    """Generate doctor/admin bearer token for API testing."""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=user_id,
        extra_claims={"email": "doctor@hospital.org", "roles": ["doctor", "admin"]},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """HTTPX AsyncClient fixture for testing endpoints with mocked dependencies."""
    app_instance = create_application()
    
    async def mock_get_db():
        session = AsyncMock()
        yield session

    async def mock_get_current_user():
        super_admin_role = Role(
            id=uuid.uuid4(),
            name="super_admin",
            display_name="Super Admin",
            is_system_role=True,
            is_deleted=False,
        )
        user_mock = User(
            id=uuid.uuid4(),
            email="doctor@hospital.org",
            first_name="Doctor",
            last_name="User",
            status="active",
            is_deleted=False,
        )
        user_mock.roles = [super_admin_role]
        return user_mock

    app_instance.dependency_overrides[get_db] = mock_get_db
    app_instance.dependency_overrides[get_current_user] = mock_get_current_user
    app_instance.dependency_overrides[get_current_active_user] = mock_get_current_user

    async with AsyncClient(
        transport=ASGITransport(app=app_instance), base_url="http://test"
    ) as client:
        yield client


class TestOCRFormatHandlers:
    """Unit tests for file format detection and PDF parsing."""

    def test_detect_file_format_magic_bytes(self):
        assert detect_file_format("report.pdf", b"%PDF-1.4 header") == "pdf"
        assert detect_file_format("image.jpg", b"\xff\xd8\xff\xe0 sample jpeg") == "jpeg"
        assert detect_file_format("scan.png", b"\x89PNG\r\n\x1a\n sample png") == "png"
        assert detect_file_format("lab.tiff", b"II*\x00 sample tiff") == "tiff"
        assert detect_file_format("chart.bmp", b"BM sample bmp") == "bmp"

    def test_detect_file_format_extension_fallback(self):
        assert detect_file_format("doc.pdf", b"text payload") == "pdf"
        assert detect_file_format("photo.jpeg", b"text payload") == "jpeg"
        assert detect_file_format("image.png", b"text payload") == "png"
        assert detect_file_format("report.tif", b"text payload") == "tiff"
        assert detect_file_format("graph.bmp", b"text payload") == "bmp"

    def test_extract_pdf_page_frames(self):
        sample_pdf_bytes = b"%PDF-1.4 sample payload"
        frames = extract_pdf_page_frames(sample_pdf_bytes, max_pages=10)
        assert len(frames) >= 1
        assert isinstance(frames[0], bytes)


class TestOCREnginesAndFactory:
    """Unit tests for OCR engines and OCRFactory."""

    @pytest.mark.asyncio
    async def test_mock_engine_execution(self):
        engine = MockOCREngine()
        config = OCRConfig(engine=OCREngineType.MOCK)

        # Image processing
        img_pages = await engine.process_image_bytes(b"fake_png_bytes", "png", config)
        assert len(img_pages) == 1
        assert img_pages[0].page_number == 1
        assert "PATIENT MEDICAL REPORT" in img_pages[0].text
        assert img_pages[0].confidence > 0.0

        # PDF processing
        pdf_pages = await engine.process_pdf_bytes(b"%PDF-1.4 fake_pdf_bytes", config)
        assert len(pdf_pages) >= 1
        assert pdf_pages[0].page_number == 1
        assert "MEDICAL RECORD DOCUMENT" in pdf_pages[0].text

    def test_ocr_factory_registration_and_info(self):
        factory = get_ocr_factory()
        
        mock_engine = factory.get_engine(OCREngineType.MOCK)
        assert mock_engine.name == "mock"

        auto_engine = factory.get_engine(OCREngineType.AUTO)
        assert auto_engine.name in ("tesseract", "easyocr", "mock")

        info_list = factory.list_engine_info()
        engine_names = [i.name for i in info_list]
        assert "tesseract" in engine_names
        assert "easyocr" in engine_names
        assert "mock" in engine_names


class TestOCRJobQueueAndStorage:
    """Unit tests for OCRJobQueue and OCRStorageService."""

    def test_job_queue_creation_and_progress_tracking(self):
        queue = get_ocr_job_queue()
        job_id = f"test-job-{uuid.uuid4()}"

        job = queue.create_job(job_id, "lab_report.pdf")
        assert job.job_id == job_id
        assert job.status == OCRStatus.PENDING
        assert job.progress_percent == 0

        updated = queue.update_job_progress(job_id, OCRStatus.PROCESSING, 50, "Extracting text")
        assert updated.progress_percent == 50
        assert updated.status == OCRStatus.PROCESSING

        status_lookup = queue.get_job_status(job_id)
        assert status_lookup.progress_percent == 50

    @pytest.mark.asyncio
    async def test_storage_service_record_lifecycle(self):
        storage = get_ocr_storage_service()
        job_id = f"db-job-{uuid.uuid4()}"
        mock_db = AsyncMock()
        mock_db.add = MagicMock()

        # Mock DB select result
        record = OCRProcessingResult(
            job_id=job_id,
            file_name="blood_test.png",
            file_type="png",
            status="pending",
            engine_used="mock",
            created_at=datetime.now(timezone.utc),
        )
        mock_res = MagicMock()
        mock_res.scalar_one_or_none.return_value = record
        mock_db.execute.return_value = mock_res

        # 1. Create Job Record
        rec = await storage.create_job_record(
            db=mock_db,
            job_id=job_id,
            file_name="blood_test.png",
            file_type="png",
            engine_used="mock",
        )
        assert rec.job_id == job_id

        # 2. Update Success
        dummy_result = OCRResult(
            job_id=job_id,
            file_name="blood_test.png",
            file_type="png",
            status=OCRStatus.COMPLETED,
            engine_used="mock",
            total_pages=1,
            full_text="Hemoglobin 14.5 g/dL (Normal)",
            average_confidence=0.98,
            processing_time_seconds=0.12,
            pages=[
                OCRPageResult(
                    page_number=1,
                    text="Hemoglobin 14.5 g/dL (Normal)",
                    confidence=0.98,
                    width=800,
                    height=600,
                )
            ],
        )

        updated_record = await storage.update_job_success(mock_db, job_id, dummy_result)
        assert updated_record.status == "completed"
        assert updated_record.full_text == "Hemoglobin 14.5 g/dL (Normal)"

        # 3. Retrieve Result
        result_retrieved = await storage.get_job_result(mock_db, job_id)
        assert result_retrieved is not None
        assert result_retrieved.job_id == job_id
        assert result_retrieved.status == OCRStatus.COMPLETED
        assert len(result_retrieved.pages) == 1


class TestOCRServiceFacade:
    """Unit tests for OCRService facade orchestrator."""

    @pytest.mark.asyncio
    async def test_process_document_sync_sample_documents(self):
        service = get_ocr_service()
        config = OCRConfig(engine=OCREngineType.MOCK)

        # Sample PDF
        res_pdf = await service.process_document_sync(
            file_bytes=b"%PDF-1.4 Sample Medical Report PDF",
            file_name="sample_discharge.pdf",
            config=config,
        )
        assert res_pdf.status == OCRStatus.COMPLETED
        assert res_pdf.file_type == "pdf"
        assert res_pdf.full_text is not None

        # Sample PNG
        res_png = await service.process_document_sync(
            file_bytes=b"\x89PNG\r\n\x1a\n Sample Lab PNG",
            file_name="sample_lab.png",
            config=config,
        )
        assert res_png.status == OCRStatus.COMPLETED
        assert res_png.file_type == "png"

        # Sample JPEG
        res_jpg = await service.process_document_sync(
            file_bytes=b"\xff\xd8\xff Sample Prescription JPEG",
            file_name="rx.jpeg",
            config=config,
        )
        assert res_jpg.status == OCRStatus.COMPLETED
        assert res_jpg.file_type == "jpeg"

        # Sample TIFF
        res_tiff = await service.process_document_sync(
            file_bytes=b"II*\x00 Sample XRay TIFF",
            file_name="xray.tiff",
            config=config,
        )
        assert res_tiff.status == OCRStatus.COMPLETED
        assert res_tiff.file_type == "tiff"

        # Sample BMP
        res_bmp = await service.process_document_sync(
            file_bytes=b"BM Sample Chart BMP",
            file_name="chart.bmp",
            config=config,
        )
        assert res_bmp.status == OCRStatus.COMPLETED
        assert res_bmp.file_type == "bmp"

    @pytest.mark.asyncio
    async def test_submit_async_job(self):
        service = get_ocr_service()
        job_status = await service.submit_async_job(
            file_bytes=b"%PDF-1.4 Async Test PDF",
            file_name="async_report.pdf",
        )
        assert job_status.job_id.startswith("ocr-job-")
        assert job_status.status in (OCRStatus.PENDING, OCRStatus.PROCESSING, OCRStatus.COMPLETED)


class TestOCRRESTAPIs:
    """Unit tests for OCR REST endpoints."""

    def test_ocr_routes_registered_in_router(self):
        routes = [route.path for route in api_router.routes]
        assert "/api/v1/ocr/upload" in routes
        assert "/api/v1/ocr/process" in routes
        assert "/api/v1/ocr/status/{job_id}" in routes
        assert "/api/v1/ocr/result/{job_id}" in routes
        assert "/api/v1/ocr/{job_id}/classification" in routes
        assert "/api/v1/ocr/{job_id}/entities" in routes
        assert "/api/v1/ocr/{job_id}/validation" in routes
        assert "/api/v1/ocr/{job_id}/approve" in routes
        assert "/api/v1/ocr/{job_id}/reject" in routes
        assert "/api/v1/ocr/{job_id}/reprocess" in routes
        assert "/api/v1/ocr/jobs/{job_id}" in routes
        assert "/api/v1/ocr/jobs" in routes
        assert "/api/v1/ocr/engines" in routes

    @pytest.mark.asyncio
    async def test_upload_document_endpoint(self, async_client, auth_headers):
        files = {"file": ("test_report.pdf", b"%PDF-1.4 Sample Medical Lab Test Report", "application/pdf")}
        data = {"async_processing": "false", "engine": "mock"}
        response = await async_client.post("/api/v1/ocr/upload", files=files, data=data, headers=auth_headers)
        assert response.status_code == 200
        res = response.json()
        assert "result" in res
        assert res["result"]["status"] == "completed"

    @pytest.mark.asyncio
    async def test_list_ocr_engines_endpoint(self, async_client, auth_headers):
        response = await async_client.get("/api/v1/ocr/engines", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        engine_names = [e["name"] for e in data]
        assert "mock" in engine_names

    @pytest.mark.asyncio
    async def test_ocr_jobs_paginated_list_endpoint(self, async_client, auth_headers):
        response = await async_client.get(
            "/api/v1/ocr/jobs?page=1&size=10&sort_by=created_at&sort_order=desc",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "size" in data

    @pytest.mark.asyncio
    async def test_ocr_classification_endpoint(self, async_client, auth_headers):
        # First process a mock document
        files = {"file": ("discharge_summary.pdf", b"%PDF-1.4 Patient Discharge Summary Record Diagnosis", "application/pdf")}
        proc_res = await async_client.post("/api/v1/ocr/upload", files=files, data={"async_processing": "false"}, headers=auth_headers)
        job_id = proc_res.json()["result"]["job_id"]

        cls_res = await async_client.get(f"/api/v1/ocr/{job_id}/classification", headers=auth_headers)
        assert cls_res.status_code == 200
        cls_data = cls_res.json()
        assert "document_type" in cls_data
        assert "confidence" in cls_data

    @pytest.mark.asyncio
    async def test_ocr_entities_endpoint(self, async_client, auth_headers):
        files = {"file": ("lab.pdf", b"%PDF-1.4 Patient: John Doe, Diagnosis: Diabetes Mellitus", "application/pdf")}
        proc_res = await async_client.post("/api/v1/ocr/upload", files=files, data={"async_processing": "false"}, headers=auth_headers)
        job_id = proc_res.json()["result"]["job_id"]

        ent_res = await async_client.get(f"/api/v1/ocr/{job_id}/entities?sort_by=confidence&sort_order=desc", headers=auth_headers)
        assert ent_res.status_code == 200
        ent_data = ent_res.json()
        assert "total_entities" in ent_data
        assert "entities" in ent_data

    @pytest.mark.asyncio
    async def test_ocr_validation_report_endpoint(self, async_client, auth_headers):
        files = {"file": ("report.pdf", b"%PDF-1.4 Clinical Report Data", "application/pdf")}
        proc_res = await async_client.post("/api/v1/ocr/upload", files=files, data={"async_processing": "false"}, headers=auth_headers)
        job_id = proc_res.json()["result"]["job_id"]

        val_res = await async_client.get(f"/api/v1/ocr/{job_id}/validation", headers=auth_headers)
        assert val_res.status_code == 200
        val_data = val_res.json()
        assert "validation_status" in val_data
        assert "overall_quality_score" in val_data

    @pytest.mark.asyncio
    async def test_ocr_approve_and_reject_endpoints(self, async_client, auth_headers):
        files = {"file": ("approve_test.pdf", b"%PDF-1.4 Content To Approve", "application/pdf")}
        proc_res = await async_client.post("/api/v1/ocr/upload", files=files, data={"async_processing": "false"}, headers=auth_headers)
        job_id = proc_res.json()["result"]["job_id"]

        # Test Approve
        app_res = await async_client.post(
            f"/api/v1/ocr/{job_id}/approve",
            json={"sync_to_patient_chart": False, "reviewer_notes": "Looks good"},
            headers=auth_headers,
        )
        assert app_res.status_code == 200
        assert app_res.json()["status"] == "approved"

        # Test Reject
        rej_res = await async_client.post(
            f"/api/v1/ocr/{job_id}/reject",
            json={"rejection_reason": "Low image resolution"},
            headers=auth_headers,
        )
        assert rej_res.status_code == 200
        assert rej_res.json()["status"] == "rejected"

    @pytest.mark.asyncio
    async def test_ocr_reprocess_endpoint(self, async_client, auth_headers):
        files = {"file": ("reprocess.pdf", b"%PDF-1.4 Initial Process Content", "application/pdf")}
        proc_res = await async_client.post("/api/v1/ocr/upload", files=files, data={"async_processing": "false"}, headers=auth_headers)
        job_id = proc_res.json()["result"]["job_id"]

        rep_res = await async_client.post(
            f"/api/v1/ocr/{job_id}/reprocess",
            json={"engine": "mock", "dpi": 300, "languages": ["en"]},
            headers=auth_headers,
        )
        assert rep_res.status_code == 200
        assert rep_res.json()["job_id"] == job_id



class TestOCRMigrations:
    """Verify Alembic migration revision 0023_ocr_infrastructure."""

    def test_migration_0023_exists(self):
        ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
        config = Config(ini_path)
        migrations_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../app/migrations"))
        config.set_main_option("script_location", migrations_dir)
        script_dir = ScriptDirectory.from_config(config)

        revisions = [script.revision for script in script_dir.walk_revisions()]
        assert "0023_ocr_infrastructure" in revisions

        head_rev = script_dir.get_current_head()
        assert head_rev in (
            "0023_ocr_infrastructure",
            "0024_document_classification",
            "0025_medical_entity_extraction",
            "0026_structured_medical_extraction",
            "0027_ai_assisted_validation",
            "0028_document_processing_pipeline",
            "0029_sprint8_performance_indexes",
        )
