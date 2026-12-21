from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field

from app.features.incidents.domain import (
    IncidentSeverity,
    IncidentStatus,
    IncidentType,
)


class IncidentResponse(BaseModel):
    id: UUID
    project_id: UUID
    rule_id: UUID | None
    client_ip: str
    path: str
    severity: IncidentSeverity
    incident_type: IncidentType
    event_count: int
    first_seen_at: datetime
    last_seen_at: datetime
    status: IncidentStatus
    resolved_at: datetime | None
    resolution_note: str | None


class UpdateIncidentStatusRequest(BaseModel):
    status: IncidentStatus
    resolution_note: str | None = Field(default=None, max_length=1000)
