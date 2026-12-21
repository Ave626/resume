from datetime import UTC, datetime, timedelta
from types import TracebackType
from uuid import uuid4
import pytest

from app.core.application.exceptions import ForbiddenError
from app.core.domain.exceptions import BusinessRuleViolationError
from app.core.domain.value_objects import (
    IncidentId,
    IpAddress,
    ProjectId,
    UserId,
)
from app.features.incidents.application import (
    DetectIncidentsFromTelemetryUseCase,
    GetIncidentCommand,
    GetIncidentUseCase,
    IIncidentRepository,
    IIncidentUnitOfWork,
    ListProjectIncidentsCommand,
    ListProjectIncidentsUseCase,
    UpdateIncidentStatusCommand,
    UpdateIncidentStatusUseCase,
)
from app.features.incidents.domain import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentType,
)
from app.features.projects.application.interfaces import ProjectRepository
from app.features.projects.domain import Project
from app.features.telemetry.domain.telemetry import TelemetryRecord


class _InMemoryProjectRepo(ProjectRepository):
    def __init__(self) -> None:
        self.items: dict[ProjectId, Project] = {}

    async def get_by_api_key(self, api_key: str) -> Project | None:
        return None

    async def get_by_user_id(self, user_id: UserId) -> list[Project]:
        return [p for p in self.items.values() if p.user_id == user_id]

    async def get_by_id(self, project_id: ProjectId) -> Project | None:
        return self.items.get(project_id)

    async def add(self, project: Project) -> None:
        self.items[project.id] = project

    async def delete(self, project: Project) -> None:
        self.items.pop(project.id, None)

    async def update(self, project: Project) -> None:
        self.items[project.id] = project


class _InMemoryIncidentRepo(IIncidentRepository):
    def __init__(self) -> None:
        self.items: dict[IncidentId, Incident] = {}

    async def add(self, incident: Incident) -> None:
        self.items[incident.id] = incident

    async def get_by_id(self, incident_id: IncidentId) -> Incident | None:
        return self.items.get(incident_id)

    async def find_active(
        self,
        project_id: ProjectId,
        client_ip: IpAddress,
        path: str,
        incident_type: IncidentType,
    ) -> Incident | None:
        for inc in self.items.values():
            if (
                not inc.is_closed
                and inc.project_id == project_id
                and inc.client_ip == client_ip
                and inc.path == path
                and inc.incident_type == incident_type
            ):
                return inc
        return None

    async def list_by_project_id(
        self,
        project_id: ProjectId,
        status: IncidentStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Incident]:
        result = [
            inc
            for inc in self.items.values()
            if inc.project_id == project_id
            and (status is None or inc.status == status)
        ]
        result.sort(key=lambda x: x.last_seen_at, reverse=True)
        return result[offset : offset + limit]

    async def update(self, incident: Incident) -> None:
        self.items[incident.id] = incident


class _FakeIncidentUow(IIncidentUnitOfWork):
    def __init__(
        self,
        incidents: _InMemoryIncidentRepo,
        projects: _InMemoryProjectRepo,
    ) -> None:
        self.incidents = incidents
        self.projects = projects
        self.committed = False

    async def __aenter__(self) -> "_FakeIncidentUow":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        return None

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        return None


def _seed_project(
    projects_repo: _InMemoryProjectRepo, user_id: UserId
) -> Project:
    now = datetime.now(tz=UTC)
    project = Project(
        id=ProjectId(uuid4()),
        user_id=user_id,
        name="Test Project",
        api_key="fg_live_test123",
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    projects_repo.items[project.id] = project
    return project


async def test_detect_incidents_aggregates_and_deduplicates_telemetry() -> None:
    incidents_repo = _InMemoryIncidentRepo()
    projects_repo = _InMemoryProjectRepo()
    uow = _FakeIncidentUow(incidents_repo, projects_repo)
    detector = DetectIncidentsFromTelemetryUseCase(uow)

    project_id = ProjectId(uuid4())
    now = datetime.now(tz=UTC)
    batch_1 = [
        TelemetryRecord(
            id=uuid4(),
            project_id=project_id,
            client_ip="10.0.0.1",
            path="/login",
            method="POST",
            decision="allow",
            rule_id=None,
            reason=None,
            latency_ms=1.0,
            created_at=now,
        ),
        *[
            TelemetryRecord(
                id=uuid4(),
                project_id=project_id,
                client_ip="10.0.0.2",
                path="/login",
                method="POST",
                decision="rate_limit",
                rule_id=None,
                reason="rate_limit_exceeded",
                latency_ms=2.0,
                created_at=now + timedelta(seconds=i),
            )
            for i in range(5)
        ],
    ]

    affected = await detector.execute(batch_1)
    assert affected == 1
    assert uow.committed is True
    assert len(incidents_repo.items) == 1

    created = next(iter(incidents_repo.items.values()))
    assert created.event_count == 5
    assert created.severity == IncidentSeverity.MEDIUM
    assert created.incident_type == IncidentType.RATE_LIMIT_SPIKE

    batch_2 = [
        TelemetryRecord(
            id=uuid4(),
            project_id=project_id,
            client_ip="10.0.0.2",
            path="/login",
            method="POST",
            decision="rate_limit",
            rule_id=None,
            reason="rate_limit_exceeded",
            latency_ms=2.0,
            created_at=now + timedelta(seconds=30),
        )
        for _ in range(20)
    ]
    await detector.execute(batch_2)
    assert len(incidents_repo.items) == 1
    assert created.event_count == 25
    assert created.severity == IncidentSeverity.HIGH


async def test_list_get_and_update_incident_status_for_owner() -> None:
    incidents_repo = _InMemoryIncidentRepo()
    projects_repo = _InMemoryProjectRepo()
    uow = _FakeIncidentUow(incidents_repo, projects_repo)

    owner_id = UserId(uuid4())
    other_id = UserId(uuid4())
    project = _seed_project(projects_repo, owner_id)

    now = datetime.now(tz=UTC)
    incident = Incident(
        id=IncidentId(uuid4()),
        project_id=project.id,
        client_ip=IpAddress("203.0.113.5"),
        path="/admin",
        severity=IncidentSeverity.HIGH,
        incident_type=IncidentType.RULE_VIOLATION,
        event_count=12,
        first_seen_at=now,
        last_seen_at=now,
    )
    incidents_repo.items[incident.id] = incident

    listed = await ListProjectIncidentsUseCase(uow).execute(
        ListProjectIncidentsCommand(project_id=project.id, user_id=owner_id)
    )
    assert len(listed) == 1

    fetched = await GetIncidentUseCase(uow).execute(
        GetIncidentCommand(
            project_id=project.id,
            incident_id=incident.id,
            user_id=owner_id,
        )
    )
    assert fetched.id == incident.id

    with pytest.raises(ForbiddenError):
        await GetIncidentUseCase(uow).execute(
            GetIncidentCommand(
                project_id=project.id,
                incident_id=incident.id,
                user_id=other_id,
            )
        )

    updated = await UpdateIncidentStatusUseCase(uow).execute(
        UpdateIncidentStatusCommand(
            project_id=project.id,
            incident_id=incident.id,
            user_id=owner_id,
            status=IncidentStatus.RESOLVED,
            resolution_note="Mitigated",
        )
    )
    assert updated.status == IncidentStatus.RESOLVED
    assert updated.resolution_note == "Mitigated"

    with pytest.raises(BusinessRuleViolationError):
        await UpdateIncidentStatusUseCase(uow).execute(
            UpdateIncidentStatusCommand(
                project_id=project.id,
                incident_id=incident.id,
                user_id=owner_id,
                status=IncidentStatus.OPEN,
            )
        )
