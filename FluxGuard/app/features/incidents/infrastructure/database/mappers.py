from app.core.domain.value_objects import (
    IncidentId,
    IpAddress,
    ProjectId,
    RuleId,
)
from app.features.incidents.domain import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentType,
)
from app.features.incidents.infrastructure.database.models import IncidentModel


class IncidentMapper:
    @staticmethod
    def to_domain(model: IncidentModel) -> Incident:
        return Incident(
            id=IncidentId(model.id),
            project_id=ProjectId(model.project_id),
            rule_id=RuleId(model.rule_id) if model.rule_id else None,
            client_ip=IpAddress(model.client_ip),
            path=model.path,
            severity=IncidentSeverity(model.severity),
            incident_type=IncidentType(model.incident_type),
            event_count=model.event_count,
            first_seen_at=model.first_seen_at,
            last_seen_at=model.last_seen_at,
            status=IncidentStatus(model.status),
            resolved_at=model.resolved_at,
            resolution_note=model.resolution_note,
        )

    @staticmethod
    def to_model(entity: Incident) -> IncidentModel:
        return IncidentModel(
            id=entity.id,
            project_id=entity.project_id,
            rule_id=entity.rule_id,
            client_ip=entity.client_ip.value,
            path=entity.path,
            severity=entity.severity.value,
            incident_type=entity.incident_type.value,
            event_count=entity.event_count,
            first_seen_at=entity.first_seen_at,
            last_seen_at=entity.last_seen_at,
            status=entity.status.value,
            resolved_at=entity.resolved_at,
            resolution_note=entity.resolution_note,
        )
