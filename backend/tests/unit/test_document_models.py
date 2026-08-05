"""
Unit tests for Medical Document Management ORM models and Pydantic DTO schemas.

Tests:
1. ORM Model Instantiation & Attributes (MedicalDocument, DocumentCategory, DocumentVersion, DocumentTag, DocumentAccess, DocumentShare)
2. Supported document types & categories (PDF, Images, Word, Scanned Reports, Discharge Summary, Referral Letter, Prescription Docs, Lab Reports)
3. Document Versioning & Access/Share controls
4. Pydantic DTO Serialization & Validation rules
"""

import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.core.document_access import DocumentAccess
from app.models.core.document_category import DocumentCategory
from app.models.core.document_share import DocumentShare
from app.models.core.document_tag import DocumentTag
from app.models.core.document_version import DocumentVersion
from app.models.core.medical_document import MedicalDocument
from app.schemas.core.document_access import DocumentAccessCreate, DocumentAccessRead
from app.schemas.core.document_category import DocumentCategoryCreate, DocumentCategoryRead
from app.schemas.core.document_share import DocumentShareCreate, DocumentShareRead
from app.schemas.core.document_tag import DocumentTagCreate, DocumentTagRead
from app.schemas.core.document_version import DocumentVersionCreate, DocumentVersionRead
from app.schemas.core.medical_document import MedicalDocumentCreate, MedicalDocumentRead


class TestMedicalDocumentModels:
    """Unit tests for Medical Document Management ORM models."""

    def test_document_category_model_attributes(self):
        cat = DocumentCategory(
            name="Discharge Summary",
            code="DISCHARGE_SUMMARY",
            description="Patient hospital discharge summary report",
            is_active=True,
        )
        assert cat.__tablename__ == "document_categories"
        assert cat.name == "Discharge Summary"
        assert cat.code == "DISCHARGE_SUMMARY"
        assert cat.is_active is True

    def test_medical_document_model_supported_formats(self):
        patient_id = uuid.uuid4()
        category_id = uuid.uuid4()
        author_id = uuid.uuid4()

        # PDF Document (Discharge Summary)
        doc_pdf = MedicalDocument(
            document_number="DOC-2026-0001",
            title="Inpatient Discharge Summary",
            patient_id=patient_id,
            category_id=category_id,
            author_id=author_id,
            file_type="pdf",
            mime_type="application/pdf",
            file_size_bytes=2048500,
            file_path="s3://health-docs/2026/discharge_summary_99.pdf",
            file_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            current_version=1,
            status="active",
            confidentiality_level="normal",
        )
        assert doc_pdf.__tablename__ == "medical_documents"
        assert doc_pdf.file_type == "pdf"
        assert doc_pdf.mime_type == "application/pdf"
        assert doc_pdf.file_path == "s3://health-docs/2026/discharge_summary_99.pdf"

        # Image Document (Scanned Report)
        doc_img = MedicalDocument(
            document_number="DOC-2026-0002",
            title="Chest X-Ray Scanned Report Image",
            patient_id=patient_id,
            category_id=category_id,
            file_type="image",
            mime_type="image/png",
            file_size_bytes=5242880,
            file_path="/uploads/documents/xray_scan_102.png",
            status="active",
        )
        assert doc_img.file_type == "image"

        # Word Document (Referral Letter)
        doc_word = MedicalDocument(
            document_number="DOC-2026-0003",
            title="Cardiology Referral Letter",
            patient_id=patient_id,
            category_id=category_id,
            file_type="word",
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            file_size_bytes=51200,
            file_path="/uploads/documents/referral_cardio.docx",
            status="active",
        )
        assert doc_word.file_type == "word"

        # Scanned Report
        doc_scan = MedicalDocument(
            document_number="DOC-2026-0004",
            title="External Lab Report Scan",
            patient_id=patient_id,
            category_id=category_id,
            file_type="scanned_report",
            mime_type="application/pdf",
            file_size_bytes=1024000,
            file_path="/uploads/documents/lab_scan_001.pdf",
            status="active",
        )
        assert doc_scan.file_type == "scanned_report"

    def test_document_version_model_attributes(self):
        doc_id = uuid.uuid4()
        user_id = uuid.uuid4()

        version = DocumentVersion(
            document_id=doc_id,
            version_number=2,
            file_path="s3://health-docs/2026/discharge_summary_v2.pdf",
            file_size_bytes=2100000,
            mime_type="application/pdf",
            file_hash="a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e",
            change_summary="Amended attending physician signature block",
            created_by_id=user_id,
        )
        assert version.__tablename__ == "document_versions"
        assert version.document_id == doc_id
        assert version.version_number == 2
        assert version.change_summary == "Amended attending physician signature block"

    def test_document_tag_model_attributes(self):
        doc_id = uuid.uuid4()
        tag = DocumentTag(
            document_id=doc_id,
            tag_name="specialty",
            tag_value="Cardiology",
        )
        assert tag.__tablename__ == "document_tags"
        assert tag.document_id == doc_id
        assert tag.tag_name == "specialty"
        assert tag.tag_value == "Cardiology"

    def test_document_access_model_attributes(self):
        doc_id = uuid.uuid4()
        user_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        access = DocumentAccess(
            document_id=doc_id,
            user_id=user_id,
            access_type="view",
            accessed_at=now,
            ip_address="192.168.1.50",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        )
        assert access.__tablename__ == "document_access_logs"
        assert access.document_id == doc_id
        assert access.user_id == user_id
        assert access.access_type == "view"
        assert access.accessed_at == now

    def test_document_share_model_attributes(self):
        doc_id = uuid.uuid4()
        sharer_id = uuid.uuid4()
        recipient_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        share = DocumentShare(
            document_id=doc_id,
            shared_by_id=sharer_id,
            shared_with_user_id=recipient_id,
            permission_level="download",
            shared_at=now,
            is_revoked=False,
        )
        assert share.__tablename__ == "document_shares"
        assert share.document_id == doc_id
        assert share.shared_by_id == sharer_id
        assert share.shared_with_user_id == recipient_id
        assert share.permission_level == "download"


class TestMedicalDocumentSchemas:
    """Unit tests for Medical Document Management Pydantic DTO schemas."""

    def test_document_category_schemas(self):
        dto_in = DocumentCategoryCreate(
            name="Referral Letter",
            code="REFERRAL_LETTER",
            description="Consultant referral document",
        )
        assert dto_in.code == "REFERRAL_LETTER"

        dto_read = DocumentCategoryRead(
            id=uuid.uuid4(),
            name=dto_in.name,
            code=dto_in.code,
            description=dto_in.description,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert dto_read.is_active is True

    def test_medical_document_create_and_validation(self):
        # Valid PDF Document
        doc_in = MedicalDocumentCreate(
            document_number="DOC-2026-9901",
            title="Prescription Document - Amoxicillin",
            patient_id=uuid.uuid4(),
            category_id=uuid.uuid4(),
            file_type="pdf",
            mime_type="application/pdf",
            file_size_bytes=102400,
            file_path="/storage/prescriptions/rx_9901.pdf",
            status="active",
            confidentiality_level="normal",
        )
        assert doc_in.file_type == "pdf"

        # Read Schema
        doc_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        doc_read = MedicalDocumentRead(
            id=doc_id,
            document_number=doc_in.document_number,
            title=doc_in.title,
            patient_id=doc_in.patient_id,
            category_id=doc_in.category_id,
            file_type=doc_in.file_type,
            mime_type=doc_in.mime_type,
            file_size_bytes=doc_in.file_size_bytes,
            file_path=doc_in.file_path,
            current_version=1,
            status=doc_in.status,
            confidentiality_level=doc_in.confidentiality_level,
            created_at=now,
            updated_at=now,
            is_deleted=False,
        )
        assert doc_read.id == doc_id

        # Invalid file_type raises ValidationError
        with pytest.raises(ValidationError):
            MedicalDocumentCreate(
                document_number="DOC-INVALID-TYPE",
                title="Unsupported File Format",
                patient_id=uuid.uuid4(),
                category_id=uuid.uuid4(),
                file_type="exe_file",
                mime_type="application/octet-stream",
                file_path="/storage/executable.exe",
            )

        # Invalid confidentiality_level raises ValidationError
        with pytest.raises(ValidationError):
            MedicalDocumentCreate(
                document_number="DOC-INVALID-CONF",
                title="Invalid Confidentiality",
                patient_id=uuid.uuid4(),
                category_id=uuid.uuid4(),
                file_type="pdf",
                mime_type="application/pdf",
                file_path="/storage/doc.pdf",
                confidentiality_level="top_secret_invalid",
            )

    def test_document_version_schema(self):
        v_in = DocumentVersionCreate(
            document_id=uuid.uuid4(),
            version_number=1,
            file_path="/storage/doc_v1.pdf",
            file_size_bytes=50000,
            mime_type="application/pdf",
            change_summary="Initial document upload",
        )
        assert v_in.version_number == 1

        v_read = DocumentVersionRead(
            id=uuid.uuid4(),
            document_id=v_in.document_id,
            version_number=v_in.version_number,
            file_path=v_in.file_path,
            file_size_bytes=v_in.file_size_bytes,
            mime_type=v_in.mime_type,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_deleted=False,
        )
        assert v_read.version_number == 1

    def test_document_access_schema_validation(self):
        access_in = DocumentAccessCreate(
            document_id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            access_type="download",
            ip_address="10.0.0.1",
        )
        assert access_in.access_type == "download"

        # Invalid access_type raises ValidationError
        with pytest.raises(ValidationError):
            DocumentAccessCreate(
                document_id=uuid.uuid4(),
                access_type="invalid_action",
            )

    def test_document_share_schema_validation(self):
        share_in = DocumentShareCreate(
            document_id=uuid.uuid4(),
            shared_by_id=uuid.uuid4(),
            shared_with_email="doctor@external-clinic.org",
            permission_level="view",
        )
        assert share_in.permission_level == "view"

        # Invalid permission_level raises ValidationError
        with pytest.raises(ValidationError):
            DocumentShareCreate(
                document_id=uuid.uuid4(),
                permission_level="super_admin_invalid",
            )
