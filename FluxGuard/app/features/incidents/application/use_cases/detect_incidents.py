from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from app.core.domain.exceptions import InvalidValueObjectError
from app.core.domain.value_objects import IncidentId, IpAddress, ProjectId, RuleId
from app.features.incidents.application.interfaces import IIncidentUnitOfWork
from app.features.incidents.domain import (
    Incident,
    IncidentSeverity,
    IncidentType,
)
from app.features.telemetry.domain.telemetry import TelemetryRecord


@dataclass(slots=True)
class _AggregatedSignal:
    project_id: ProjectId
    client_ip: IpAddress
    path: str
    incident_type: IncidentType
    rule_id: RuleId | None
    count: int
    first_seen_at: datetime
    last_seen_at: datetime


def _map_incident_type(decision: str) -> IncidentType:
    if decision == "rate_limit":
        return IncidentType.RATE_LIMIT_SPIKE
    if decision == "block":
        return IncidentType.RULE_VIOLATION
    return IncidentType.BOT_ACTIVITY


def _severity_for_count(count: int) -> IncidentSeverity:
    if count >= 100:
        return IncidentSeverity.CRITICAL
    if count >= 25:
        return IncidentSeverity.HIGH
    if count >= 5:
        return IncidentSeverity.MEDIUM
    return IncidentSeverity.LOW


class DetectIncidentsFromTelemetryUseCase:
    """Aggregate non-allow telemetry records into active or new incidents."""

    def __init__(self, uow: IIncidentUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, records: Sequence[TelemetryRecord]) -> int:
        grouped: dict[
            tuple[ProjectId, str, str, IncidentType], _AggregatedSignal
        ] = {}

        for record in records:
            if record.decision == "allow" or not record.path.strip():
                continue
            try:
                ip = IpAddress(record.client_ip)
            except InvalidValueObjectError:
                continue

            incident_type = _map_incident_type(record.decision)
            key = (record.project_id, ip.value, record.path, incident_type)
            rule_id = RuleId(record.rule_id) if record.rule_id else None

            existing_group = grouped.get(key)
            if existing_group is None:
                grouped[key] = _AggregatedSignal(
                    project_id=record.project_id,
                    client_ip=ip,
                    path=record.path,
                    incident_type=incident_type,
                    rule_id=rule_id,
                    count=1,
                    first_seen_at=record.created_at,
                    last_seen_at=record.created_at,
                )
            else:
                existing_group.count += 1
                if record.created_at < existing_group.first_seen_at:
                    existing_group.first_seen_at = record.created_at
                if record.created_at > existing_group.last_seen_at:
                    existing_group.last_seen_at = record.created_at
                if existing_group.rule_id is None and rule_id is not None:
                    existing_group.rule_id = rule_id

        if not grouped:
            return 0

        affected = 0
        async with self._uow as uow:
            for signal in grouped.values():
                active = await uow.incidents.find_active(
                    project_id=signal.project_id,
                    client_ip=signal.client_ip,
                    path=signal.path,
                    incident_type=signal.incident_type,
                )
                if active is not None:
                    new_total = active.event_count + signal.count
                    active.record_occurrence(
                        occurred_at=signal.last_seen_at,
                        count=signal.count,
                        severity=_severity_for_count(new_total),
                    )
                    await uow.incidents.update(active)
                else:
                    incident = Incident(
                        id=IncidentId(uuid4()),
                        project_id=signal.project_id,
                        rule_id=signal.rule_id,
                        client_ip=signal.client_ip,
                        path=signal.path,
                        severity=_severity_for_count(signal.count),
                        incident_type=signal.incident_type,
                        event_count=signal.count,
                        first_seen_at=signal.first_seen_at,
                        last_seen_at=signal.last_seen_at,
                    )
                    await uow.incidents.add(incident)
                affected += 1
            await uow.commit()

        return affected
