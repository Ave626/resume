from dataclasses import dataclass
from datetime import datetime
from app.features.inspection.domain import InspectDecision


@dataclass(slots=True, frozen=True)
class RateLimitCheckResult:
    allowed: bool
    remaining: int
    retry_after_seconds: int


@dataclass(slots=True, frozen=True)
class TelemetryEvent:
    project_id: str
    client_ip: str
    path: str
    method: str
    decision: InspectDecision
    rule_id: str | None
    reason: str | None
    latency_ms: float
    timestamp: datetime

