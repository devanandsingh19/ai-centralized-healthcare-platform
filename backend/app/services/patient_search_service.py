"""
Enterprise Patient Search Service.

Provides high-performance search capabilities across Enterprise Unique Patient IDs (EUPID),
Hospital Patient IDs (MRN), Names, Phone, Email, DOB, Government ID (SSN), Hospitals,
Blood Group, and Gender with PostgreSQL query optimizations, sorting, and pagination.
"""

from __future__ import annotations

import math
import re
import uuid
from typing import Optional, Union

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.models.core.master_patient_index import MasterPatientIndex
from app.models.core.patient import Patient
from app.models.core.patient_identifier import PatientIdentifier
from app.models.integration.organization import Organization
from app.schemas.core.patient import PatientRead
from app.schemas.core.patient_search import (
    EnterprisePatientSearchRequest,
    EnterprisePatientSearchResponse,
    EnterprisePatientSearchResult,
    SearchSortBy,
    SearchSortOrder,
)


def _get_patient_eager_options():
    """Helper to eager load nested patient relations."""
    return (
        selectinload(Patient.mpi),
        selectinload(Patient.identifiers),
        selectinload(Patient.aliases),
        selectinload(Patient.addresses),
        selectinload(Patient.contacts),
        selectinload(Patient.guardians),
        selectinload(Patient.emergency_contacts),
        selectinload(Patient.insurance_policies),
        selectinload(Patient.demographic_metadata),
    )


def _build_search_query(request: EnterprisePatientSearchRequest):
    """Construct base filtered query joining patient, mpi, identifier, and hospital entities."""
    stmt = (
        select(Patient.id)
        .outerjoin(MasterPatientIndex, Patient.mpi_id == MasterPatientIndex.id)
        .outerjoin(PatientIdentifier, Patient.id == PatientIdentifier.patient_id)
        .outerjoin(Organization, Patient.hospital_id == Organization.id)
    )

    if not request.include_deleted:
        stmt = stmt.where(Patient.is_deleted == False)  # noqa: E712

    # 1. Global Query String Match
    if request.query_string and request.query_string.strip():
        qs = request.query_string.strip()
        digits_only = re.sub(r"\D", "", qs)
        global_conditions = [
            MasterPatientIndex.eupid.ilike(f"%{qs}%"),
            PatientIdentifier.identifier_value.ilike(f"%{qs}%"),
            Patient.first_name.ilike(f"%{qs}%"),
            Patient.last_name.ilike(f"%{qs}%"),
            func.concat(Patient.first_name, " ", Patient.last_name).ilike(f"%{qs}%"),
            Patient.national_id.ilike(f"%{qs}%"),
            Patient.email.ilike(f"%{qs}%"),
        ]
        if digits_only and len(digits_only) >= 3:
            global_conditions.append(Patient.phone.ilike(f"%{digits_only}%"))
        else:
            global_conditions.append(Patient.phone.ilike(f"%{qs}%"))

        stmt = stmt.where(or_(*global_conditions))

    # 2. Specific Field Filters
    if request.eupid and request.eupid.strip():
        val = request.eupid.strip()
        if request.exact_match:
            stmt = stmt.where(MasterPatientIndex.eupid == val)
        else:
            stmt = stmt.where(MasterPatientIndex.eupid.ilike(f"%{val}%"))

    if request.hospital_patient_id and request.hospital_patient_id.strip():
        val = request.hospital_patient_id.strip()
        if request.exact_match:
            stmt = stmt.where(PatientIdentifier.identifier_value == val)
        else:
            stmt = stmt.where(PatientIdentifier.identifier_value.ilike(f"%{val}%"))

    if request.first_name and request.first_name.strip():
        val = request.first_name.strip()
        if request.exact_match:
            stmt = stmt.where(Patient.first_name.ilike(val))
        else:
            stmt = stmt.where(Patient.first_name.ilike(f"%{val}%"))

    if request.last_name and request.last_name.strip():
        val = request.last_name.strip()
        if request.exact_match:
            stmt = stmt.where(Patient.last_name.ilike(val))
        else:
            stmt = stmt.where(Patient.last_name.ilike(f"%{val}%"))

    if request.phone and request.phone.strip():
        p_val = re.sub(r"\D", "", request.phone) or request.phone.strip()
        stmt = stmt.where(Patient.phone.ilike(f"%{p_val}%"))

    if request.email and request.email.strip():
        stmt = stmt.where(Patient.email.ilike(f"%{request.email.strip()}%"))

    if request.national_id and request.national_id.strip():
        n_val = request.national_id.strip()
        if request.exact_match:
            stmt = stmt.where(Patient.national_id == n_val)
        else:
            stmt = stmt.where(Patient.national_id.ilike(f"%{n_val}%"))

    if request.date_of_birth:
        stmt = stmt.where(Patient.date_of_birth == request.date_of_birth)

    if request.dob_start:
        stmt = stmt.where(Patient.date_of_birth >= request.dob_start)

    if request.dob_end:
        stmt = stmt.where(Patient.date_of_birth <= request.dob_end)

    if request.hospital_ids and len(request.hospital_ids) > 0:
        stmt = stmt.where(Patient.hospital_id.in_(request.hospital_ids))

    if request.blood_group and request.blood_group.strip():
        stmt = stmt.where(Patient.blood_group == request.blood_group.strip())

    if request.gender and request.gender.strip():
        stmt = stmt.where(Patient.gender == request.gender.strip().lower())

    return stmt


class EnterprisePatientSearchService:
    """
    Service layer providing optimized search and lookup across patient demographics and enterprise identifiers.
    """

    def __init__(self, db: Union[Session, AsyncSession]) -> None:
        self.db = db

    async def search_patients_async(
        self,
        request: EnterprisePatientSearchRequest,
    ) -> EnterprisePatientSearchResponse:
        """
        Execute Enterprise Patient Search asynchronously.
        """
        base_stmt = _build_search_query(request)
        count_stmt = select(func.count(func.distinct(base_stmt.c.id)))

        if isinstance(self.db, AsyncSession):
            count_res = await self.db.execute(count_stmt)
        else:
            count_res = self.db.execute(count_stmt)
        total_results = count_res.scalar() or 0

        # Load full Patient entity with eager relations
        stmt = (
            select(Patient)
            .outerjoin(MasterPatientIndex, Patient.mpi_id == MasterPatientIndex.id)
            .where(Patient.id.in_(base_stmt))
            .options(*_get_patient_eager_options())
        )

        if request.sort_by == SearchSortBy.FIRST_NAME:
            sort_col = Patient.first_name
        elif request.sort_by == SearchSortBy.LAST_NAME:
            sort_col = Patient.last_name
        elif request.sort_by == SearchSortBy.DATE_OF_BIRTH:
            sort_col = Patient.date_of_birth
        elif request.sort_by == SearchSortBy.EUPID:
            sort_col = MasterPatientIndex.eupid
        else:
            sort_col = Patient.created_at

        if request.sort_order == SearchSortOrder.ASC:
            stmt = stmt.order_by(sort_col.asc())
        else:
            stmt = stmt.order_by(sort_col.desc())

        offset = (request.page - 1) * request.page_size
        stmt = stmt.offset(offset).limit(request.page_size)

        if isinstance(self.db, AsyncSession):
            res = await self.db.scalars(stmt)
        else:
            res = self.db.scalars(stmt)
        patients = list(res.unique().all())

        results: list[EnterprisePatientSearchResult] = []
        for p in patients:
            eupid_str = p.mpi.eupid if p.mpi else None
            primary_mrn = None
            if p.identifiers:
                mrns = [i.identifier_value for i in p.identifiers if i.identifier_type == "MRN" and not i.is_deleted]
                primary_mrn = mrns[0] if mrns else p.identifiers[0].identifier_value
            hospital_name = p.hospital.name if p.hospital else None

            results.append(
                EnterprisePatientSearchResult(
                    patient=PatientRead.model_validate(p),
                    eupid=eupid_str,
                    primary_mrn=primary_mrn,
                    hospital_name=hospital_name,
                )
            )

        total_pages = math.ceil(total_results / request.page_size) if total_results > 0 else 0

        return EnterprisePatientSearchResponse(
            total_results=total_results,
            page=request.page,
            page_size=request.page_size,
            total_pages=total_pages,
            results=results,
        )

    def search_patients(
        self,
        request: EnterprisePatientSearchRequest,
    ) -> EnterprisePatientSearchResponse:
        """
        Execute Enterprise Patient Search synchronously.
        """
        base_stmt = _build_search_query(request)
        count_stmt = select(func.count(func.distinct(base_stmt.subquery().c.id)))
        count_res = self.db.execute(count_stmt)
        total_results = count_res.scalar() or 0

        stmt = (
            select(Patient)
            .outerjoin(MasterPatientIndex, Patient.mpi_id == MasterPatientIndex.id)
            .where(Patient.id.in_(base_stmt))
            .options(*_get_patient_eager_options())
        )

        if request.sort_by == SearchSortBy.FIRST_NAME:
            sort_col = Patient.first_name
        elif request.sort_by == SearchSortBy.LAST_NAME:
            sort_col = Patient.last_name
        elif request.sort_by == SearchSortBy.DATE_OF_BIRTH:
            sort_col = Patient.date_of_birth
        elif request.sort_by == SearchSortBy.EUPID:
            sort_col = MasterPatientIndex.eupid
        else:
            sort_col = Patient.created_at

        if request.sort_order == SearchSortOrder.ASC:
            stmt = stmt.order_by(sort_col.asc())
        else:
            stmt = stmt.order_by(sort_col.desc())

        offset = (request.page - 1) * request.page_size
        stmt = stmt.offset(offset).limit(request.page_size)

        patients = list(self.db.scalars(stmt).unique().all())

        results: list[EnterprisePatientSearchResult] = []
        for p in patients:
            eupid_str = p.mpi.eupid if p.mpi else None
            primary_mrn = None
            if p.identifiers:
                mrns = [i.identifier_value for i in p.identifiers if i.identifier_type == "MRN" and not i.is_deleted]
                primary_mrn = mrns[0] if mrns else p.identifiers[0].identifier_value
            hospital_name = p.hospital.name if p.hospital else None

            results.append(
                EnterprisePatientSearchResult(
                    patient=PatientRead.model_validate(p),
                    eupid=eupid_str,
                    primary_mrn=primary_mrn,
                    hospital_name=hospital_name,
                )
            )

        total_pages = math.ceil(total_results / request.page_size) if total_results > 0 else 0

        return EnterprisePatientSearchResponse(
            total_results=total_results,
            page=request.page,
            page_size=request.page_size,
            total_pages=total_pages,
            results=results,
        )
