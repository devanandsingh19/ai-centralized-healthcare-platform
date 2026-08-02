"""
Core schema Pydantic DTOs package.
"""

from app.schemas.core.encounter import (
    EncounterBase,
    EncounterCreate,
    EncounterRead,
    EncounterUpdate,
)
from app.schemas.core.encounter_participant import (
    EncounterParticipantBase,
    EncounterParticipantCreate,
    EncounterParticipantRead,
    EncounterParticipantUpdate,
)
from app.schemas.core.encounter_status import (
    EncounterStatusBase,
    EncounterStatusCreate,
    EncounterStatusRead,
    EncounterStatusUpdate,
)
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
from app.schemas.core.patient_address import (
    PatientAddressBase,
    PatientAddressCreate,
    PatientAddressRead,
)
from app.schemas.core.patient_alias import (
    PatientAliasBase,
    PatientAliasCreate,
    PatientAliasRead,
)
from app.schemas.core.patient_contact_info import (
    PatientContactInfoBase,
    PatientContactInfoCreate,
    PatientContactInfoRead,
)
from app.schemas.core.patient_demographic_metadata import (
    PatientDemographicMetadataBase,
    PatientDemographicMetadataCreate,
    PatientDemographicMetadataRead,
)
from app.schemas.core.patient_guardian import (
    PatientGuardianBase,
    PatientGuardianCreate,
    PatientGuardianRead,
)
from app.schemas.core.patient_identifier import (
    PatientIdentifierBase,
    PatientIdentifierCreate,
    PatientIdentifierRead,
)
from app.schemas.core.patient_matching import (
    CandidateMatch,
    DemographicQuery,
    MatchClassification,
    MatchingRuleConfig,
    MatchScoreBreakdown,
    PatientMatchRequest,
    PatientMatchResponse,
    PatientMergeRequest,
    PatientMergeResponse,
)
from app.schemas.core.patient_merge_history import (
    PatientMergeHistoryBase,
    PatientMergeHistoryCreate,
    PatientMergeHistoryRead,
)
from app.schemas.core.visit import (
    VisitBase,
    VisitCreate,
    VisitRead,
    VisitUpdate,
)
from app.schemas.core.visit_type import (
    VisitTypeBase,
    VisitTypeCreate,
    VisitTypeRead,
    VisitTypeUpdate,
)

__all__ = [
    "CandidateMatch",
    "DemographicQuery",
    "EncounterBase",
    "EncounterCreate",
    "EncounterParticipantBase",
    "EncounterParticipantCreate",
    "EncounterParticipantRead",
    "EncounterParticipantUpdate",
    "EncounterRead",
    "EncounterStatusBase",
    "EncounterStatusCreate",
    "EncounterStatusRead",
    "EncounterStatusUpdate",
    "EncounterUpdate",
    "MasterPatientIndexBase",
    "MasterPatientIndexCreate",
    "MasterPatientIndexRead",
    "MatchClassification",
    "MatchingRuleConfig",
    "MatchScoreBreakdown",
    "PatientAddressBase",
    "PatientAddressCreate",
    "PatientAddressRead",
    "PatientAliasBase",
    "PatientAliasCreate",
    "PatientAliasRead",
    "PatientBase",
    "PatientContactInfoBase",
    "PatientContactInfoCreate",
    "PatientContactInfoRead",
    "PatientCreate",
    "PatientDemographicMetadataBase",
    "PatientDemographicMetadataCreate",
    "PatientDemographicMetadataRead",
    "PatientGuardianBase",
    "PatientGuardianCreate",
    "PatientGuardianRead",
    "PatientIdentifierBase",
    "PatientIdentifierCreate",
    "PatientIdentifierRead",
    "PatientMatchRequest",
    "PatientMatchResponse",
    "PatientMergeHistoryBase",
    "PatientMergeHistoryCreate",
    "PatientMergeHistoryRead",
    "PatientMergeRequest",
    "PatientMergeResponse",
    "PatientPaginatedResponse",
    "PatientRead",
    "PatientUpdate",
    "VisitBase",
    "VisitCreate",
    "VisitRead",
    "VisitTypeBase",
    "VisitTypeCreate",
    "VisitTypeRead",
    "VisitTypeUpdate",
    "VisitUpdate",
]
