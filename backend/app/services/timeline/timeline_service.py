"""
PatientTimelineService implementation.

Aggregates healthcare events across registered AbstractTimelineProvider instances,
applies filtering and pagination, and returns chronologically ordered timeline events.
"""

from __future__ import annotations

import asyncio
import logging
import math
from collections.abc import Sequence
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.core.patient_timeline import (
    PatientTimelineResponse,
    TimelineEvent,
    TimelineFilter,
    TimelineSortOrder,
)
from app.services.timeline.base import AbstractTimelineProvider

logger = logging.getLogger(__name__)


class PatientTimelineService:
    """
    Reusable service for gathering and ordering patient events from domain providers.
    """

    def __init__(self, providers: Optional[Sequence[AbstractTimelineProvider]] = None) -> None:
        self._providers: dict[str, AbstractTimelineProvider] = {}
        if providers:
            for provider in providers:
                self.register_provider(provider)

    def register_provider(self, provider: AbstractTimelineProvider) -> None:
        """Register a new domain timeline provider."""
        self._providers[provider.module_name] = provider
        logger.debug(f"Registered timeline provider: '{provider.module_name}' for event type '{provider.event_type.value}'")

    def unregister_provider(self, module_name: str) -> None:
        """Unregister an existing provider by module name."""
        if module_name in self._providers:
            del self._providers[module_name]

    def get_providers(self) -> list[AbstractTimelineProvider]:
        """Return list of active registered providers."""
        return list(self._providers.values())

    async def get_patient_timeline(
        self,
        filter_params: TimelineFilter,
        db: Optional[AsyncSession] = None,
    ) -> PatientTimelineResponse:
        """
        Aggregate, filter, sort chronologically, and paginate patient timeline events.
        """
        # Determine which providers match requested filters
        active_providers: list[AbstractTimelineProvider] = []
        for provider in self._providers.values():
            if filter_params.event_types and provider.event_type not in filter_params.event_types:
                continue
            if filter_params.source_modules and provider.module_name not in filter_params.source_modules:
                continue
            active_providers.append(provider)

        # Gather events concurrently from active providers
        if not active_providers:
            return PatientTimelineResponse(
                patient_id=filter_params.patient_id,
                total_events=0,
                page=filter_params.page,
                page_size=filter_params.page_size,
                total_pages=0,
                events=[],
            )

        tasks = [provider.fetch_events(filter_params, db=db) for provider in active_providers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        merged_events: list[TimelineEvent] = []
        for provider, res in zip(active_providers, results):
            if isinstance(res, Exception):
                logger.error(f"Error fetching timeline events from '{provider.module_name}': {res}")
                continue
            merged_events.extend(res)

        # Post-filter by date range, hospital, doctor & search query if provided
        filtered_events: list[TimelineEvent] = []
        for event in merged_events:
            meta = event.metadata or {}

            # Date Range Filter
            if filter_params.start_date and event.timestamp < filter_params.start_date:
                continue
            if filter_params.end_date and event.timestamp > filter_params.end_date:
                continue

            # Hospital Filter (by UUID or string match)
            if filter_params.hospital_id:
                event_h_id = meta.get("hospital_id")
                if not event_h_id or str(event_h_id) != str(filter_params.hospital_id):
                    continue

            if filter_params.hospital:
                h_str = filter_params.hospital.lower()
                event_h_name = str(meta.get("hospital_name", "")).lower()
                event_h_id = str(meta.get("hospital_id", "")).lower()
                desc_match = h_str in (event.description or "").lower()
                title_match = h_str in event.title.lower()
                if not (h_str in event_h_name or h_str in event_h_id or title_match or desc_match):
                    continue

            # Doctor Filter (by UUID or string match)
            if filter_params.doctor_id:
                event_d_id = meta.get("doctor_id") or meta.get("administered_by")
                if not event_d_id or str(event_d_id) != str(filter_params.doctor_id):
                    continue

            if filter_params.doctor:
                doc_str = filter_params.doctor.lower()
                event_d_name = str(meta.get("provider_name", "") or meta.get("doctor_name", "")).lower()
                event_d_id = str(meta.get("doctor_id", "") or meta.get("administered_by", "")).lower()
                desc_match = doc_str in (event.description or "").lower()
                title_match = doc_str in event.title.lower()
                if not (doc_str in event_d_name or doc_str in event_d_id or title_match or desc_match):
                    continue

            # Category Filter
            if filter_params.category:
                cat_str = filter_params.category.lower().strip()
                event_type_str = event.event_type.value.lower()
                source_mod_str = event.source_module.lower()
                meta_cat_str = str(meta.get("category", "")).lower()
                title_str = event.title.lower()
                if not (
                    cat_str in event_type_str
                    or cat_str in source_mod_str
                    or cat_str in meta_cat_str
                    or cat_str in title_str
                ):
                    continue

            # Search Query Filter
            if filter_params.search_query:
                q = filter_params.search_query.lower()
                title_match = q in event.title.lower()
                desc_match = event.description and q in event.description.lower()
                if not (title_match or desc_match):
                    continue

            filtered_events.append(event)

        # Chronological sorting (ASC or DESC)
        reverse = filter_params.sort_order == TimelineSortOrder.DESC
        filtered_events.sort(key=lambda ev: ev.timestamp, reverse=reverse)

        # Pagination
        total_events = len(filtered_events)
        total_pages = math.ceil(total_events / filter_params.page_size) if total_events > 0 else 0
        start_idx = (filter_params.page - 1) * filter_params.page_size
        end_idx = start_idx + filter_params.page_size
        paginated_events = filtered_events[start_idx:end_idx]

        return PatientTimelineResponse(
            patient_id=filter_params.patient_id,
            total_events=total_events,
            page=filter_params.page,
            page_size=filter_params.page_size,
            total_pages=total_pages,
            events=paginated_events,
        )
