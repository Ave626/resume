from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from app.core.domain.base import Entity
from app.core.domain.exceptions import (
    BusinessRuleViolationError,
    InvalidValueObjectError,
)
from app.core.domain.value_objects import IncidentId, IpAddress, ProjectId, RuleId


class IncidentStatus(StrEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class IncidentSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentType(StrEnum):
    RATE_LIMIT_SPIKE = "rate_limit_spike"
    RULE_VIOLATION = "rule_violation"
    BOT_ACTIVITY = "bot_activity"


_SEVERITY_ORDER: dict[IncidentSeverity, int] = {
    IncidentSeverity.LOW: 0,
    IncidentSeverity.MEDIUM: 1,
    IncidentSeverity.HIGH: 2,
    IncidentSeverity.CRITICAL: 3,
}

_CLOSED_STATUSES = frozenset(
    {IncidentStatus.RESOLVED, IncidentStatus.FALSE_POSITIVE}
)


@dataclass(slots=True, kw_only=True)
class Incident(Entity[IncidentId]):
    id: IncidentId
    project_id: ProjectId
    rule_id: RuleId | None = None
    client_ip: IpAddress
    path: str
    severity: IncidentSeverity
    incident_type: IncidentType
    event_count: int = 1
    first_seen_at: datetime
    last_seen_at: datetime
    status: IncidentStatus = IncidentStatus.OPEN
    resolved_at: datetime | None = None
    resolution_note: str | None = None

    def __post_init__(self) -> None:
        self._validate()

    @property
    def is_closed(self) -> bool:
        return self.status in _CLOSED_STATUSES

    def _validate(self) -> None:
        if not self.path.strip():
            raise InvalidValueObjectError("Incident path cannot be empty.")
        if self.event_count < 1:
            raise InvalidValueObjectError("Event count must be at least 1.")
        if self.last_seen_at < self.first_seen_at:
            raise InvalidValueObjectError(
                "last_seen_at cannot be earlier than first_seen_at."
            )
        if self.is_closed and self.resolved_at is None:
            raise InvalidValueObjectError(
                "Closed incident must have resolved_at timestamp."
            )
        if not self.is_closed and self.resolved_at is not None:
            raise InvalidValueObjectError(
                "Active incident cannot have resolved_at timestamp."
            )

    def record_occurrence(
        self,
        occurred_at: datetime,
        count: int = 1,
        severity: IncidentSeverity | None = None,
    ) -> None:
        if self.is_closed:
            raise BusinessRuleViolationError(
                "Cannot record occurrence on a closed incident."
            )
        if count < 1:
            raise InvalidValueObjectError("Occurrence count must be at least 1.")
        self.event_count += count
        if occurred_at > self.last_seen_at:
            self.last_seen_at = occurred_at
        if (
            severity is not None
            and _SEVERITY_ORDER[severity] > _SEVERITY_ORDER[self.severity]
        ):
            self.severity = severity

    def start_investigation(self) -> None:
        if self.status != IncidentStatus.OPEN:
            raise BusinessRuleViolationError(
                f"Cannot start investigation from status '{self.status.value}'."
            )
        self.status = IncidentStatus.INVESTIGATING

    def resolve(self, note: str | None = None) -> None:
        self._close(IncidentStatus.RESOLVED, note)

    def mark_false_positive(self, note: str | None = None) -> None:
        self._close(IncidentStatus.FALSE_POSITIVE, note)

    def _close(self, target_status: IncidentStatus, note: str | None) -> None:
        if self.is_closed:
            raise BusinessRuleViolationError("Incident is already closed.")
        self.status = target_status
        self.resolved_at = datetime.now(tz=UTC)
        self.resolution_note = note.strip() if note and note.strip() else None
