from dataclasses import dataclass

from app.core.domain.value_objects import IncidentId, ProjectId, UserId
from app.features.incidents.application.interfaces import IIncidentUnitOfWork
from app.features.incidents.application.use_cases._helpers import (
    get_owned_incident,
)
from app.features.incidents.domain import Incident


@dataclass(slots=True, frozen=True)
class GetIncidentCommand:
    project_id: ProjectId
    incident_id: IncidentId
    user_id: UserId


class GetIncidentUseCase:
    def __init__(self, uow: IIncidentUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, command: GetIncidentCommand) -> Incident:
        async with self._uow as uow:
            return await get_owned_incident(
                uow,
                command.project_id,
                command.incident_id,
                command.user_id,
            )
