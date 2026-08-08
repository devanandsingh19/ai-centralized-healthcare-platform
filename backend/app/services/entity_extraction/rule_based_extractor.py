"""
Rule-Based Medical Entity Extractor Implementation.

Uses comprehensive regular expressions, clinical section patterns, and heuristic rules
to extract all 11 required medical entity types from unstructured text.
"""

from __future__ import annotations

import re

from app.models.ai.entity_extraction import EntityTypeEnum
from app.services.entity_extraction.base import BaseMedicalEntityExtractor, RawExtractedEntity


class RuleBasedEntityExtractor(BaseMedicalEntityExtractor):
    """Rule-based extractor for medical entities."""

    # Patterns for all 11 entity types
    PATIENT_NAME_PATTERNS = [
        r"(?:Patient\s*Name|Patient|Pt\.?|Name)\s*[\:\=]\s*([A-Za-z\s\.\,\'\-]+?)(?=\n|\,|\;|\bDOB|\bAge|\bSex|\bGender|\bMRN|\bDate|\bHospital|\bDr|\Z)",
        r"(?:Patient|Pt)\s+(?:is\s+a\s+)?([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})",
    ]

    HOSPITAL_NAME_PATTERNS = [
        r"(?:Hospital\s*Name|Hospital|Facility\s*Name|Facility|Clinic|Center)\s*[\:\=]\s*([A-Za-z0-9\s\.\,\'\-\&]+?)(?=\n|\,|\;|\bDoctor|\bDr|\bPatient|\bDate|\Z)",
        r"\b([A-Z][A-Za-z0-9\s\'\-]+(?:Hospital|Medical Center|Health Center|Clinic|Infirmary|Health System))\b",
    ]

    DOCTOR_NAME_PATTERNS = [
        r"(?:Doctor\s*Name|Doctor|Dr\.?|Physician|Attending|Provider)\s*[\:\=]\s*([A-Za-z\s\.\,\'\-]+?)(?=\n|\,|\;|\bPatient|\bDate|\bDept|\Z)",
        r"\b(Dr\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2}(?:\s*,?\s*(?:M\.?D\.?|D\.?O\.?|P\.?A\.?|N\.?P\.?))?)\b",
        r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2}\s*,\s*(?:M\.?D\.?|D\.?O\.?))\b",
    ]

    AGE_PATTERNS = [
        r"(?:Age|Patient\s*Age)\s*[\:\=]\s*(\d+\s*(?:years?|yrs?|y\/o|yo|months?|mos?|days?)?)\b",
        r"\b(\d{1,3}\s*(?:years?\s*old|y\/o|yr\s*old|yo))\b",
        r"\b(\d{1,3})\s*(?:year\s*old|y\/o|yo)\s+(?:male|female|man|woman|boy|girl|patient)\b",
    ]

    GENDER_PATTERNS = [
        r"(?:Gender|Sex)\s*[\:\=]\s*(Male|Female|Man|Woman|Boy|Girl|Other|Non-Binary|M|F)\b",
        r"\b\d{1,3}\s*(?:y\/o|yo|year\s*old)\s+(Male|Female|Man|Woman|Boy|Girl)\b",
        r"\b(Male|Female)\s+(?:patient|subject|individual)\b",
    ]

    DIAGNOSIS_PATTERNS = [
        r"(?:Diagnosis|Assessment|Impression|Primary\s*Diagnosis|Dx)\s*[\:\=]\s*([^\.\n]+(?:\([A-Z0-9\.]+\))?)",
        r"\b(ICD-10\s*[\:\=]?\s*[A-Z][0-9][0-9A-Z](\.[0-9A-Z]{1,4})?)\b",
        r"(?:Diagnosed\s+with|History\s+of)\s+([A-Za-z0-9\s\-\(\)\.\,]+?)(?=\n|\;|\bMedication|\bTreatment|\Z)",
    ]

    MEDICATIONS_PATTERNS = [
        r"(?:Medication|Medications|Rx|Prescription|Current\s*Meds)\s*[\:\=]\s*([^\.\n]+)",
        r"\b([A-Z][a-z0-9\-]+(?:\s+\d+\s*(?:mg|g|mcg|ml|units?))(?:\s+(?:qd|bid|tid|qid|daily|twice daily|po|prn))?)\b",
        r"\b((?:Amoxicillin|Lisinopril|Metformin|Atorvastatin|Levothyroxine|Amlodipine|Metoprolol|Omeprazole|Losartan|Albuterol|Gabapentin|Hydrochlorothiazide|Sertraline|Simvastatin|Ibuprofen|Acetaminophen|Aspirin)\s+\d+\s*(?:mg|mcg|g))",
    ]

    LABORATORY_VALUES_PATTERNS = [
        r"(?:Lab|Laboratory|Lab\s*Result|Labs)\s*[\:\=]\s*([^\.\n]+)",
        r"\b((?:HbA1c|Hemoglobin|WBC|RBC|Platelets|Glucose|Creatinine|BUN|Sodium|Potassium|Chloride|ALT|AST|Bilirubin|TSH|Cholesterol|Triglycerides)\s*[\:\=]\s*\d+(?:\.\d+)?\s*(?:[A-Za-z\%/\^\d]+)?)\b",
        r"\b([A-Za-z0-9\s\-]+?[\:\=]\s*\d+(?:\.\d+)?\s*(?:mg\/dL|g\/dL|mmol\/L|mEq\/L|\%|uL|x10\^\d))\b",
    ]

    VITAL_SIGNS_PATTERNS = [
        r"(?:Vitals|Vital\s*Signs)\s*[\:\=]\s*([^\.\n]+)",
        r"(?:BP|Blood\s*Pressure)\s*[\:\=]\s*(\d{2,3}\/\d{2,3}(?:\s*mmHg)?)",
        r"(?:HR|Heart\s*Rate|Pulse)\s*[\:\=]\s*(\d{2,3}(?:\s*bpm)?)",
        r"(?:Temp|Temperature)\s*[\:\=]\s*(\d{2,3}(?:\.\d+)?(?:\s*°?\s*[FC])?)",
        r"(?:SpO2|Oxygen\s*Saturation|O2\s*Sat)\s*[\:\=]\s*(\d{2,3}(?:\s*\%)?)",
        r"(?:RR|Respiratory\s*Rate)\s*[\:\=]\s*(\d{1,2}(?:\s*breaths?\/min)?)",
        r"\b(\d{2,3}\/\d{2,3}\s*mmHg)\b",
    ]

    DATES_PATTERNS = [
        r"(?:Date|DOB|Date\s*of\s*Birth|Admission\s*Date|Discharge\s*Date|Date\s*of\s*Service|DOS)\s*[\:\=]\s*([A-Za-z0-9\s\,\/\-]+?)(?=\n|\,|\;|\bTime|\bPatient|\Z)",
        r"\b(\d{4}\-\d{2}\-\d{2})\b",
        r"\b(\d{1,2}\/\d{1,2}\/\d{2,4})\b",
        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b",
    ]

    MEDICAL_RECORD_NUMBER_PATTERNS = [
        r"(?:MRN|Medical\s*Record\s*Number|Medical\s*Record\s*\#|Chart\s*\#|Chart\s*ID)\s*[\:\=]\s*([A-Za-z0-9\-]+)",
        r"\b(MRN-?[A-Z0-9]{4,12})\b",
    ]

    def extract(self, text: str) -> list[RawExtractedEntity]:
        """Perform regex rule-based extraction across all 11 entity types."""
        if not text:
            return []

        results: list[RawExtractedEntity] = []

        mapping = [
            (EntityTypeEnum.PATIENT_NAME, self.PATIENT_NAME_PATTERNS, 0.85),
            (EntityTypeEnum.HOSPITAL_NAME, self.HOSPITAL_NAME_PATTERNS, 0.85),
            (EntityTypeEnum.DOCTOR_NAME, self.DOCTOR_NAME_PATTERNS, 0.88),
            (EntityTypeEnum.AGE, self.AGE_PATTERNS, 0.90),
            (EntityTypeEnum.GENDER, self.GENDER_PATTERNS, 0.92),
            (EntityTypeEnum.DIAGNOSIS, self.DIAGNOSIS_PATTERNS, 0.82),
            (EntityTypeEnum.MEDICATIONS, self.MEDICATIONS_PATTERNS, 0.86),
            (EntityTypeEnum.LABORATORY_VALUES, self.LABORATORY_VALUES_PATTERNS, 0.88),
            (EntityTypeEnum.VITAL_SIGNS, self.VITAL_SIGNS_PATTERNS, 0.90),
            (EntityTypeEnum.DATES, self.DATES_PATTERNS, 0.92),
            (EntityTypeEnum.MEDICAL_RECORD_NUMBER, self.MEDICAL_RECORD_NUMBER_PATTERNS, 0.95),
        ]

        seen_spans = set()

        for entity_type, patterns, base_conf in mapping:
            for pattern in patterns:
                for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                    val = match.group(1) if match.lastindex and match.lastindex >= 1 else match.group(0)
                    val = val.strip(" :,;.-")
                    if not val or len(val) < 1:
                        continue

                    span = (entity_type.value, match.start(), match.end())
                    if span in seen_spans:
                        continue
                    seen_spans.add(span)

                    # Calculate confidence score
                    conf = base_conf
                    if len(val) > 2:
                        conf = min(0.99, conf + 0.03)

                    results.append(
                        RawExtractedEntity(
                            entity_type=entity_type,
                            raw_value=val,
                            confidence_score=round(conf, 2),
                            start_char=match.start(),
                            end_char=match.end(),
                            metadata={"pattern_used": pattern},
                        )
                    )

        return results
