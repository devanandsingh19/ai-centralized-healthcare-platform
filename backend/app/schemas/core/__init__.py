"""
Core schema Pydantic DTOs package.
"""

from app.schemas.core.master_patient_index import (
    MasterPatientIndexBase,
    MasterPatientIndexCreate,
    MasterPatientIndexRead,
)
from app.schemas.core.patient import (
    PatientBase,
    PatientCreate,
    PatientPaginatedResponse,
    PatientRead,
    PatientUpdate,
)
from app.schemas.core.patient_alias import (
    PatientAliasBase,
    PatientAliasCreate,
    PatientAliasRead,
)
from app.schemas.core.patient_identifier import (
    PatientIdentifierBase,
    PatientIdentifierCreate,
    PatientIdentifierRead,
)
from app.schemas.core.patient_merge_history import (
    PatientMergeHistoryBase,
    PatientMergeHistoryCreate,
    PatientMergeHistoryRead,
)

__all__ = [
    "MasterPatientIndexBase",
    "MasterPatientIndexCreate",
    "MasterPatientIndexRead",
    "PatientAliasBase",
    "PatientAliasCreate",
    "PatientAliasRead",
    "PatientBase",
    "PatientCreate",
    "PatientIdentifierBase",
    "PatientIdentifierCreate",
    "PatientIdentifierRead",
    "PatientMergeHistoryBase",
    "PatientMergeHistoryCreate",
    "PatientMergeHistoryRead",
    "PatientPaginatedResponse",
    "PatientRead",
    "PatientUpdate",
]
