"""
Medical Document Management REST API Endpoints.

Provides endpoints for:
- Document Categories & Taxonomy CRUD
- Medical Document Metadata CRUD (PDF, Images, Word Documents, Scanned Reports)
- Document Versioning History
- Key-Value Metadata Tags
- Document Access Security Audit Logs
- Document Share Authorizations & Revocations
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.core.document_access import DocumentAccess
from app.models.core.document_category import DocumentCategory
from app.models.core.document_share import DocumentShare
from app.models.core.document_tag import DocumentTag
from app.models.core.document_version import DocumentVersion
from app.models.core.medical_document import MedicalDocument
from app.models.security.user import User
from app.schemas.core.document_access import (
    DocumentAccessCreate,
    DocumentAccessPaginatedResponse,
    DocumentAccessRead,
)
from app.schemas.core.document_category import (
    DocumentCategoryCreate,
    DocumentCategoryPaginatedResponse,
    DocumentCategoryRead,
    DocumentCategoryUpdate,
)
from app.schemas.core.document_share import (
    DocumentShareCreate,
    DocumentSharePaginatedResponse,
    DocumentShareRead,
    DocumentShareUpdate,
)
from app.schemas.core.document_tag import (
    DocumentTagCreate,
    DocumentTagRead,
)
from app.schemas.core.document_version import (
    DocumentVersionCreate,
    DocumentVersionPaginatedResponse,
    DocumentVersionRead,
)
from app.schemas.core.medical_document import (
    MedicalDocumentCreate,
    MedicalDocumentPaginatedResponse,
    MedicalDocumentRead,
    MedicalDocumentUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.security.rbac import (
    get_patient_id_for_user,
    is_doctor,
    is_hospital_admin,
    is_patient,
    is_researcher,
    is_super_admin,
    verify_patient_access,
)
from app.services.audit import log_audit_event, log_patient_access_audit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Medical Document Management"])


# ── 1. Document Categories CRUD ───────────────────────────────────────────────

@router.post(
    "/categories",
    response_model=DocumentCategoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Document Category",
    description="Add a new category e.g. Discharge Summary, Referral Letter, Lab Reports.",
)
async def create_document_category(
    cat_in: DocumentCategoryCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "create"))],
) -> DocumentCategory:
    """Create document category."""
    user_id = current_user.id
    cat = DocumentCategory(
        name=cat_in.name,
        code=cat_in.code,
        description=cat_in.description,
        is_active=cat_in.is_active,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return cat


@router.get(
    "/categories",
    response_model=DocumentCategoryPaginatedResponse,
    summary="List Document Categories",
    description="List active document categories taxonomy.",
)
async def list_document_categories(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "read"))],
    is_active: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List document categories."""
    stmt = select(DocumentCategory).where(DocumentCategory.is_deleted == False)
    if is_active is not None:
        stmt = stmt.where(DocumentCategory.is_active == is_active)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(DocumentCategory.name.asc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


# ── 2. Medical Document Metadata CRUD ─────────────────────────────────────────

@router.post(
    "",
    response_model=MedicalDocumentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register Medical Document Metadata",
    description="Register metadata and storage file path reference for a medical document (PDF, Images, Word, Scanned Reports).",
)
async def create_medical_document(
    doc_in: MedicalDocumentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "create"))],
) -> MedicalDocument:
    """Register medical document."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot upload medical documents.",
        )
    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id or doc_in.patient_id != p_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Patients can only upload documents for their own profile.",
            )
    else:
        await verify_patient_access(current_user, doc_in.patient_id, db)

    user_id = current_user.id
    doc = MedicalDocument(
        document_number=doc_in.document_number,
        title=doc_in.title,
        patient_id=doc_in.patient_id,
        encounter_id=doc_in.encounter_id,
        category_id=doc_in.category_id,
        hospital_id=doc_in.hospital_id or getattr(raw_user, "hospital_id", None),
        author_id=doc_in.author_id or user_id,
        file_type=doc_in.file_type,
        mime_type=doc_in.mime_type,
        file_size_bytes=doc_in.file_size_bytes,
        file_path=doc_in.file_path,
        file_hash=doc_in.file_hash,
        current_version=doc_in.current_version,
        status=doc_in.status,
        confidentiality_level=doc_in.confidentiality_level,
        description=doc_in.description,
        notes=doc_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # Automatically log creation in DocumentVersion table
    version = DocumentVersion(
        document_id=doc.id,
        version_number=doc.current_version,
        file_path=doc.file_path,
        file_size_bytes=doc.file_size_bytes,
        mime_type=doc.mime_type,
        file_hash=doc.file_hash,
        change_summary="Initial document registration",
        created_by_id=user_id,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(version)
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="medical_document",
        resource_id=str(doc.id),
        details={"title": doc.title, "file_type": doc.file_type, "patient_id": str(doc.patient_id)},
    )
    return doc


@router.get(
    "",
    response_model=MedicalDocumentPaginatedResponse,
    summary="List Medical Documents",
    description="Filter and search medical documents with pagination.",
)
async def list_medical_documents(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    category_id: Optional[uuid.UUID] = Query(None, description="Filter by Category ID"),
    file_type: Optional[str] = Query(None, description="Filter by file type (pdf, image, word, scanned_report)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    confidentiality_level: Optional[str] = Query(None, description="Filter by confidentiality level"),
    search: Optional[str] = Query(None, description="Search by title or document_number"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List medical documents."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical medical documents.",
        )

    stmt = select(MedicalDocument).where(MedicalDocument.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "total_pages": 0}
        stmt = stmt.where(MedicalDocument.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        stmt = stmt.where(MedicalDocument.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(MedicalDocument.patient_id == patient_id)
    elif patient_id:
        stmt = stmt.where(MedicalDocument.patient_id == patient_id)

    if category_id:
        stmt = stmt.where(MedicalDocument.category_id == category_id)
    if file_type:
        stmt = stmt.where(MedicalDocument.file_type == file_type.lower().strip())
    if status:
        stmt = stmt.where(MedicalDocument.status == status.lower().strip())
    if confidentiality_level:
        stmt = stmt.where(MedicalDocument.confidentiality_level == confidentiality_level.lower().strip())
    if search:
        s = f"%{search.strip()}%"
        stmt = stmt.where(MedicalDocument.title.ilike(s) | MedicalDocument.document_number.ilike(s))

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = stmt.order_by(MedicalDocument.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get(
    "/{document_id}",
    response_model=MedicalDocumentRead,
    summary="Get Medical Document Details",
    description="Fetch document metadata by ID.",
)
async def get_medical_document(
    document_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "read"))],
) -> MedicalDocument:
    """Get medical document details."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical medical documents.",
        )

    stmt = select(MedicalDocument).where(MedicalDocument.id == document_id, MedicalDocument.is_deleted == False)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical document not found")

    if doc.patient_id:
        await verify_patient_access(current_user, doc.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=doc.patient_id,
                action="medical_document.read",
                details={"document_id": str(doc.id), "title": doc.title},
            )
        except Exception as exc:
            logger.debug("Document access audit notice: %s", exc)

    return doc


@router.put(
    "/{document_id}",
    response_model=MedicalDocumentRead,
    summary="Update Medical Document Metadata",
    description="Update metadata for a medical document.",
)
async def update_medical_document(
    document_id: uuid.UUID,
    doc_in: MedicalDocumentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "update"))],
) -> MedicalDocument:
    """Update medical document."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can update document metadata.",
        )

    stmt = select(MedicalDocument).where(MedicalDocument.id == document_id, MedicalDocument.is_deleted == False)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical document not found")

    if doc.patient_id:
        await verify_patient_access(current_user, doc.patient_id, db)

    user_id = current_user.id
    update_data = doc_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(doc, field, value)
    doc.updated_by = user_id
    doc.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(doc)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="medical_document",
        resource_id=str(doc.id),
        details={"title": doc.title},
    )
    return doc


# ── 3. Document Versions ──────────────────────────────────────────────────────

@router.post(
    "/{document_id}/versions",
    response_model=DocumentVersionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Document Version",
    description="Add a new version entry when a document file or content is updated.",
)
async def create_document_version(
    document_id: uuid.UUID,
    version_in: DocumentVersionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "update"))],
) -> DocumentVersion:
    """Create document version."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can upload document versions.",
        )

    stmt = select(MedicalDocument).where(MedicalDocument.id == document_id, MedicalDocument.is_deleted == False)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical document not found")

    if doc.patient_id:
        await verify_patient_access(current_user, doc.patient_id, db)

    user_id = current_user.id
    version = DocumentVersion(
        document_id=doc.id,
        version_number=version_in.version_number,
        file_path=version_in.file_path,
        file_size_bytes=version_in.file_size_bytes,
        mime_type=version_in.mime_type,
        file_hash=version_in.file_hash,
        change_summary=version_in.change_summary,
        created_by_id=user_id,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(version)
    
    # Update current version on header document
    if version.version_number > doc.current_version:
        doc.current_version = version.version_number
        doc.file_path = version.file_path
        doc.file_size_bytes = version.file_size_bytes
        doc.updated_by = user_id
        doc.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(version)
    return version


@router.get(
    "/{document_id}/versions",
    response_model=DocumentVersionPaginatedResponse,
    summary="List Document Versions",
    description="Get version history list for a document.",
)
async def list_document_versions(
    document_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "read"))],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List document versions."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical document versions.",
        )

    doc_stmt = select(MedicalDocument).where(MedicalDocument.id == document_id, MedicalDocument.is_deleted == False)
    doc = (await db.execute(doc_stmt)).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical document not found")

    if doc.patient_id:
        await verify_patient_access(current_user, doc.patient_id, db)

    stmt = select(DocumentVersion).where(DocumentVersion.document_id == document_id, DocumentVersion.is_deleted == False)
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = stmt.order_by(DocumentVersion.version_number.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


# ── 4. Document Access Audit Logs ──────────────────────────────────────────────

@router.post(
    "/{document_id}/access-logs",
    response_model=DocumentAccessRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record Document Access Audit Event",
    description="Record access events (view, download, print, share) for HIPAA audit compliance.",
)
async def record_document_access(
    document_id: uuid.UUID,
    access_in: DocumentAccessCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "read"))],
) -> DocumentAccess:
    """Record document access audit entry."""
    user_id = current_user.id
    access_log = DocumentAccess(
        document_id=document_id,
        user_id=access_in.user_id or user_id,
        access_type=access_in.access_type,
        accessed_at=access_in.accessed_at,
        ip_address=access_in.ip_address,
        user_agent=access_in.user_agent,
        notes=access_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(access_log)
    await db.commit()
    await db.refresh(access_log)
    return access_log


# ── 5. Document Shares ───────────────────────────────────────────────────────

@router.post(
    "/{document_id}/shares",
    response_model=DocumentShareRead,
    status_code=status.HTTP_201_CREATED,
    summary="Share Medical Document",
    description="Grant view/download permissions for a medical document to another practitioner or email.",
)
async def share_document(
    document_id: uuid.UUID,
    share_in: DocumentShareCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medical_document", "update"))],
) -> DocumentShare:
    """Grant document share authorization."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot share clinical documents.",
        )

    stmt = select(MedicalDocument).where(MedicalDocument.id == document_id, MedicalDocument.is_deleted == False)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical document not found")

    if doc.patient_id:
        await verify_patient_access(current_user, doc.patient_id, db)

    user_id = current_user.id
    share = DocumentShare(
        document_id=document_id,
        shared_by_id=share_in.shared_by_id or user_id,
        shared_with_user_id=share_in.shared_with_user_id,
        shared_with_email=share_in.shared_with_email,
        permission_level=share_in.permission_level,
        shared_at=share_in.shared_at,
        expires_at=share_in.expires_at,
        access_passcode=share_in.access_passcode,
        notes=share_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(share)
    await db.commit()
    await db.refresh(share)

    await log_audit_event(
        db,
        user_id=user_id,
        action="share",
        resource="medical_document",
        resource_id=str(document_id),
        details={"permission_level": share.permission_level, "shared_with_email": share.shared_with_email},
    )
    return share
