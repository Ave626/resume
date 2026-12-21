from abc import ABC, abstractmethod

from app.core.domain.value_objects import IncidentId, IpAddress, ProjectId
from app.features.incidents.domain import Incident, IncidentStatus, IncidentType


class IIncidentRepository(ABC):
    @abstractmethod
    async def add(self, incident: Incident) -> None:
        raise NotImplementedError

    @abstractmethod
    async def get_by_id(self, incident_id: IncidentId) -> Incident | None:
        raise NotImplementedError

    @abstractmethod
    async def find_active(
        self,
        project_id: ProjectId,
        client_ip: IpAddress,
        path: str,
        incident_type: IncidentType,
    ) -> Incident | None:
        raise NotImplementedError

    @abstractmethod
    async def list_by_project_id(
        self,
        project_id: ProjectId,
        status: IncidentStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Incident]:
        raise NotImplementedError

    @abstractmethod
    async def update(self, incident: Incident) -> None:
        raise NotImplementedError
