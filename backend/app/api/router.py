"""
Root API router.

Aggregates all versioned API routers and mounts them
under a common prefix.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.allergies_immunizations import (
    router as allergies_immunizations_router,
)
from app.api.v1.endpoints.appointments import router as appointments_router
from app.api.v1.endpoints.audit import router as audit_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.clinical_observations import (
    router as clinical_observations_router,
)
from app.api.v1.endpoints.clinical_validation import (
    router as clinical_validation_router,
)
from app.api.v1.endpoints.connectors import router as connectors_router
from app.api.v1.endpoints.departments import router as departments_router
from app.api.v1.endpoints.diagnoses import router as diagnoses_router
from app.api.v1.endpoints.document_classification import (
    router as document_classification_router,
)
from app.api.v1.endpoints.document_pipeline import (
    router as document_pipeline_router,
)
from app.api.v1.endpoints.encounters import router as encounters_router
from app.api.v1.endpoints.entity_extraction import (
    router as entity_extraction_router,
)
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.hospitals import router as hospitals_router
from app.api.v1.endpoints.imaging import router as imaging_router
from app.api.v1.endpoints.laboratory import router as laboratory_router
from app.api.v1.endpoints.medical_documents import (
    router as medical_documents_router,
)
from app.api.v1.endpoints.medical_records import (
    router as medical_records_router,
)
from app.api.v1.endpoints.mpi import router as mpi_router
from app.api.v1.endpoints.ocr import router as ocr_router
from app.api.v1.endpoints.organizations import router as organizations_router
from app.api.v1.endpoints.patients import router as patients_router
from app.api.v1.endpoints.pharmacy import router as pharmacy_router
from app.api.v1.endpoints.prescriptions import router as prescriptions_router
from app.api.v1.endpoints.prediction import router as prediction_router
from app.api.v1.endpoints.profile import router as profile_router
from app.api.v1.endpoints.research import router as research_router
from app.api.v1.endpoints.soap_notes import router as soap_notes_router
from app.api.v1.endpoints.structured_extraction import (
    router as structured_extraction_router,
)
from app.api.v1.endpoints.sync import router as sync_router
from app.api.v1.endpoints.timeline import router as timeline_router
from app.api.v1.endpoints.users import router as users_router

# ── Root router ──────────────────────────────────────────────
api_router = APIRouter()

# ── Health (accessible at /health & /health/details & /api/v1/health) ─
api_router.include_router(health_router)
api_router.include_router(health_router, prefix="/api/v1")

# ── v1 Authentication endpoints (/api/v1/auth) ───────────────
api_router.include_router(auth_router, prefix="/api/v1")

# ── v1 User Management endpoints (/api/v1/users) ─────────────
api_router.include_router(users_router, prefix="/api/v1")

# ── v1 User Profile endpoints (/api/v1/profile) ──────────────
api_router.include_router(profile_router, prefix="/api/v1")

# ── v1 Organization Management endpoints (/api/v1/organizations) ─
api_router.include_router(organizations_router, prefix="/api/v1")

# ── v1 Department Management endpoints (/api/v1/departments) ─────
api_router.include_router(departments_router, prefix="/api/v1")

# ── v1 Hospital Management endpoints (/api/v1/hospitals) ─────────
api_router.include_router(hospitals_router, prefix="/api/v1")

# ── v1 Patient Management endpoints (/api/v1/patients) ─────────
api_router.include_router(patients_router, prefix="/api/v1")

# ── v1 Master Patient Index / Matching endpoints (/api/v1/mpi) ───
api_router.include_router(mpi_router, prefix="/api/v1")

# ── v1 Patient Timeline endpoints (/api/v1/patients/{id}/timeline) ─
api_router.include_router(timeline_router, prefix="/api/v1")

# ── v1 Clinical Encounters endpoints (/api/v1/encounters) ────────
api_router.include_router(encounters_router, prefix="/api/v1")

# ── v1 SOAP Notes endpoints (/api/v1/soap-notes) ─────────────────
api_router.include_router(soap_notes_router, prefix="/api/v1")

# ── v1 Medical Records endpoints (/api/v1/medical-records) ──────
api_router.include_router(medical_records_router, prefix="/api/v1")

# ── v1 Diagnoses & Problem Lists endpoints (/api/v1/diagnoses, /api/v1/problem-lists) ─
api_router.include_router(diagnoses_router, prefix="/api/v1")

# ── v1 Allergies & Immunizations endpoints (/api/v1/allergies, /api/v1/immunizations) ──
api_router.include_router(allergies_immunizations_router, prefix="/api/v1")

# ── v1 Clinical Observations & Vital Signs endpoints (/api/v1/observations, /api/v1/vital-signs) ─
api_router.include_router(clinical_observations_router, prefix="/api/v1")

# ── v1 Appointments endpoints (/api/v1/appointments) ─────────────
api_router.include_router(appointments_router, prefix="/api/v1")

# ── v1 Connector Management endpoints (/api/v1/connectors) ───────
api_router.include_router(connectors_router, prefix="/api/v1")

# ── v1 Synchronization Operations endpoints (/api/v1/sync) ───────
api_router.include_router(sync_router, prefix="/api/v1")

# ── v1 Laboratory Management endpoints (/api/v1/laboratory) ──────
api_router.include_router(laboratory_router, prefix="/api/v1")

# ── v1 Pharmacy & Medication endpoints (/api/v1/pharmacy) ────────
api_router.include_router(pharmacy_router, prefix="/api/v1")

# ── v1 Prescriptions endpoints (/api/v1/prescriptions) ───────────
api_router.include_router(prescriptions_router, prefix="/api/v1")

# ── v1 Medical Documents endpoints (/api/v1/documents) ───────────
api_router.include_router(medical_documents_router, prefix="/api/v1")

# ── v1 Medical Imaging Metadata & RSNA AI (/api/v1/imaging & /api/imaging) ──────
api_router.include_router(imaging_router, prefix="/api/v1")
api_router.include_router(imaging_router, prefix="/api")

# ── v1 OCR Infrastructure endpoints (/api/v1/ocr) ────────────────
api_router.include_router(ocr_router, prefix="/api/v1")

# ── v1 Medical Document Classification endpoints (/api/v1/documents) ─
api_router.include_router(document_classification_router, prefix="/api/v1")

# ── v1 Medical Entity Extraction endpoints (/api/v1/entity-extraction) ─
api_router.include_router(entity_extraction_router, prefix="/api/v1")

# ── v1 Structured Medical Data Extraction endpoints (/api/v1/structured-extraction) ─
api_router.include_router(structured_extraction_router, prefix="/api/v1")

# ── v1 AI-Assisted Clinical Validation endpoints (/api/v1/clinical-validation) ─
api_router.include_router(clinical_validation_router, prefix="/api/v1")

# ── v1 Document Processing Pipeline endpoints (/api/v1/document-pipeline) ─
api_router.include_router(document_pipeline_router, prefix="/api/v1")

# ── v1 Audit & Privacy Compliance endpoints (/api/v1/audit) ──────
api_router.include_router(audit_router, prefix="/api/v1")

# ── v1 Research & Privacy Endpoints (/api/v1/research) ───────
api_router.include_router(research_router, prefix="/api/v1")

# ── AI Disease & Imaging Predictions (/predict, /api/v1/predict) ─
api_router.include_router(prediction_router)
api_router.include_router(prediction_router, prefix="/api/v1")



