from datetime import UTC, datetime
from types import TracebackType
from uuid import uuid4
import pytest
from app.core.application.exceptions import ForbiddenError
from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.application.interfaces import ProjectRepository
from app.features.projects.domain import Project
from app.features.telemetry.application.interfaces import (
    ITelemetryRepository,
    ITelemetryUnitOfWork,
)
from app.features.telemetry.application.use_cases import (
    GetProjectStatsCommand,
    GetProjectStatsUseCase,
)
from app.features.telemetry.domain import ProjectStats, TelemetryRecord


class _FakeProjectRepo(ProjectRepository):
    def __init__(self, project: Project) -> None:
        self._projects = {project.id: project}

    async def get_by_api_key(self, api_key: str) -> Project | None:
        return None

    async def get_by_user_id(self, user_id: UserId) -> list[Project]:
        return []

    async def get_by_id(self, project_id: ProjectId) -> Project | None:
        return self._projects.get(project_id)

    async def add(self, project: Project) -> None:
        return None

    async def delete(self, project: Project) -> None:
        return None

    async def update(self, project: Project) -> None:
        return None


class _FakeTelemetryRepo(ITelemetryRepository):
    def __init__(self, stats: ProjectStats) -> None:
        self._stats = stats
        self.last_since: datetime | None = None

    async def bulk_insert(self, records: list[TelemetryRecord]) -> None:
        return None

    async def get_project_stats(
        self, project_id: ProjectId, since: datetime
    ) -> ProjectStats:
        self.last_since = since
        return self._stats


class _FakeTelemetryUow(ITelemetryUnitOfWork):
    def __init__(self, project: Project, stats: ProjectStats) -> None:
        self.projects = _FakeProjectRepo(project)
        self.telemetry = _FakeTelemetryRepo(stats)

    async def __aenter__(self) -> "_FakeTelemetryUow":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        return None

    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


async def test_get_project_stats_enforces_ownership_and_passes_since() -> None:
    owner = UserId(uuid4())
    other = UserId(uuid4())
    now = datetime.now(tz=UTC)
    project = Project(
        id=ProjectId(uuid4()),
        user_id=owner,
        name="API",
        api_key="fg_live_test",
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    expected = ProjectStats(
        project_id=project.id,
        total_requests=10,
        allowed_requests=8,
        blocked_requests=1,
        rate_limited_requests=1,
        avg_latency_ms=1.5,
        top_blocked_ips=[("1.2.3.4", 2)],
        top_paths=[("/login", 10)],
    )
    uow = _FakeTelemetryUow(project, expected)

    result = await GetProjectStatsUseCase(uow).execute(
        GetProjectStatsCommand(project_id=project.id, user_id=owner, hours=24)
    )
    assert result == expected
    assert uow.telemetry.last_since is not None

    with pytest.raises(ForbiddenError):
        await GetProjectStatsUseCase(uow).execute(
            GetProjectStatsCommand(project_id=project.id, user_id=other, hours=24)
        )
