"""
Business logic services.

Each service encapsulates domain logic for a module and depends
on repositories and database sessions for data access.
"""

from app.services.audit import log_audit_event, log_patient_access_audit
from app.services.patient_service import PatientService, get_patient_service

__all__ = [
    "PatientService",
    "get_patient_service",
    "log_audit_event",
    "log_patient_access_audit",
]

