"""
Invalid Dates Clinical Validator.

Detects unparseable dates, future dates (DOB/encounters in future), invalid calendar days,
and chronological sequence errors (discharge before admission, onset after recorded date).
"""

from __future__ import annotations

import dateutil.parser
from datetime import datetime, timezone
from typing import Any

from app.models.ai.clinical_validation import AnomalyTypeEnum, IssueSeverityEnum
from app.services.clinical_validation.base import BaseClinicalValidator, ValidationIssue


class InvalidDateValidator(BaseClinicalValidator):
    """Validator for detecting invalid date formats, future dates, and chronological sequence errors."""

    def validate(self, payload: dict[str, Any]) -> list[ValidationIssue]:
        """Detect invalid dates and chronological contradictions."""
        issues: list[ValidationIssue] = []
        if not payload:
            return issues

        now = datetime.now(timezone.utc)
        flat_data = self._flatten_payload(payload)

        # 1. Validate Date of Birth (DOB)
        dob_raw = flat_data.get("date_of_birth") or flat_data.get("dob")
        dob_dt = None
        if dob_raw:
            dob_dt = self._parse_date(dob_raw)
            if dob_dt is None:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.INVALID_DATE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="date_of_birth",
                        raw_value=str(dob_raw),
                        message=f"Date of birth '{dob_raw}' is unparseable or an invalid calendar date.",
                        suggested_action="Correct date format (YYYY-MM-DD).",
                    )
                )
            elif dob_dt > now:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.INVALID_DATE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="date_of_birth",
                        raw_value=str(dob_raw),
                        message=f"Date of birth '{dob_raw}' is in the future.",
                        suggested_action="Verify patient DOB input.",
                    )
                )

        # 2. Validate Encounter Admission / Discharge Chronology
        adm_raw = flat_data.get("start_time") or flat_data.get("admission_date") or flat_data.get("visit_date")
        dis_raw = flat_data.get("end_time") or flat_data.get("discharge_date")

        adm_dt = self._parse_date(adm_raw) if adm_raw else None
        dis_dt = self._parse_date(dis_raw) if dis_raw else None

        if adm_dt and adm_dt > now:
            issues.append(
                ValidationIssue(
                    anomaly_type=AnomalyTypeEnum.INVALID_DATE,
                    severity=IssueSeverityEnum.MEDIUM,
                    field_name="start_time",
                    raw_value=str(adm_raw),
                    message=f"Past encounter admission timestamp '{adm_raw}' is in the future.",
                    suggested_action="Check encounter start timestamp.",
                )
            )

        if adm_dt and dis_dt:
            if dis_dt < adm_dt:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.INVALID_DATE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="discharge_date",
                        raw_value=f"Admission: {adm_raw}, Discharge: {dis_raw}",
                        message=f"Discharge date ({dis_raw}) is before Admission date ({adm_raw}).",
                        suggested_action="Fix chronological sequence of encounter dates.",
                    )
                )

        # 3. DOB vs Visit Date Chronology
        if dob_dt and adm_dt:
            if dob_dt > adm_dt:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.INVALID_DATE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="date_of_birth",
                        raw_value=f"DOB: {dob_raw}, Visit: {adm_raw}",
                        message=f"Date of birth ({dob_raw}) is after the encounter visit date ({adm_raw}).",
                        suggested_action="Verify patient DOB and encounter date.",
                    )
                )

        # 4. Diagnosis Onset vs Recorded Date Chronology
        onset_raw = flat_data.get("onset_date")
        rec_raw = flat_data.get("recorded_date")
        if onset_raw and rec_raw:
            onset_dt = self._parse_date(onset_raw)
            rec_dt = self._parse_date(rec_raw)
            if onset_dt and rec_dt and onset_dt > rec_dt:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.INVALID_DATE,
                        severity=IssueSeverityEnum.MEDIUM,
                        field_name="onset_date",
                        raw_value=f"Onset: {onset_raw}, Recorded: {rec_raw}",
                        message=f"Diagnosis onset date ({onset_raw}) cannot be after recorded date ({rec_raw}).",
                        suggested_action="Correct diagnosis onset date.",
                    )
                )

        return issues

    def _parse_date(self, val: Any) -> datetime | None:
        if not val:
            return None
        if isinstance(val, datetime):
            return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
        try:
            dt = dateutil.parser.parse(str(val), fuzzy=True)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except (ValueError, OverflowError):
            return None

    def _flatten_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        flat = {}
        for k, v in payload.items():
            if isinstance(v, dict):
                flat.update(self._flatten_payload(v))
            else:
                flat[k.lower()] = v
        return flat
