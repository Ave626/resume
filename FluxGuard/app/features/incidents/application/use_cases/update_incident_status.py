from dataclasses import dataclass

from app.core.domain.exceptions import BusinessRuleViolationError
from app.core.domain.value_objects import IncidentId, ProjectId, UserId
from app.features.incidents.application.interfaces import IIncidentUnitOfWork
from app.features.incidents.application.use_cases._helpers import (
    get_owned_incident,
)
from app.features.incidents.domain import Incident, IncidentStatus


@dataclass(slots=True, frozen=True)
class UpdateIncidentStatusCommand:
    project_id: ProjectId
    incident_id: IncidentId
    user_id: UserId
    status: IncidentStatus
    resolution_note: str | None = None


class UpdateIncidentStatusUseCase:
    def __init__(self, uow: IIncidentUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self, command: UpdateIncidentStatusCommand
    ) -> Incident:
        async with self._uow as uow:
            incident = await get_owned_incident(
                uow,
                command.project_id,
                command.incident_id,
                command.user_id,
            )
            if command.status == IncidentStatus.INVESTIGATING:
                incident.start_investigation()
            elif command.status == IncidentStatus.RESOLVED:
                incident.resolve(note=command.resolution_note)
            elif command.status == IncidentStatus.FALSE_POSITIVE:
                incident.mark_false_positive(note=command.resolution_note)
            else:
                raise BusinessRuleViolationError(
                    f"Cannot transition incident to '{command.status.value}'."
                )

            await uow.incidents.update(incident)
            await uow.commit()
            return incident
