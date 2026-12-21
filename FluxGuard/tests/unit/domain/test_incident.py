from datetime import UTC, datetime, timedelta
from uuid import uuid4
import pytest

from app.core.domain.exceptions import (
    BusinessRuleViolationError,
    InvalidValueObjectError,
)
from app.core.domain.value_objects import IncidentId, IpAddress, ProjectId
from app.features.incidents.domain import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentType,
)


def _make_incident(**overrides) -> Incident:
    now = datetime.now(tz=UTC)
    defaults = {
        "id": IncidentId(uuid4()),
        "project_id": ProjectId(uuid4()),
        "rule_id": None,
        "client_ip": IpAddress("192.168.1.10"),
        "path": "/login",
        "severity": IncidentSeverity.LOW,
        "incident_type": IncidentType.RATE_LIMIT_SPIKE,
        "event_count": 1,
        "first_seen_at": now,
        "last_seen_at": now,
        "status": IncidentStatus.OPEN,
        "resolved_at": None,
        "resolution_note": None,
    }
    defaults.update(overrides)
    return Incident(**defaults)


def test_incident_record_occurrence_updates_count_time_and_severity() -> None:
    incident = _make_incident()
    later = incident.last_seen_at + timedelta(seconds=15)

    incident.record_occurrence(
        occurred_at=later,
        count=24,
        severity=IncidentSeverity.HIGH,
    )

    assert incident.event_count == 25
    assert incident.last_seen_at == later
    assert incident.severity == IncidentSeverity.HIGH


def test_incident_record_occurrence_does_not_downgrade_severity() -> None:
    incident = _make_incident(severity=IncidentSeverity.CRITICAL)
    incident.record_occurrence(
        occurred_at=incident.last_seen_at + timedelta(seconds=5),
        count=2,
        severity=IncidentSeverity.LOW,
    )
    assert incident.severity == IncidentSeverity.CRITICAL


def test_incident_lifecycle_transitions() -> None:
    incident = _make_incident()
    incident.start_investigation()
    assert incident.status == IncidentStatus.INVESTIGATING

    incident.resolve(note="  Blocked subnet  ")
    assert incident.status == IncidentStatus.RESOLVED
    assert incident.resolved_at is not None
    assert incident.resolution_note == "Blocked subnet"

    with pytest.raises(BusinessRuleViolationError):
        incident.mark_false_positive()

    with pytest.raises(BusinessRuleViolationError):
        incident.record_occurrence(occurred_at=datetime.now(tz=UTC))


def test_incident_cannot_start_investigation_when_not_open() -> None:
    incident = _make_incident(
        status=IncidentStatus.RESOLVED,
        resolved_at=datetime.now(tz=UTC),
    )
    with pytest.raises(BusinessRuleViolationError):
        incident.start_investigation()


def test_incident_validation_rejects_invalid_state() -> None:
    now = datetime.now(tz=UTC)
    with pytest.raises(InvalidValueObjectError):
        _make_incident(path="   ")
    with pytest.raises(InvalidValueObjectError):
        _make_incident(event_count=0)
    with pytest.raises(InvalidValueObjectError):
        _make_incident(first_seen_at=now, last_seen_at=now - timedelta(seconds=1))
    with pytest.raises(InvalidValueObjectError):
        _make_incident(status=IncidentStatus.RESOLVED, resolved_at=None)
    with pytest.raises(InvalidValueObjectError):
        _make_incident(status=IncidentStatus.OPEN, resolved_at=now)
