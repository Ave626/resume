from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from app.core.domain.value_objects import ProjectId


@dataclass(slots=True, frozen=True)
class TelemetryRecord:
    id: UUID
    project_id: ProjectId
    client_ip: str
    path: str
    method: str
    decision: str
    rule_id: UUID | None
    reason: str | None
    latency_ms: float
    created_at: datetime


@dataclass(slots=True, frozen=True)
class ProjectStats:
    project_id: UUID
    total_requests: int
    allowed_requests: int
    blocked_requests: int
    rate_limited_requests: int
    avg_latency_ms: float
    top_blocked_ips: list[tuple[str, int]]
    top_paths: list[tuple[str, int]]
