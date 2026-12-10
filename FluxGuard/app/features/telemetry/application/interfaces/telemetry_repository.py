from abc import ABC, abstractmethod
from datetime import datetime
from app.core.domain.value_objects import ProjectId
from app.features.telemetry.domain import ProjectStats, TelemetryRecord


class ITelemetryRepository(ABC):
    @abstractmethod
    async def bulk_insert(self, records: list[TelemetryRecord]) -> None:
        raise NotImplementedError

    @abstractmethod
    async def get_project_stats(
        self, project_id: ProjectId, since: datetime
    ) -> ProjectStats:
        raise NotImplementedError
