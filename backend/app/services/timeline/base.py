"""
Abstract Timeline Provider interface definition.

Future domain modules (Appointments, Diagnoses, Prescriptions, Lab Results,
Medical Documents, Hospital Visits) implement this contract to register event streams.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from app.schemas.core.patient_timeline import (
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
)


class AbstractTimelineProvider(ABC):
    """
    Abstract interface for registering module-specific event streams into Patient Timeline.
    """

    @property
    @abstractmethod
    def event_type(self) -> TimelineEventType:
        """The primary TimelineEventType supplied by this provider."""
        pass

    @property
    @abstractmethod
    def module_name(self) -> str:
        """The originating module identifier (e.g. 'appointments', 'diagnoses', 'prescriptions')."""
        pass

    @abstractmethod
    async def fetch_events(self, filter_params: TimelineFilter) -> Sequence[TimelineEvent]:
        """
        Fetch timeline events for a given patient matching filter parameters.

        Args:
            filter_params: Filtering, pagination, and date range parameters.

        Returns:
            Sequence[TimelineEvent]: Collection of normalized timeline events.
        """
        pass
