from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.domain.value_objects import IncidentId, ProjectId, UserId
from app.features.auth.domain import User
from app.features.auth.presentation.dependencies import get_current_user
from app.features.incidents.application import (
    GetIncidentCommand,
    GetIncidentUseCase,
    ListProjectIncidentsCommand,
    ListProjectIncidentsUseCase,
    UpdateIncidentStatusCommand,
    UpdateIncidentStatusUseCase,
)
from app.features.incidents.domain import Incident, IncidentStatus
from app.features.incidents.presentation.dependencies import (
    get_incident_use_case,
    get_list_project_incidents_use_case,
    get_update_incident_status_use_case,
)
from app.features.incidents.presentation.schemas import (
    IncidentResponse,
    UpdateIncidentStatusRequest,
)

router = APIRouter(prefix="/projects/{project_id}/incidents")


def _to_response(incident: Incident) -> IncidentResponse:
    return IncidentResponse(
        id=incident.id,
        project_id=incident.project_id,
        rule_id=incident.rule_id,
        client_ip=incident.client_ip.value,
        path=incident.path,
        severity=incident.severity,
        incident_type=incident.incident_type,
        event_count=incident.event_count,
        first_seen_at=incident.first_seen_at,
        last_seen_at=incident.last_seen_at,
        status=incident.status,
        resolved_at=incident.resolved_at,
        resolution_note=incident.resolution_note,
    )


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[IncidentResponse],
)
async def list_project_incidents(
    project_id: UUID,
    incident_status: IncidentStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    use_case: ListProjectIncidentsUseCase = Depends(
        get_list_project_incidents_use_case
    ),
) -> list[IncidentResponse]:
    incidents = await use_case.execute(
        ListProjectIncidentsCommand(
            project_id=ProjectId(project_id),
            user_id=UserId(current_user.id),
            status=incident_status,
            limit=limit,
            offset=offset,
        )
    )
    return [_to_response(item) for item in incidents]


@router.get(
    "/{incident_id}",
    status_code=status.HTTP_200_OK,
    response_model=IncidentResponse,
)
async def get_incident(
    project_id: UUID,
    incident_id: UUID,
    current_user: User = Depends(get_current_user),
    use_case: GetIncidentUseCase = Depends(get_incident_use_case),
) -> IncidentResponse:
    incident = await use_case.execute(
        GetIncidentCommand(
            project_id=ProjectId(project_id),
            incident_id=IncidentId(incident_id),
            user_id=UserId(current_user.id),
        )
    )
    return _to_response(incident)


@router.patch(
    "/{incident_id}/status",
    status_code=status.HTTP_200_OK,
    response_model=IncidentResponse,
)
async def update_incident_status(
    project_id: UUID,
    incident_id: UUID,
    body: UpdateIncidentStatusRequest,
    current_user: User = Depends(get_current_user),
    use_case: UpdateIncidentStatusUseCase = Depends(
        get_update_incident_status_use_case
    ),
) -> IncidentResponse:
    incident = await use_case.execute(
        UpdateIncidentStatusCommand(
            project_id=ProjectId(project_id),
            incident_id=IncidentId(incident_id),
            user_id=UserId(current_user.id),
            status=body.status,
            resolution_note=body.resolution_note,
        )
    )
    return _to_response(incident)
