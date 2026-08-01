"""
Patient Matching Engine & Service for Master Patient Index (MPI).

Provides configurable deterministic and probabilistic (fuzzy/phonetic) demographic matching
algorithms to detect duplicate patient records across connected healthcare systems.

IMPORTANT: Matching logic is strictly non-mutating and candidate results require
explicit human operator approval prior to executing record merges.
"""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from typing import Any, Optional, Sequence, Union

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, joinedload

from app.models.core.master_patient_index import MasterPatientIndex
from app.models.core.patient import Patient
from app.models.core.patient_identifier import PatientIdentifier
from app.models.core.patient_merge_history import PatientMergeHistory
from app.schemas.core.patient_matching import (
    CandidateMatch,
    ConflictField,
    DemographicQuery,
    DuplicateDetectionRequest,
    DuplicateDetectionResponse,
    DuplicateSuggestion,
    MatchClassification,
    MatchingRuleConfig,
    MatchScoreBreakdown,
    PatientMatchResponse,
    PatientMergeRequest,
    PatientUnmergeRequest,
    PatientUnmergeResponse,
)
from app.services.audit import log_audit_event


def _normalize_string(val: Optional[str]) -> str:
    """Normalize string by trimming whitespace and converting to lowercase."""
    if not val:
        return ""
    return val.strip().lower()


def _normalize_digits(val: Optional[str]) -> str:
    """Extract numeric digits only from input string."""
    if not val:
        return ""
    return re.sub(r"\D", "", val)


def _soundex(name: Optional[str]) -> str:
    """
    Generate standard 4-character Soundex phonetic code for a name.
    """
    if not name:
        return ""
    cleaned = re.sub(r"[^A-Za-z]", "", name.upper())
    if not cleaned:
        return ""

    first_letter = cleaned[0]

    # Soundex digit mapping
    mapping = {
        "B": "1", "F": "1", "P": "1", "V": "1",
        "C": "2", "G": "2", "J": "2", "K": "2", "Q": "2", "S": "2", "X": "2", "Z": "2",
        "D": "3", "T": "3",
        "L": "4",
        "M": "5", "N": "5",
        "R": "6",
    }

    codes = [first_letter]
    last_code = mapping.get(first_letter, "")

    for char in cleaned[1:]:
        code = mapping.get(char, "")
        if code:
            if code != last_code:
                codes.append(code)
                last_code = code
        else:
            if char not in ("H", "W"):
                last_code = ""

    soundex_str = "".join(codes)
    # Pad or truncate to length 4
    soundex_str = (soundex_str + "0000")[:4]
    return soundex_str


def _string_similarity(str1: str, str2: str, enable_fuzzy: bool = True) -> float:
    """
    Calculate similarity ratio between two strings (0.0 to 1.0).
    """
    s1 = _normalize_string(str1)
    s2 = _normalize_string(str2)

    if not s1 or not s2:
        return 0.0
    if s1 == s2:
        return 1.0

    if not enable_fuzzy:
        return 0.0

    return SequenceMatcher(None, s1, s2).ratio()


def detect_patient_conflicts(target: Patient, source: Patient) -> list[ConflictField]:
    """
    Detect demographic field mismatches between target and source patient profiles.
    """
    conflicts: list[ConflictField] = []

    def _check(field_name: str, target_val: Any, source_val: Any) -> None:
        if target_val and source_val:
            s_tar = str(target_val).strip().lower()
            s_src = str(source_val).strip().lower()
            if s_tar != s_src:
                conflicts.append(
                    ConflictField(
                        field_name=field_name,
                        target_value=str(target_val),
                        source_value=str(source_val),
                    )
                )

    _check("first_name", target.first_name, source.first_name)
    _check("last_name", target.last_name, source.last_name)
    _check("date_of_birth", target.date_of_birth, source.date_of_birth)
    _check("gender", target.gender, source.gender)
    _check("national_id", target.national_id, source.national_id)
    _check("phone", target.phone, source.phone)
    _check("email", target.email, source.email)
    _check("blood_group", target.blood_group, source.blood_group)

    return conflicts


class PatientMatchingEngine:
    """
    Core demographic matching engine with configurable rules, weights, and thresholds.
    """

    def __init__(self, config: Optional[MatchingRuleConfig] = None) -> None:
        self.config = config or MatchingRuleConfig()

    def compare_names(self, query: DemographicQuery, candidate: Patient) -> float:
        """Calculate similarity score for patient name (first, last, middle)."""
        q_first = _normalize_string(query.first_name)
        c_first = _normalize_string(candidate.first_name)
        q_last = _normalize_string(query.last_name)
        c_last = _normalize_string(candidate.last_name)

        if not q_first or not q_last or not c_first or not c_last:
            return 0.0

        first_sim = _string_similarity(q_first, c_first, self.config.enable_fuzzy_matching)
        last_sim = _string_similarity(q_last, c_last, self.config.enable_fuzzy_matching)

        # Phonetic matching boost if enabled
        if self.config.enable_phonetic_matching:
            if _soundex(q_first) == _soundex(c_first):
                first_sim = max(first_sim, 0.85)
            if _soundex(q_last) == _soundex(c_last):
                last_sim = max(last_sim, 0.85)

        middle_sim = 1.0
        q_mid = _normalize_string(query.middle_name)
        c_mid = _normalize_string(candidate.middle_name)
        if q_mid and c_mid:
            middle_sim = _string_similarity(q_mid, c_mid, self.config.enable_fuzzy_matching)

        if q_mid and c_mid:
            return (first_sim * 0.45) + (last_sim * 0.45) + (middle_sim * 0.10)
        return (first_sim * 0.50) + (last_sim * 0.50)

    def compare_dob(self, query_dob: Optional[date], candidate_dob: Optional[date]) -> float:
        """Calculate similarity score for Date of Birth."""
        if not query_dob or not candidate_dob:
            return 0.0

        if query_dob == candidate_dob:
            return 1.0

        # Transposition or near-date match (same year & month, day difference <= 2)
        if query_dob.year == candidate_dob.year and query_dob.month == candidate_dob.month:
            if abs((query_dob - candidate_dob).days) <= 2:
                return 0.85

        # Swapped month/day (e.g. 05-08 vs 08-05)
        if query_dob.year == candidate_dob.year and query_dob.month == candidate_dob.day and query_dob.day == candidate_dob.month:
            return 0.80

        # Same birth year only
        if query_dob.year == candidate_dob.year:
            return 0.40

        return 0.0

    def compare_phones(self, query_phone: Optional[str], candidate_phone: Optional[str]) -> float:
        """Calculate similarity score for phone numbers."""
        q_p = _normalize_digits(query_phone)
        c_p = _normalize_digits(candidate_phone)

        if not q_p or not c_p:
            return 0.0

        if q_p == c_p:
            return 1.0

        # Matching last 7 or 10 digits
        if len(q_p) >= 7 and len(c_p) >= 7 and (q_p[-7:] == c_p[-7:] or q_p[-10:] == c_p[-10:]):
            return 0.90

        return SequenceMatcher(None, q_p, c_p).ratio() if self.config.enable_fuzzy_matching else 0.0

    def compare_emails(self, query_email: Optional[str], candidate_email: Optional[str]) -> float:
        """Calculate similarity score for email addresses."""
        q_e = _normalize_string(query_email)
        c_e = _normalize_string(candidate_email)

        if not q_e or not c_e:
            return 0.0

        if q_e == c_e:
            return 1.0

        return SequenceMatcher(None, q_e, c_e).ratio() if self.config.enable_fuzzy_matching else 0.0

    def compare_government_ids(
        self,
        query_nat_id: Optional[str],
        candidate: Patient,
    ) -> float:
        """Calculate similarity score for Government ID / SSN."""
        q_id = _normalize_digits(query_nat_id) or _normalize_string(query_nat_id)
        if not q_id:
            return 0.0

        cand_ids = []
        if candidate.national_id:
            cand_ids.append(_normalize_digits(candidate.national_id) or _normalize_string(candidate.national_id))

        # Check candidate patient identifiers (e.g. SSN or NATIONAL_ID)
        for ident in getattr(candidate, "identifiers", []) or []:
            if ident.identifier_type in ("SSN", "NATIONAL_ID", "PASSPORT"):
                cand_ids.append(_normalize_digits(ident.identifier_value) or _normalize_string(ident.identifier_value))

        if not cand_ids:
            return 0.0

        best_score = 0.0
        for c_id in cand_ids:
            if not c_id:
                continue
            if q_id == c_id:
                return 1.0
            # Last 4 digits match for SSN
            if len(q_id) >= 4 and len(c_id) >= 4 and q_id[-4:] == c_id[-4:]:
                best_score = max(best_score, 0.75)
            if self.config.enable_fuzzy_matching:
                best_score = max(best_score, SequenceMatcher(None, q_id, c_id).ratio())

        return best_score

    def compare_hospital_patient_ids(
        self,
        query_hosp_id: Optional[uuid.UUID],
        query_mrn: Optional[str],
        candidate: Patient,
    ) -> float:
        """Calculate similarity score for Hospital MRN / Patient ID."""
        if not query_mrn:
            return 0.0

        q_mrn = _normalize_string(query_mrn)
        cand_mrns: list[tuple[Optional[uuid.UUID], str]] = []

        # Check candidate identifiers
        for ident in getattr(candidate, "identifiers", []) or []:
            cand_mrns.append((ident.hospital_id, _normalize_string(ident.identifier_value)))

        if not cand_mrns:
            return 0.0

        for h_id, c_mrn in cand_mrns:
            if q_mrn == c_mrn:
                if query_hosp_id and h_id == query_hosp_id:
                    return 1.0
                return 0.90

        return 0.0

    def compare_addresses(self, query: DemographicQuery, candidate: Patient) -> float:
        """Calculate similarity score for residential address."""
        q_addr = _normalize_string(query.address_line_1)
        c_addr = _normalize_string(candidate.address_line_1)

        if not q_addr or not c_addr:
            return 0.0

        addr1_sim = _string_similarity(q_addr, c_addr, self.config.enable_fuzzy_matching)
        city_sim = _string_similarity(query.city or "", candidate.city or "", self.config.enable_fuzzy_matching)
        state_sim = _string_similarity(query.state or "", candidate.state or "", self.config.enable_fuzzy_matching)
        zip_sim = 1.0 if _normalize_digits(query.postal_code) and _normalize_digits(query.postal_code) == _normalize_digits(candidate.postal_code) else 0.0

        return (addr1_sim * 0.50) + (city_sim * 0.20) + (state_sim * 0.15) + (zip_sim * 0.15)

    def evaluate_match(self, query: DemographicQuery, candidate: Patient) -> CandidateMatch:
        """
        Evaluate candidate patient record against query demographics and compute confidence score.
        """
        breakdown = MatchScoreBreakdown(
            name_score=self.compare_names(query, candidate),
            dob_score=self.compare_dob(query.date_of_birth, candidate.date_of_birth),
            phone_score=self.compare_phones(query.phone, candidate.phone),
            email_score=self.compare_emails(query.email, candidate.email),
            government_id_score=self.compare_government_ids(query.national_id, candidate),
            hospital_id_score=self.compare_hospital_patient_ids(query.hospital_id, query.hospital_patient_id, candidate),
            address_score=self.compare_addresses(query, candidate),
        )

        # Weighted calculation based on active fields in query
        weighted_score_sum = 0.0
        total_weight = 0.0

        if query.first_name and query.last_name:
            weighted_score_sum += breakdown.name_score * self.config.weight_name
            total_weight += self.config.weight_name

        if query.date_of_birth:
            weighted_score_sum += breakdown.dob_score * self.config.weight_dob
            total_weight += self.config.weight_dob

        if query.phone:
            weighted_score_sum += breakdown.phone_score * self.config.weight_phone
            total_weight += self.config.weight_phone

        if query.email:
            weighted_score_sum += breakdown.email_score * self.config.weight_email
            total_weight += self.config.weight_email

        if query.national_id:
            weighted_score_sum += breakdown.government_id_score * self.config.weight_government_id
            total_weight += self.config.weight_government_id

        if query.hospital_patient_id:
            weighted_score_sum += breakdown.hospital_id_score * self.config.weight_hospital_id
            total_weight += self.config.weight_hospital_id

        if query.address_line_1:
            weighted_score_sum += breakdown.address_score * self.config.weight_address
            total_weight += self.config.weight_address

        if total_weight > 0:
            confidence_score = round(weighted_score_sum / total_weight, 4)
        else:
            confidence_score = 0.0

        # Exact match rule boost for matching strong identifiers + name/dob
        if breakdown.government_id_score == 1.0 and breakdown.name_score >= 0.70:
            confidence_score = max(confidence_score, 0.95)
        elif breakdown.hospital_id_score == 1.0 and breakdown.name_score >= 0.70 and breakdown.dob_score >= 0.80:
            confidence_score = max(confidence_score, 0.90)

        # Determine classification outcome
        if confidence_score >= self.config.exact_match_threshold:
            classification = MatchClassification.EXACT_MATCH
            recommendation = "High confidence match found. Recommend human review and approval for record merging."
        elif confidence_score >= self.config.possible_match_threshold:
            classification = MatchClassification.POSSIBLE_MATCH
            recommendation = "Potential duplicate patient profile found. Manual investigation required before merge."
        else:
            classification = MatchClassification.NO_MATCH
            recommendation = "Low similarity. Profiles appear to represent distinct individuals."

        eupid_str = candidate.mpi.eupid if candidate.mpi else None

        return CandidateMatch(
            patient_id=candidate.id,
            mpi_id=candidate.mpi_id,
            eupid=eupid_str,
            hospital_id=candidate.hospital_id,
            first_name=candidate.first_name,
            middle_name=candidate.middle_name,
            last_name=candidate.last_name,
            date_of_birth=candidate.date_of_birth,
            email=candidate.email,
            phone=candidate.phone,
            national_id=candidate.national_id,
            confidence_score=confidence_score,
            classification=classification,
            score_breakdown=breakdown,
            recommendation=recommendation,
        )


class PatientMatchingService:
    """
    Reusable matching service offering non-mutating matching queries and human-approved record merging.
    Supports both synchronous Session and AsyncSession.
    """

    def __init__(self, db: Union[Session, AsyncSession], rule_config: Optional[MatchingRuleConfig] = None) -> None:
        self.db = db
        self.engine = PatientMatchingEngine(rule_config)

    def evaluate_candidates(
        self,
        query: DemographicQuery,
        candidates: Sequence[Patient],
        limit: int = 10,
    ) -> PatientMatchResponse:
        """
        Evaluate candidate patients list in-memory against query demographics.
        """
        evaluations: list[CandidateMatch] = []

        for candidate in candidates:
            match_result = self.engine.evaluate_match(query, candidate)
            if match_result.confidence_score >= self.engine.config.possible_match_threshold:
                evaluations.append(match_result)

        evaluations.sort(key=lambda m: m.confidence_score, reverse=True)
        top_matches = evaluations[:limit]

        return PatientMatchResponse(
            query=query,
            total_candidates_evaluated=len(candidates),
            matches=top_matches,
        )

    def find_matches(
        self,
        query: DemographicQuery,
        limit: int = 10,
    ) -> PatientMatchResponse:
        """
        Synchronous DB query for candidate patients and rank them by confidence score.
        IMPORTANT: Read-only, does NOT merge patient records.
        """
        stmt = (
            select(Patient)
            .options(
                joinedload(Patient.mpi),
                joinedload(Patient.identifiers),
            )
            .where(Patient.is_deleted == False)  # noqa: E712
        )

        candidates: Sequence[Patient] = self.db.scalars(stmt).unique().all()
        return self.evaluate_candidates(query, candidates, limit=limit)

    async def find_matches_async(
        self,
        query: DemographicQuery,
        limit: int = 10,
    ) -> PatientMatchResponse:
        """
        Asynchronous DB query for candidate patients and rank them by confidence score.
        IMPORTANT: Read-only, does NOT merge patient records.
        """
        stmt = (
            select(Patient)
            .options(
                joinedload(Patient.mpi),
                joinedload(Patient.identifiers),
            )
            .where(Patient.is_deleted == False)  # noqa: E712
        )

        if isinstance(self.db, AsyncSession):
            res = await self.db.scalars(stmt)
        else:
            res = self.db.scalars(stmt)
        candidates: Sequence[Patient] = res.unique().all()
        return self.evaluate_candidates(query, candidates, limit=limit)

    def execute_patient_merge(
        self,
        merge_req: PatientMergeRequest,
    ) -> PatientMergeHistory:
        """
        Execute human-approved patient record merge into Enterprise Master Patient Index (Sync).
        """
        if merge_req.target_patient_id == merge_req.source_patient_id:
            raise ValueError("Target patient and source patient cannot be identical.")

        target_patient = self.db.get(Patient, merge_req.target_patient_id)
        if not target_patient or target_patient.is_deleted:
            raise ValueError(f"Target patient {merge_req.target_patient_id} not found.")

        source_patient = self.db.get(Patient, merge_req.source_patient_id)
        if not source_patient or source_patient.is_deleted:
            raise ValueError(f"Source patient {merge_req.source_patient_id} not found.")

        # Ensure target patient has a canonical MPI entry
        if not target_patient.mpi_id:
            eupid_val = f"EUP-{uuid.uuid4().hex[:8].upper()}"
            new_mpi = MasterPatientIndex(
                eupid=eupid_val,
                status="active",
                primary_patient_id=target_patient.id,
                confidence_score=1.0,
            )
            self.db.add(new_mpi)
            self.db.flush()
            target_patient.mpi_id = new_mpi.id

        target_mpi_id = target_patient.mpi_id
        source_mpi_id = source_patient.mpi_id

        # Update source patient to point to target MPI
        source_patient.mpi_id = target_mpi_id

        # If source patient was linked to a separate MPI, mark that MPI as merged
        if source_mpi_id and source_mpi_id != target_mpi_id:
            source_mpi = self.db.get(MasterPatientIndex, source_mpi_id)
            if source_mpi:
                source_mpi.status = "merged"
                source_mpi.merged_into_mpi_id = target_mpi_id

        snapshot_data: dict[str, Any] = {
            "first_name": source_patient.first_name,
            "last_name": source_patient.last_name,
            "date_of_birth": str(source_patient.date_of_birth),
            "phone": source_patient.phone,
            "email": source_patient.email,
            "national_id": source_patient.national_id,
            "hospital_id": str(source_patient.hospital_id),
        }

        merge_history = PatientMergeHistory(
            target_mpi_id=target_mpi_id,
            source_mpi_id=source_mpi_id,
            target_patient_id=target_patient.id,
            source_patient_id=source_patient.id,
            merged_by_user_id=merge_req.merged_by_user_id,
            merge_reason=merge_req.merge_reason,
            confidence_score=merge_req.confidence_score or 1.0,
            snapshot_data=snapshot_data,
            status="merged",
        )

        self.db.add(merge_history)
        self.db.commit()
        self.db.refresh(merge_history)

        return merge_history

    async def execute_patient_merge_async(
        self,
        merge_req: PatientMergeRequest,
    ) -> PatientMergeHistory:
        """
        Execute human-approved patient record merge into Enterprise Master Patient Index (Async).
        """
        if merge_req.target_patient_id == merge_req.source_patient_id:
            raise ValueError("Target patient and source patient cannot be identical.")

        if isinstance(self.db, AsyncSession):
            target_patient = await self.db.get(Patient, merge_req.target_patient_id)
        else:
            target_patient = self.db.get(Patient, merge_req.target_patient_id)

        if not target_patient or target_patient.is_deleted:
            raise ValueError(f"Target patient {merge_req.target_patient_id} not found.")

        if isinstance(self.db, AsyncSession):
            source_patient = await self.db.get(Patient, merge_req.source_patient_id)
        else:
            source_patient = self.db.get(Patient, merge_req.source_patient_id)

        if not source_patient or source_patient.is_deleted:
            raise ValueError(f"Source patient {merge_req.source_patient_id} not found.")

        if not target_patient.mpi_id:
            eupid_val = f"EUP-{uuid.uuid4().hex[:8].upper()}"
            new_mpi = MasterPatientIndex(
                eupid=eupid_val,
                status="active",
                primary_patient_id=target_patient.id,
                confidence_score=1.0,
            )
            self.db.add(new_mpi)
            if isinstance(self.db, AsyncSession):
                await self.db.flush()
            else:
                self.db.flush()
            target_patient.mpi_id = new_mpi.id

        target_mpi_id = target_patient.mpi_id
        source_mpi_id = source_patient.mpi_id

        source_patient.mpi_id = target_mpi_id

        if source_mpi_id and source_mpi_id != target_mpi_id:
            if isinstance(self.db, AsyncSession):
                source_mpi = await self.db.get(MasterPatientIndex, source_mpi_id)
            else:
                source_mpi = self.db.get(MasterPatientIndex, source_mpi_id)
            if source_mpi:
                source_mpi.status = "merged"
                source_mpi.merged_into_mpi_id = target_mpi_id

        snapshot_data: dict[str, Any] = {
            "first_name": source_patient.first_name,
            "last_name": source_patient.last_name,
            "date_of_birth": str(source_patient.date_of_birth),
            "phone": source_patient.phone,
            "email": source_patient.email,
            "national_id": source_patient.national_id,
            "hospital_id": str(source_patient.hospital_id),
        }

        merge_history = PatientMergeHistory(
            target_mpi_id=target_mpi_id,
            source_mpi_id=source_mpi_id,
            target_patient_id=target_patient.id,
            source_patient_id=source_patient.id,
            merged_by_user_id=merge_req.merged_by_user_id,
            merge_reason=merge_req.merge_reason,
            confidence_score=merge_req.confidence_score or 1.0,
            snapshot_data=snapshot_data,
            status="merged",
        )

        self.db.add(merge_history)
        if isinstance(self.db, AsyncSession):
            await self.db.commit()
            await self.db.refresh(merge_history)
            await log_audit_event(
                db=self.db,
                action="mpi.patient.merge",
                resource_type="patient_merge_history",
                resource_id=merge_history.id,
                user_id=merge_req.merged_by_user_id,
                module="mpi",
                new_values={
                    "target_patient_id": str(target_patient.id),
                    "source_patient_id": str(source_patient.id),
                    "target_mpi_id": str(target_mpi_id),
                    "merge_reason": merge_req.merge_reason,
                },
            )
        else:
            self.db.commit()
            self.db.refresh(merge_history)

        return merge_history

    def detect_duplicates(
        self,
        min_confidence: float = 0.50,
        limit: int = 50,
    ) -> DuplicateDetectionResponse:
        """
        Synchronous scan for potential duplicate patient records across the database using deterministic rules.
        """
        stmt = select(Patient).where(Patient.is_deleted == False)  # noqa: E712
        patients = list(self.db.scalars(stmt).unique().all())

        suggestions: list[DuplicateSuggestion] = []
        n = len(patients)

        for i in range(n):
            for j in range(i + 1, n):
                p1, p2 = patients[i], patients[j]

                if p1.mpi_id and p2.mpi_id and p1.mpi_id == p2.mpi_id:
                    continue

                q1 = DemographicQuery(
                    first_name=p1.first_name,
                    middle_name=p1.middle_name,
                    last_name=p1.last_name,
                    date_of_birth=p1.date_of_birth,
                    phone=p1.phone,
                    email=p1.email,
                    national_id=p1.national_id,
                    hospital_id=p1.hospital_id,
                )

                match_res = self.engine.evaluate_match(q1, p2)
                if match_res.confidence_score >= min_confidence:
                    conflicts = detect_patient_conflicts(p1, p2)
                    suggestion = DuplicateSuggestion(
                        target_patient_id=p1.id,
                        source_patient_id=p2.id,
                        target_name=f"{p1.first_name} {p1.last_name}",
                        source_name=f"{p2.first_name} {p2.last_name}",
                        target_dob=p1.date_of_birth,
                        source_dob=p2.date_of_birth,
                        target_national_id=p1.national_id,
                        source_national_id=p2.national_id,
                        confidence_score=match_res.confidence_score,
                        classification=match_res.classification,
                        score_breakdown=match_res.score_breakdown,
                        conflicts=conflicts,
                        recommendation=match_res.recommendation,
                    )
                    suggestions.append(suggestion)

        suggestions.sort(key=lambda s: s.confidence_score, reverse=True)
        top_suggestions = suggestions[:limit]

        return DuplicateDetectionResponse(
            total_duplicates_detected=len(suggestions),
            suggestions=top_suggestions,
        )

    async def detect_duplicates_async(
        self,
        min_confidence: float = 0.50,
        limit: int = 50,
    ) -> DuplicateDetectionResponse:
        """
        Asynchronous scan for potential duplicate patient records across the database using deterministic rules.
        """
        stmt = select(Patient).where(Patient.is_deleted == False)  # noqa: E712
        if isinstance(self.db, AsyncSession):
            res = await self.db.scalars(stmt)
        else:
            res = self.db.scalars(stmt)
        patients = list(res.unique().all())

        suggestions: list[DuplicateSuggestion] = []
        n = len(patients)

        for i in range(n):
            for j in range(i + 1, n):
                p1, p2 = patients[i], patients[j]

                if p1.mpi_id and p2.mpi_id and p1.mpi_id == p2.mpi_id:
                    continue

                q1 = DemographicQuery(
                    first_name=p1.first_name,
                    middle_name=p1.middle_name,
                    last_name=p1.last_name,
                    date_of_birth=p1.date_of_birth,
                    phone=p1.phone,
                    email=p1.email,
                    national_id=p1.national_id,
                    hospital_id=p1.hospital_id,
                )

                match_res = self.engine.evaluate_match(q1, p2)
                if match_res.confidence_score >= min_confidence:
                    conflicts = detect_patient_conflicts(p1, p2)
                    suggestion = DuplicateSuggestion(
                        target_patient_id=p1.id,
                        source_patient_id=p2.id,
                        target_name=f"{p1.first_name} {p1.last_name}",
                        source_name=f"{p2.first_name} {p2.last_name}",
                        target_dob=p1.date_of_birth,
                        source_dob=p2.date_of_birth,
                        target_national_id=p1.national_id,
                        source_national_id=p2.national_id,
                        confidence_score=match_res.confidence_score,
                        classification=match_res.classification,
                        score_breakdown=match_res.score_breakdown,
                        conflicts=conflicts,
                        recommendation=match_res.recommendation,
                    )
                    suggestions.append(suggestion)

        suggestions.sort(key=lambda s: s.confidence_score, reverse=True)
        top_suggestions = suggestions[:limit]

        return DuplicateDetectionResponse(
            total_duplicates_detected=len(suggestions),
            suggestions=top_suggestions,
        )

    def undo_patient_merge(
        self,
        unmerge_req: PatientUnmergeRequest,
    ) -> PatientUnmergeResponse:
        """
        Undo a previously executed patient record merge (Sync).
        Restores the source patient's canonical MPI status without deleting records.
        """
        merge_history = self.db.get(PatientMergeHistory, unmerge_req.merge_history_id)
        if not merge_history:
            raise ValueError(f"Merge history record {unmerge_req.merge_history_id} not found.")

        if merge_history.status != "merged":
            raise ValueError(f"Merge history record {unmerge_req.merge_history_id} is already in '{merge_history.status}' state.")

        source_patient = self.db.get(Patient, merge_history.source_patient_id)
        if not source_patient:
            raise ValueError(f"Source patient {merge_history.source_patient_id} not found.")

        if merge_history.source_mpi_id:
            source_mpi = self.db.get(MasterPatientIndex, merge_history.source_mpi_id)
            if source_mpi:
                source_mpi.status = "active"
                source_mpi.merged_into_mpi_id = None
                source_patient.mpi_id = source_mpi.id
            else:
                new_eupid = f"EUP-{uuid.uuid4().hex[:8].upper()}"
                new_mpi = MasterPatientIndex(
                    eupid=new_eupid,
                    status="active",
                    primary_patient_id=source_patient.id,
                    confidence_score=1.0,
                )
                self.db.add(new_mpi)
                self.db.flush()
                source_patient.mpi_id = new_mpi.id
        else:
            new_eupid = f"EUP-{uuid.uuid4().hex[:8].upper()}"
            new_mpi = MasterPatientIndex(
                eupid=new_eupid,
                status="active",
                primary_patient_id=source_patient.id,
                confidence_score=1.0,
            )
            self.db.add(new_mpi)
            self.db.flush()
            source_patient.mpi_id = new_mpi.id

        merge_history.status = "unmerged"
        self.db.commit()
        self.db.refresh(merge_history)

        return PatientUnmergeResponse(
            merge_history_id=merge_history.id,
            target_patient_id=merge_history.target_patient_id,
            source_patient_id=merge_history.source_patient_id,
            status="unmerged",
            unmerged_by_user_id=unmerge_req.unmerged_by_user_id,
            unmerge_reason=unmerge_req.unmerge_reason,
            unmerged_at=datetime.now(timezone.utc),
        )

    async def undo_patient_merge_async(
        self,
        unmerge_req: PatientUnmergeRequest,
    ) -> PatientUnmergeResponse:
        """
        Undo a previously executed patient record merge (Async).
        Restores the source patient's canonical MPI status without deleting records.
        """
        if isinstance(self.db, AsyncSession):
            merge_history = await self.db.get(PatientMergeHistory, unmerge_req.merge_history_id)
        else:
            merge_history = self.db.get(PatientMergeHistory, unmerge_req.merge_history_id)

        if not merge_history:
            raise ValueError(f"Merge history record {unmerge_req.merge_history_id} not found.")

        if merge_history.status != "merged":
            raise ValueError(f"Merge history record {unmerge_req.merge_history_id} is already in '{merge_history.status}' state.")

        if isinstance(self.db, AsyncSession):
            source_patient = await self.db.get(Patient, merge_history.source_patient_id)
        else:
            source_patient = self.db.get(Patient, merge_history.source_patient_id)

        if not source_patient:
            raise ValueError(f"Source patient {merge_history.source_patient_id} not found.")

        if merge_history.source_mpi_id:
            if isinstance(self.db, AsyncSession):
                source_mpi = await self.db.get(MasterPatientIndex, merge_history.source_mpi_id)
            else:
                source_mpi = self.db.get(MasterPatientIndex, merge_history.source_mpi_id)

            if source_mpi:
                source_mpi.status = "active"
                source_mpi.merged_into_mpi_id = None
                source_patient.mpi_id = source_mpi.id
            else:
                new_eupid = f"EUP-{uuid.uuid4().hex[:8].upper()}"
                new_mpi = MasterPatientIndex(
                    eupid=new_eupid,
                    status="active",
                    primary_patient_id=source_patient.id,
                    confidence_score=1.0,
                )
                self.db.add(new_mpi)
                if isinstance(self.db, AsyncSession):
                    await self.db.flush()
                else:
                    self.db.flush()
                source_patient.mpi_id = new_mpi.id
        else:
            new_eupid = f"EUP-{uuid.uuid4().hex[:8].upper()}"
            new_mpi = MasterPatientIndex(
                eupid=new_eupid,
                status="active",
                primary_patient_id=source_patient.id,
                confidence_score=1.0,
            )
            self.db.add(new_mpi)
            if isinstance(self.db, AsyncSession):
                await self.db.flush()
            else:
                self.db.flush()
            source_patient.mpi_id = new_mpi.id

        merge_history.status = "unmerged"

        if isinstance(self.db, AsyncSession):
            await self.db.commit()
            await self.db.refresh(merge_history)
            await log_audit_event(
                db=self.db,
                action="mpi.patient.unmerge",
                resource_type="patient_merge_history",
                resource_id=merge_history.id,
                user_id=unmerge_req.unmerged_by_user_id,
                module="mpi",
                new_values={
                    "target_patient_id": str(merge_history.target_patient_id),
                    "source_patient_id": str(merge_history.source_patient_id),
                    "status": "unmerged",
                    "unmerge_reason": unmerge_req.unmerge_reason,
                },
            )
        else:
            self.db.commit()
            self.db.refresh(merge_history)

        return PatientUnmergeResponse(
            merge_history_id=merge_history.id,
            target_patient_id=merge_history.target_patient_id,
            source_patient_id=merge_history.source_patient_id,
            status="unmerged",
            unmerged_by_user_id=unmerge_req.unmerged_by_user_id,
            unmerge_reason=unmerge_req.unmerge_reason,
            unmerged_at=datetime.now(timezone.utc),
        )

