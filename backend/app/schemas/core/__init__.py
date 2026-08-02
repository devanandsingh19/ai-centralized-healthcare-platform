"""
Core schema Pydantic DTOs package.
"""

from app.schemas.core.allergy import (
    AllergyBase,
    AllergyCreate,
    AllergyPaginatedResponse,
    AllergyRead,
    AllergyUpdate,
)
from app.schemas.core.allergy_reaction import (
    AllergyReactionBase,
    AllergyReactionCreate,
    AllergyReactionRead,
    AllergyReactionUpdate,
)
from app.schemas.core.appointment import (
    AppointmentBase,
    AppointmentCreate,
    AppointmentPaginatedResponse,
    AppointmentRead,
    AppointmentUpdate,
)
from app.schemas.core.appointment_reminder import (
    AppointmentReminderBase,
    AppointmentReminderCreate,
    AppointmentReminderRead,
    AppointmentReminderUpdate,
)
from app.schemas.core.appointment_status import (
    AppointmentStatusBase,
    AppointmentStatusCreate,
    AppointmentStatusRead,
    AppointmentStatusUpdate,
)
from app.schemas.core.appointment_type import (
    AppointmentTypeBase,
    AppointmentTypeCreate,
    AppointmentTypeRead,
    AppointmentTypeUpdate,
)
from app.schemas.core.assessment import (
    AssessmentBase,
    AssessmentCreate,
    AssessmentRead,
    AssessmentUpdate,
)
from app.schemas.core.chief_complaint import (
    ChiefComplaintBase,
    ChiefComplaintCreate,
    ChiefComplaintRead,
    ChiefComplaintUpdate,
)
from app.schemas.core.clinical_note import (
    ClinicalNoteBase,
    ClinicalNoteCreate,
    ClinicalNoteRead,
    ClinicalNoteUpdate,
)
from app.schemas.core.critical_value import (
    CriticalValueBase,
    CriticalValueCreate,
    CriticalValueRead,
    CriticalValueUpdate,
)
from app.schemas.core.diagnosis import (
    DiagnosisBase,
    DiagnosisCreate,
    DiagnosisPaginatedResponse,
    DiagnosisRead,
    DiagnosisUpdate,
)
from app.schemas.core.diagnosis_category import (
    DiagnosisCategoryBase,
    DiagnosisCategoryCreate,
    DiagnosisCategoryRead,
    DiagnosisCategoryUpdate,
)
from app.schemas.core.diagnosis_history import (
    DiagnosisHistoryBase,
    DiagnosisHistoryCreate,
    DiagnosisHistoryRead,
)
from app.schemas.core.encounter import (
    EncounterBase,
    EncounterCreate,
    EncounterPaginatedResponse,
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
from app.schemas.core.family_history import (
    FamilyHistoryBase,
    FamilyHistoryCreate,
    FamilyHistoryRead,
    FamilyHistoryUpdate,
)
from app.schemas.core.history_of_present_illness import (
    HistoryOfPresentIllnessBase,
    HistoryOfPresentIllnessCreate,
    HistoryOfPresentIllnessRead,
    HistoryOfPresentIllnessUpdate,
)
from app.schemas.core.immunization import (
    ImmunizationBase,
    ImmunizationCreate,
    ImmunizationPaginatedResponse,
    ImmunizationRead,
    ImmunizationUpdate,
)
from app.schemas.core.immunization_history import (
    ImmunizationHistoryBase,
    ImmunizationHistoryCreate,
    ImmunizationHistoryRead,
)
from app.schemas.core.lab_result import (
    LabResultBase,
    LabResultCreate,
    LabResultPaginatedResponse,
    LabResultRead,
    LabResultUpdate,
)
from app.schemas.core.lab_result_item import (
    LabResultItemBase,
    LabResultItemCreate,
    LabResultItemRead,
    LabResultItemUpdate,
)
from app.schemas.core.laboratory import (
    LaboratoryBase,
    LaboratoryCreate,
    LaboratoryPaginatedResponse,
    LaboratoryRead,
    LaboratoryUpdate,
)
from app.schemas.core.laboratory_category import (
    LaboratoryCategoryBase,
    LaboratoryCategoryCreate,
    LaboratoryCategoryPaginatedResponse,
    LaboratoryCategoryRead,
    LaboratoryCategoryUpdate,
)
from app.schemas.core.laboratory_department import (
    LaboratoryDepartmentBase,
    LaboratoryDepartmentCreate,
    LaboratoryDepartmentPaginatedResponse,
    LaboratoryDepartmentRead,
    LaboratoryDepartmentUpdate,
)
from app.schemas.core.laboratory_order import (
    LaboratoryOrderBase,
    LaboratoryOrderCreate,
    LaboratoryOrderPaginatedResponse,
    LaboratoryOrderRead,
    LaboratoryOrderUpdate,
)
from app.schemas.core.laboratory_order_item import (
    LaboratoryOrderItemBase,
    LaboratoryOrderItemCreate,
    LaboratoryOrderItemRead,
    LaboratoryOrderItemUpdate,
)
from app.schemas.core.laboratory_test import (
    LaboratoryTestBase,
    LaboratoryTestCreate,
    LaboratoryTestPaginatedResponse,
    LaboratoryTestRead,
    LaboratoryTestUpdate,
)
from app.schemas.core.master_patient_index import (
    MasterPatientIndexBase,
    MasterPatientIndexCreate,
    MasterPatientIndexRead,
)
from app.schemas.core.medical_record import (
    MedicalRecordBase,
    MedicalRecordCreate,
    MedicalRecordPaginatedResponse,
    MedicalRecordRead,
    MedicalRecordUpdate,
)
from app.schemas.core.medication import (
    MedicationBase,
    MedicationCreate,
    MedicationPaginatedResponse,
    MedicationRead,
    MedicationUpdate,
)
from app.schemas.core.medication_category import (
    MedicationCategoryBase,
    MedicationCategoryCreate,
    MedicationCategoryPaginatedResponse,
    MedicationCategoryRead,
    MedicationCategoryUpdate,
)
from app.schemas.core.medication_frequency import (
    MedicationFrequencyBase,
    MedicationFrequencyCreate,
    MedicationFrequencyRead,
    MedicationFrequencyUpdate,
)
from app.schemas.core.medication_instruction import (
    MedicationInstructionBase,
    MedicationInstructionCreate,
    MedicationInstructionRead,
    MedicationInstructionUpdate,
)
from app.schemas.core.medication_route import (
    MedicationRouteBase,
    MedicationRouteCreate,
    MedicationRouteRead,
    MedicationRouteUpdate,
)
from app.schemas.core.observation import (
    ObservationBase,
    ObservationCreate,
    ObservationPaginatedResponse,
    ObservationRead,
    ObservationUpdate,
)
from app.schemas.core.observation_category import (
    ObservationCategoryBase,
    ObservationCategoryCreate,
    ObservationCategoryRead,
    ObservationCategoryUpdate,
)
from app.schemas.core.observation_reference_range import (
    ObservationReferenceRangeBase,
    ObservationReferenceRangeCreate,
    ObservationReferenceRangeRead,
    ObservationReferenceRangeUpdate,
)
from app.schemas.core.past_medical_history import (
    PastMedicalHistoryBase,
    PastMedicalHistoryCreate,
    PastMedicalHistoryRead,
    PastMedicalHistoryUpdate,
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
from app.schemas.core.plan import (
    PlanBase,
    PlanCreate,
    PlanRead,
    PlanUpdate,
)
from app.schemas.core.prescription import (
    PrescriptionBase,
    PrescriptionCreate,
    PrescriptionPaginatedResponse,
    PrescriptionRead,
    PrescriptionUpdate,
)
from app.schemas.core.prescription_item import (
    PrescriptionItemBase,
    PrescriptionItemCreate,
    PrescriptionItemRead,
    PrescriptionItemUpdate,
)
from app.schemas.core.problem_list import (
    ProblemListBase,
    ProblemListCreate,
    ProblemListPaginatedResponse,
    ProblemListRead,
    ProblemListUpdate,
)
from app.schemas.core.reference_range import (
    ReferenceRangeBase,
    ReferenceRangeCreate,
    ReferenceRangeRead,
    ReferenceRangeUpdate,
)
from app.schemas.core.result_attachment import (
    ResultAttachmentBase,
    ResultAttachmentCreate,
    ResultAttachmentRead,
    ResultAttachmentUpdate,
)
from app.schemas.core.result_verification import (
    ResultVerificationBase,
    ResultVerificationCreate,
    ResultVerificationRead,
    ResultVerificationUpdate,
)
from app.schemas.core.soap_note import (
    SOAPNoteBase,
    SOAPNoteCreate,
    SOAPNoteRead,
    SOAPNoteUpdate,
)
from app.schemas.core.social_history import (
    SocialHistoryBase,
    SocialHistoryCreate,
    SocialHistoryRead,
    SocialHistoryUpdate,
)
from app.schemas.core.vaccine import (
    VaccineBase,
    VaccineCreate,
    VaccineRead,
    VaccineUpdate,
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
from app.schemas.core.vital_signs import (
    VitalSignsBase,
    VitalSignsCreate,
    VitalSignsPaginatedResponse,
    VitalSignsRead,
    VitalSignsUpdate,
)

__all__ = [
    "AllergyBase",
    "AllergyCreate",
    "AllergyPaginatedResponse",
    "AllergyReactionBase",
    "AllergyReactionCreate",
    "AllergyReactionRead",
    "AllergyReactionUpdate",
    "AllergyRead",
    "AllergyUpdate",
    "AppointmentBase",
    "AppointmentCreate",
    "AppointmentPaginatedResponse",
    "AppointmentRead",
    "AppointmentReminderBase",
    "AppointmentReminderCreate",
    "AppointmentReminderRead",
    "AppointmentReminderUpdate",
    "AppointmentStatusBase",
    "AppointmentStatusCreate",
    "AppointmentStatusRead",
    "AppointmentStatusUpdate",
    "AppointmentTypeBase",
    "AppointmentTypeCreate",
    "AppointmentTypeRead",
    "AppointmentTypeUpdate",
    "AppointmentUpdate",
    "AssessmentBase",
    "AssessmentCreate",
    "AssessmentRead",
    "AssessmentUpdate",
    "CandidateMatch",
    "ChiefComplaintBase",
    "ChiefComplaintCreate",
    "ChiefComplaintRead",
    "ChiefComplaintUpdate",
    "ClinicalNoteBase",
    "ClinicalNoteCreate",
    "ClinicalNoteRead",
    "ClinicalNoteUpdate",
    "CriticalValueBase",
    "CriticalValueCreate",
    "CriticalValueRead",
    "CriticalValueUpdate",
    "DemographicQuery",
    "DiagnosisBase",
    "DiagnosisCategoryBase",
    "DiagnosisCategoryCreate",
    "DiagnosisCategoryRead",
    "DiagnosisCategoryUpdate",
    "DiagnosisCreate",
    "DiagnosisHistoryBase",
    "DiagnosisHistoryCreate",
    "DiagnosisHistoryRead",
    "DiagnosisPaginatedResponse",
    "DiagnosisRead",
    "DiagnosisUpdate",
    "EncounterBase",
    "EncounterCreate",
    "EncounterPaginatedResponse",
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
    "FamilyHistoryBase",
    "FamilyHistoryCreate",
    "FamilyHistoryRead",
    "FamilyHistoryUpdate",
    "HistoryOfPresentIllnessBase",
    "HistoryOfPresentIllnessCreate",
    "HistoryOfPresentIllnessRead",
    "HistoryOfPresentIllnessUpdate",
    "ImmunizationBase",
    "ImmunizationCreate",
    "ImmunizationHistoryBase",
    "ImmunizationHistoryCreate",
    "ImmunizationHistoryRead",
    "ImmunizationPaginatedResponse",
    "ImmunizationRead",
    "ImmunizationUpdate",
    "LabResultBase",
    "LabResultCreate",
    "LabResultItemBase",
    "LabResultItemCreate",
    "LabResultItemRead",
    "LabResultItemUpdate",
    "LabResultPaginatedResponse",
    "LabResultRead",
    "LabResultUpdate",
    "LaboratoryBase",
    "LaboratoryCategoryBase",
    "LaboratoryCategoryCreate",
    "LaboratoryCategoryPaginatedResponse",
    "LaboratoryCategoryRead",
    "LaboratoryCategoryUpdate",
    "LaboratoryCreate",
    "LaboratoryDepartmentBase",
    "LaboratoryDepartmentCreate",
    "LaboratoryDepartmentPaginatedResponse",
    "LaboratoryDepartmentRead",
    "LaboratoryDepartmentUpdate",
    "LaboratoryOrderBase",
    "LaboratoryOrderCreate",
    "LaboratoryOrderItemBase",
    "LaboratoryOrderItemCreate",
    "LaboratoryOrderItemRead",
    "LaboratoryOrderItemUpdate",
    "LaboratoryOrderPaginatedResponse",
    "LaboratoryOrderRead",
    "LaboratoryOrderUpdate",
    "LaboratoryPaginatedResponse",
    "LaboratoryRead",
    "LaboratoryTestBase",
    "LaboratoryTestCreate",
    "LaboratoryTestPaginatedResponse",
    "LaboratoryTestRead",
    "LaboratoryTestUpdate",
    "LaboratoryUpdate",
    "MasterPatientIndexBase",
    "MasterPatientIndexCreate",
    "MasterPatientIndexRead",
    "MatchClassification",
    "MatchScoreBreakdown",
    "MatchingRuleConfig",
    "MedicalRecordBase",
    "MedicalRecordCreate",
    "MedicalRecordPaginatedResponse",
    "MedicalRecordRead",
    "MedicalRecordUpdate",
    "MedicationBase",
    "MedicationCategoryBase",
    "MedicationCategoryCreate",
    "MedicationCategoryPaginatedResponse",
    "MedicationCategoryRead",
    "MedicationCategoryUpdate",
    "MedicationCreate",
    "MedicationFrequencyBase",
    "MedicationFrequencyCreate",
    "MedicationFrequencyRead",
    "MedicationFrequencyUpdate",
    "MedicationInstructionBase",
    "MedicationInstructionCreate",
    "MedicationInstructionRead",
    "MedicationInstructionUpdate",
    "MedicationPaginatedResponse",
    "MedicationRead",
    "MedicationRouteBase",
    "MedicationRouteCreate",
    "MedicationRouteRead",
    "MedicationRouteUpdate",
    "MedicationUpdate",
    "ObservationBase",
    "ObservationCategoryBase",
    "ObservationCategoryCreate",
    "ObservationCategoryRead",
    "ObservationCategoryUpdate",
    "ObservationCreate",
    "ObservationPaginatedResponse",
    "ObservationRead",
    "ObservationReferenceRangeBase",
    "ObservationReferenceRangeCreate",
    "ObservationReferenceRangeRead",
    "ObservationReferenceRangeUpdate",
    "ObservationUpdate",
    "PastMedicalHistoryBase",
    "PastMedicalHistoryCreate",
    "PastMedicalHistoryRead",
    "PastMedicalHistoryUpdate",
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
    "PlanBase",
    "PlanCreate",
    "PlanRead",
    "PlanUpdate",
    "PrescriptionBase",
    "PrescriptionCreate",
    "PrescriptionItemBase",
    "PrescriptionItemCreate",
    "PrescriptionItemRead",
    "PrescriptionItemUpdate",
    "PrescriptionPaginatedResponse",
    "PrescriptionRead",
    "PrescriptionUpdate",
    "ProblemListBase",
    "ProblemListCreate",
    "ProblemListPaginatedResponse",
    "ProblemListRead",
    "ProblemListUpdate",
    "ReferenceRangeBase",
    "ReferenceRangeCreate",
    "ReferenceRangeRead",
    "ReferenceRangeUpdate",
    "ResultAttachmentBase",
    "ResultAttachmentCreate",
    "ResultAttachmentRead",
    "ResultAttachmentUpdate",
    "ResultVerificationBase",
    "ResultVerificationCreate",
    "ResultVerificationRead",
    "ResultVerificationUpdate",
    "SOAPNoteBase",
    "SOAPNoteCreate",
    "SOAPNoteRead",
    "SOAPNoteUpdate",
    "SocialHistoryBase",
    "SocialHistoryCreate",
    "SocialHistoryRead",
    "SocialHistoryUpdate",
    "VaccineBase",
    "VaccineCreate",
    "VaccineRead",
    "VaccineUpdate",
    "VisitBase",
    "VisitCreate",
    "VisitRead",
    "VisitTypeBase",
    "VisitTypeCreate",
    "VisitTypeRead",
    "VisitTypeUpdate",
    "VisitUpdate",
    "VitalSignsBase",
    "VitalSignsCreate",
    "VitalSignsPaginatedResponse",
    "VitalSignsRead",
    "VitalSignsUpdate",
]
