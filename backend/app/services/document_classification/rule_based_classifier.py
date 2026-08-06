"""
Rule-Based Document Classifier Implementation.

Categorizes medical documents using weighted keyword dictionaries, regex pattern matching,
structural clinical signatures, and header metadata extraction.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Sequence

from app.schemas.document.classification import (
    ClassificationResult,
    DocumentCategoryEnum,
    ExtractedHeaderMetadata,
    RuleMatchDetail,
)
from app.services.document_classification.base import AbstractDocumentClassifier

logger = logging.getLogger(__name__)


# Rule patterns and weights for medical document categories
CATEGORY_RULES: dict[DocumentCategoryEnum, dict[str, Any]] = {
    DocumentCategoryEnum.PRESCRIPTION: {
        "title_patterns": [r"\bprescription\b", r"\brx\b", r"\bpharmacy order\b"],
        "keywords": ["rx", "prescription", "dispense", "refills", "dosage", "tablet", "capsule", "sig:", "take 1", "mg", "ml", "prescriber", "pharmacy"],
        "regex_patterns": [r"\brx\b", r"\bdispense\b", r"\brefills?:\s*\d+", r"\bdosage\b", r"\btake\s+\d+"],
        "weight": 1.2,
    },
    DocumentCategoryEnum.LAB_REPORT: {
        "title_patterns": [r"\blab(?:oratory)? report\b", r"\blab results?\b", r"\btest report\b"],
        "keywords": ["laboratory", "lab result", "specimen", "reference range", "blood test", "cbc", "hba1c", "glucose", "panel", "unit", "flag", "high", "low", "normal range"],
        "regex_patterns": [r"\breference range\b", r"\bspecimen\b", r"\blaboratory\b", r"\bmg/dl\b", r"\bmmol/l\b", r"\bref\s*range\b"],
        "weight": 1.2,
    },
    DocumentCategoryEnum.DISCHARGE_SUMMARY: {
        "title_patterns": [r"\bdischarge summary\b", r"\bdischarge report\b", r"\bhospital discharge\b"],
        "keywords": ["discharge summary", "admission date", "discharge date", "hospital course", "discharge diagnosis", "condition at discharge", "discharge instructions", "admitting physician"],
        "regex_patterns": [r"\bdischarge summary\b", r"\badmission date\b", r"\bdischarge date\b", r"\bdischarge condition\b"],
        "weight": 1.3,
    },
    DocumentCategoryEnum.REFERRAL_LETTER: {
        "title_patterns": [r"\breferral letter\b", r"\bconsultation request\b", r"\breferral note\b"],
        "keywords": ["referral letter", "dear doctor", "referring physician", "reason for referral", "referred to", "consultation request", "thank you for seeing"],
        "regex_patterns": [r"\breferral letter\b", r"\breferring physician\b", r"\breason for referral\b", r"\bdear dr\b"],
        "weight": 1.25,
    },
    DocumentCategoryEnum.RADIOLOGY_REPORT: {
        "title_patterns": [r"\bradiology report\b", r"\bimaging report\b", r"\bx-ray report\b", r"\bct report\b", r"\bmri report\b"],
        "keywords": ["radiology report", "x-ray", "chest x-ray", "ct scan", "mri", "ultrasound", "findings", "impression", "imaging study", "radiologist", "technique", "comparison"],
        "regex_patterns": [r"\bradiology report\b", r"\bfindings:\b", r"\bimpression:\b", r"\bx-ray\b", r"\bct scan\b", r"\bmri\b"],
        "weight": 1.3,
    },
    DocumentCategoryEnum.CLINICAL_NOTE: {
        "title_patterns": [r"\bclinical note\b", r"\bprogress note\b", r"\bsoap note\b", r"\bphysician note\b"],
        "keywords": ["clinical note", "progress note", "soap", "subjective", "objective", "assessment", "plan", "chief complaint", "history of present illness", "physical exam"],
        "regex_patterns": [r"\bprogress note\b", r"\bchief complaint\b", r"\bhistory of present illness\b", r"\bsoap\b"],
        "weight": 1.1,
    },
    DocumentCategoryEnum.INSURANCE_DOCUMENT: {
        "title_patterns": [r"\binsurance document\b", r"\bexplanation of benefits\b", r"\beob\b", r"\bcoverage summary\b"],
        "keywords": ["insurance", "policy number", "claim number", "coverage", "subscriber", "payer", "explanation of benefits", "eob", "copay", "deductible", "prior authorization", "member id"],
        "regex_patterns": [r"\bpolicy number\b", r"\bexplanation of benefits\b", r"\bprior authorization\b", r"\bcopay\b", r"\bclaim number\b"],
        "weight": 1.2,
    },
}


class RuleBasedDocumentClassifier(AbstractDocumentClassifier):
    """Rule-based clinical document classification engine."""

    @property
    def name(self) -> str:
        return "rule_based"

    async def classify_text(self, text: str) -> ClassificationResult:
        """Classify document text using weighted rules and extract header metadata."""
        start_time = time.time()
        text_clean = text.strip()
        text_lower = text_clean.lower()

        if not text_lower:
            return ClassificationResult(
                classified_category=DocumentCategoryEnum.UNKNOWN,
                confidence_score=0.0,
                classifier_used=self.name,
                extracted_metadata=ExtractedHeaderMetadata(),
                rule_matches=[],
                processing_time_seconds=round(time.time() - start_time, 4),
            )

        scores: dict[DocumentCategoryEnum, float] = {}
        rule_matches_map: dict[DocumentCategoryEnum, RuleMatchDetail] = {}

        for cat, rules in CATEGORY_RULES.items():
            cat_score = 0.0
            matched_terms: list[str] = []

            # 1. Header/Title Matches (High weight = +4.0)
            first_lines = "\n".join(text_lower.splitlines()[:5])
            for pat in rules["title_patterns"]:
                if re.search(pat, first_lines):
                    cat_score += 4.0
                    matched_terms.append(f"Title pattern: {pat}")

            # 2. Keyword Frequency Matches (+0.5 per unique match)
            for kw in rules["keywords"]:
                if kw in text_lower:
                    cat_score += 0.5
                    matched_terms.append(f"Keyword: '{kw}'")

            # 3. Regex Pattern Matches (+1.5 per pattern)
            for pat in rules["regex_patterns"]:
                if re.search(pat, text_lower):
                    cat_score += 1.5
                    matched_terms.append(f"Regex match: {pat}")

            # Apply category weight
            final_score = cat_score * rules.get("weight", 1.0)
            scores[cat] = final_score
            if matched_terms:
                rule_matches_map[cat] = RuleMatchDetail(
                    category=cat,
                    matched_terms=matched_terms,
                    score_contribution=round(final_score, 2),
                )

        # Determine winner
        best_cat = max(scores, key=scores.get) if scores else DocumentCategoryEnum.UNKNOWN
        best_score = scores.get(best_cat, 0.0)

        # Normalize score into confidence (0.0 to 1.0)
        confidence = min(round(best_score / 12.0, 2), 0.99) if best_score > 0 else 0.0

        # If score is too low, fallback to UNKNOWN
        if confidence < 0.25:
            best_cat = DocumentCategoryEnum.UNKNOWN
            confidence = 0.0

        # Extract Header Metadata
        extracted_meta = self._extract_header_metadata(text_clean)

        processing_time = round(time.time() - start_time, 4)

        return ClassificationResult(
            classified_category=best_cat,
            confidence_score=confidence,
            classifier_used=self.name,
            extracted_metadata=extracted_meta,
            rule_matches=list(rule_matches_map.values()),
            processing_time_seconds=processing_time,
        )

    def _extract_header_metadata(self, text: str) -> ExtractedHeaderMetadata:
        """Extract basic document header metadata (title, date, facility, author)."""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        title = lines[0] if lines else None

        # Extract Date (YYYY-MM-DD or MM/DD/YYYY)
        date_match = re.search(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b", text)
        doc_date = date_match.group(1) if date_match else None

        # Extract Facility Name (Hospital, Clinic, Center)
        facility = None
        for line in lines:
            fac_m = re.search(r"\b([A-Z][A-Za-z\s]+(?:Hospital|Clinic|Medical Center|Health Center|Laboratory))\b", line)
            if fac_m:
                matched_name = fac_m.group(1).strip()
                if "report" not in line.lower():
                    facility = matched_name
                    break
                elif not facility:
                    facility = matched_name

        # Extract Author / Physician Name (Dr. John Smith, MD)
        author_match = re.search(r"(Dr\.\s+[A-Z][a-z]+\s+[A-Z][a-z]+|[A-Z][a-z]+\s+[A-Z][a-z]+,\s*M\.?D\.?)", text)
        author = author_match.group(1).strip() if author_match else None

        # Extract Patient Identifier (Patient: Jane Doe)
        patient_match = re.search(r"Patient(?:\s+Name)?:\s*([A-Za-z\s]+)", text, re.IGNORECASE)
        patient_id = patient_match.group(1).strip() if patient_match else None

        return ExtractedHeaderMetadata(
            document_title=title[:200] if title else None,
            document_date=doc_date,
            facility_name=facility,
            author_name=author,
            patient_identifier=patient_id,
            language="en",
        )
