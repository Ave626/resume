from fastapi import Depends

from app.core.infrastructure.database.database import session_factory
from app.features.incidents.application import (
    GetIncidentUseCase,
    ListProjectIncidentsUseCase,
    UpdateIncidentStatusUseCase,
)
from app.features.incidents.infrastructure import SqlAlchemyIncidentUnitOfWork


def get_incident_uow() -> SqlAlchemyIncidentUnitOfWork:
    return SqlAlchemyIncidentUnitOfWork(session_factory)


def get_list_project_incidents_use_case(
    uow: SqlAlchemyIncidentUnitOfWork = Depends(get_incident_uow),
) -> ListProjectIncidentsUseCase:
    return ListProjectIncidentsUseCase(uow)


def get_incident_use_case(
    uow: SqlAlchemyIncidentUnitOfWork = Depends(get_incident_uow),
) -> GetIncidentUseCase:
    return GetIncidentUseCase(uow)


def get_update_incident_status_use_case(
    uow: SqlAlchemyIncidentUnitOfWork = Depends(get_incident_uow),
) -> UpdateIncidentStatusUseCase:
    return UpdateIncidentStatusUseCase(uow)
