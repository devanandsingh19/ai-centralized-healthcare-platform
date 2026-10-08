"""
Research Dataset Generation Endpoints.

Provides APIs for:
1. Approved clinical research domain discovery.
2. Privacy-preserving de-identified dataset generation & live preview.
3. Secure CSV/JSON export with audit trail compliance.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Annotated, Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.security.user import User
from app.security import get_current_active_user
from app.security.rbac import is_researcher, is_super_admin
from app.services.research.service import ResearchService

logger = logging.getLogger("research_endpoints")

router = APIRouter(prefix="/research", tags=["Clinical Research & Privacy"])


def _enforce_research_role(current_user: User) -> User:
    """Enforce that only researchers and system administrators can access research data operations."""
    user = getattr(current_user, "_user", current_user)
    if not (is_researcher(user) or is_super_admin(user)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Research data operations are restricted to approved clinical researchers and system administrators.",
        )
    return user


class ResearchQueryRequest(BaseModel):
    """Filter criteria for generating research cohorts."""
    domain_id: str = Field(default="ALL", description="Approved research domain identifier")
    gender: Optional[str] = Field(default=None, description="Gender filter: male, female, or all")
    age_min: Optional[int] = Field(default=None, ge=0, le=120, description="Minimum age filter")
    age_max: Optional[int] = Field(default=None, ge=0, le=120, description="Maximum age filter")
    included_variables: list[str] = Field(
        default=["demographics", "vitals", "labs", "diagnoses", "medications"],
        description="Variables to include in de-identified dataset"
    )
    format: Optional[str] = Field(default="json", description="Export format: json or csv")


@router.get("/domains", summary="List Approved Research Domains")
async def list_research_domains(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[dict[str, Any]]:
    """Return approved IRB-cleared research domains and variable schemas."""
    _enforce_research_role(current_user)
    return ResearchService.get_domains()


@router.post("/datasets/preview", summary="Generate De-Identified Dataset Preview")
async def preview_research_dataset(
    query_in: ResearchQueryRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    request: Request,
) -> dict[str, Any]:
    """
    Generate real de-identified cohort records from application database.
    Strips direct PII and assigns stable HMAC-SHA256 pseudonymous identifiers.
    Logs an immutable security audit event.
    """
    user = _enforce_research_role(current_user)
    ip_address = request.client.host if request.client else "127.0.0.1"
    user_agent = request.headers.get("user-agent", "Unknown")

    dataset = await ResearchService.generate_dataset(
        session=db,
        user_id=user.id,
        domain_id=query_in.domain_id,
        gender=query_in.gender,
        age_min=query_in.age_min,
        age_max=query_in.age_max,
        included_variables=query_in.included_variables,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return dataset


@router.post("/datasets/export", summary="Export Research Dataset (CSV / JSON)")
async def export_research_dataset(
    query_in: ResearchQueryRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    request: Request,
) -> Response:
    """
    Export de-identified research dataset as downloadable CSV or JSON.
    Generates real export files directly from current database records.
    """
    user = _enforce_research_role(current_user)
    ip_address = request.client.host if request.client else "127.0.0.1"
    user_agent = request.headers.get("user-agent", "Unknown")

    dataset = await ResearchService.generate_dataset(
        session=db,
        user_id=user.id,
        domain_id=query_in.domain_id,
        gender=query_in.gender,
        age_min=query_in.age_min,
        age_max=query_in.age_max,
        included_variables=query_in.included_variables,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    records = dataset.get("records", [])

    if query_in.format == "csv":
        csv_content = ResearchService.to_csv_stream(records)
        filename = f"research_cohort_{query_in.domain_id.lower()}_{timestamp}.csv"
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    else:
        import json
        json_content = json.dumps(dataset, indent=2)
        filename = f"research_cohort_{query_in.domain_id.lower()}_{timestamp}.json"
        return Response(
            content=json_content,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
