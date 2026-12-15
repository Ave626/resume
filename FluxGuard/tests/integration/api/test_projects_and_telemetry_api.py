from datetime import UTC, datetime
from types import TracebackType
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
from app.core.domain.value_objects import ProjectId, UserId
from app.features.auth.domain import User, UserRole
from app.features.auth.presentation.dependencies import get_current_user
from app.features.projects.application.interfaces import (
    IProjectUnitOfWork,
    ProjectRepository,
)
from app.features.projects.application.use_cases import (
    CreateProjectUseCase,
    GetUserProjectsUseCase,
)
from app.features.projects.domain import Project
from app.features.projects.presentation.dependencies import (
    get_create_project_use_case,
    get_user_projects_use_case,
)
from app.features.telemetry.application.interfaces import (
    ITelemetryRepository,
    ITelemetryUnitOfWork,
)
from app.features.telemetry.application.use_cases import GetProjectStatsUseCase
from app.features.telemetry.domain import ProjectStats, TelemetryRecord
from app.features.telemetry.presentation.dependencies import (
    get_project_stats_use_case,
)
from app.main import app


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


class _InMemoryProjectUow(IProjectUnitOfWork):
    def __init__(self, repo: _InMemoryProjectRepo) -> None:
        self.projects = repo

    async def __aenter__(self) -> "_InMemoryProjectUow":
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


class _InMemoryTelemetryRepo(ITelemetryRepository):
    async def bulk_insert(self, records: list[TelemetryRecord]) -> None:
        return None

    async def get_project_stats(
        self, project_id: ProjectId, since: datetime
    ) -> ProjectStats:
        return ProjectStats(
            project_id=project_id,
            total_requests=3,
            allowed_requests=2,
            blocked_requests=1,
            rate_limited_requests=0,
            avg_latency_ms=1.25,
            top_blocked_ips=[("1.1.1.1", 1)],
            top_paths=[("/login", 3)],
        )


class _InMemoryTelemetryUow(ITelemetryUnitOfWork):
    def __init__(self, repo: _InMemoryProjectRepo) -> None:
        self.projects = repo
        self.telemetry = _InMemoryTelemetryRepo()

    async def __aenter__(self) -> "_InMemoryTelemetryUow":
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


async def test_projects_masking_and_telemetry_stats_api() -> None:
    user = User(
        id=UserId(uuid4()),
        fullname="Test",
        email="test@example.com",
        role=UserRole.CLIENT,
        is_active=True,
        created_at=datetime.now(tz=UTC),
    )
    repo = _InMemoryProjectRepo()
    try:
        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[get_create_project_use_case] = lambda: (
            CreateProjectUseCase(_InMemoryProjectUow(repo))
        )
        app.dependency_overrides[get_user_projects_use_case] = lambda: (
            GetUserProjectsUseCase(_InMemoryProjectUow(repo))
        )
        app.dependency_overrides[get_project_stats_use_case] = lambda: (
            GetProjectStatsUseCase(_InMemoryTelemetryUow(repo))
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            created = await client.post("/api/v1/projects", json={"name": "Shop"})
            assert created.status_code == 201
            body = created.json()
            assert body["api_key"].startswith("fg_live_")
            assert "..." not in body["api_key"]

            listed = await client.get("/api/v1/projects")
            assert listed.status_code == 200
            assert "..." in listed.json()[0]["api_key"]

            stats = await client.get(
                f"/api/v1/projects/{body['id']}/telemetry/stats?hours=24"
            )
            assert stats.status_code == 200
            stats_json = stats.json()
            assert stats_json["total_requests"] == 3
            assert stats_json["top_blocked_ips"] == [{"key": "1.1.1.1", "count": 1}]
    finally:
        app.dependency_overrides.clear()
