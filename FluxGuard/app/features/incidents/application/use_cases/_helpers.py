from app.core.domain.exceptions import EntityNotFoundError
from app.core.domain.value_objects import IncidentId, ProjectId, UserId
from app.features.incidents.application.interfaces import IIncidentUnitOfWork
from app.features.incidents.domain import Incident
from app.features.projects.application import get_owned_project


async def get_owned_incident(
    uow: IIncidentUnitOfWork,
    project_id: ProjectId,
    incident_id: IncidentId,
    user_id: UserId,
) -> Incident:
    """Verify project ownership and return incident belonging to that project."""
    await get_owned_project(uow.projects, project_id, user_id)
    incident = await uow.incidents.get_by_id(incident_id)
    if incident is None or incident.project_id != project_id:
        raise EntityNotFoundError("Incident not found.")
    return incident
