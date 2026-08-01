"""
Sync Job Scheduler for Recurring Integration Schedules.
"""

import logging, uuid
from typing import Any, Callable, Optional, Union

from pydantic import BaseModel, Field

from app.services.integration.sync.config import SyncJobConfig

logger = logging.getLogger(__name__)


class ScheduledTask(BaseModel):
    """Value object for a registered scheduled sync task."""

    task_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    job_config: SyncJobConfig = Field(...)
    is_active: bool = Field(True)
    execution_count: int = Field(0, ge=0)


class SyncJobScheduler:
    """
    Manages recurring cron and interval-based background synchronization job schedules.
    """

    def __init__(self) -> None:
        self._tasks: dict[str, ScheduledTask] = {}

    def schedule_job(self, config: SyncJobConfig) -> ScheduledTask:
        """
        Register a recurring sync job in the scheduler.

        :param config: SyncJobConfig payload.
        :return: ScheduledTask instance.
        """
        task_key = str(config.job_id)
        task = ScheduledTask(job_config=config)
        self._tasks[task_key] = task
        logger.info("Scheduled sync job '%s' (interval: %s mins, cron: %s)", task_key, config.interval_minutes, config.cron_schedule)
        return task

    def get_task(self, job_id: Union[str, uuid.UUID]) -> Optional[ScheduledTask]:
        """Retrieve a scheduled task by job UUID."""
        return self._tasks.get(str(job_id))

    def trigger_task_execution(self, job_id: Union[str, uuid.UUID]) -> bool:
        """Simulate manual or scheduler trigger execution of a job."""
        task = self.get_task(job_id)
        if not task or not task.is_active:
            return False

        task.execution_count += 1
        logger.info("Executed scheduled sync job '%s' (run count: %d)", job_id, task.execution_count)
        return True

    def cancel_job(self, job_id: Union[str, uuid.UUID]) -> bool:
        """Cancel a scheduled job."""
        task = self.get_task(job_id)
        if task:
            task.is_active = False
            logger.info("Cancelled scheduled sync job '%s'", job_id)
            return True
        return False
