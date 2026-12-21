from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from app.features.incidents.application.interfaces.incident_repository import (
    IIncidentRepository,
)
from app.features.projects.application.interfaces import ProjectRepository


class IIncidentUnitOfWork(ABC):
    incidents: IIncidentRepository
    projects: ProjectRepository

    @abstractmethod
    async def __aenter__(self) -> Self:
        raise NotImplementedError

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def commit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def rollback(self) -> None:
        raise NotImplementedError
