from dataclasses import dataclass

from app.core.domain.value_objects import ProjectId, UserId
from app.features.incidents.application.interfaces import IIncidentUnitOfWork
from app.features.incidents.domain import Incident, IncidentStatus
from app.features.projects.application import get_owned_project


@dataclass(slots=True, frozen=True)
class ListProjectIncidentsCommand:
    project_id: ProjectId
    user_id: UserId
    status: IncidentStatus | None = None
    limit: int = 50
    offset: int = 0


class ListProjectIncidentsUseCase:
    def __init__(self, uow: IIncidentUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self, command: ListProjectIncidentsCommand
    ) -> list[Incident]:
        async with self._uow as uow:
            await get_owned_project(
                uow.projects, command.project_id, command.user_id
            )
            return await uow.incidents.list_by_project_id(
                project_id=command.project_id,
                status=command.status,
                limit=command.limit,
                offset=command.offset,
            )
