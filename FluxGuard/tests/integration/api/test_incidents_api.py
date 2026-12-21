from datetime import UTC, datetime
from types import TracebackType
from uuid import uuid4
from httpx import ASGITransport, AsyncClient

from app.core.domain.value_objects import (
    IncidentId,
    IpAddress,
    ProjectId,
    UserId,
)
from app.features.auth.domain import User, UserRole
from app.features.auth.presentation.dependencies import get_current_user
from app.features.incidents.application import (
    GetIncidentUseCase,
    IIncidentRepository,
    IIncidentUnitOfWork,
    ListProjectIncidentsUseCase,
    UpdateIncidentStatusUseCase,
)
from app.features.incidents.domain import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentType,
)
from app.features.incidents.presentation.dependencies import (
    get_incident_use_case,
    get_list_project_incidents_use_case,
    get_update_incident_status_use_case,
)
from app.features.projects.application.interfaces import ProjectRepository
from app.features.projects.domain import Project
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
        return None

    async def rollback(self) -> None:
        return None


async def test_incidents_api_list_get_and_patch_status() -> None:
    user_id = UserId(uuid4())
    now = datetime.now(tz=UTC)
    fake_user = User(
        id=user_id,
        email="owner@example.com",
        fullname="Owner",
        is_active=True,
        role=UserRole.CLIENT,
        created_at=now,
    )

    project = Project(
        id=ProjectId(uuid4()),
        user_id=user_id,
        name="Gateway",
        api_key="fg_live_gateway",
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    incident = Incident(
        id=IncidentId(uuid4()),
        project_id=project.id,
        client_ip=IpAddress("198.51.100.7"),
        path="/api/token",
        severity=IncidentSeverity.HIGH,
        incident_type=IncidentType.RATE_LIMIT_SPIKE,
        event_count=42,
        first_seen_at=now,
        last_seen_at=now,
    )

    project_repo = _InMemoryProjectRepo()
    project_repo.items[project.id] = project
    incident_repo = _InMemoryIncidentRepo()
    incident_repo.items[incident.id] = incident
    uow = _FakeIncidentUow(incident_repo, project_repo)

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_list_project_incidents_use_case] = (
        lambda: ListProjectIncidentsUseCase(uow)
    )
    app.dependency_overrides[get_incident_use_case] = (
        lambda: GetIncidentUseCase(uow)
    )
    app.dependency_overrides[get_update_incident_status_use_case] = (
        lambda: UpdateIncidentStatusUseCase(uow)
    )

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            list_resp = await client.get(
                f"/api/v1/projects/{project.id}/incidents?status=open"
            )
            assert list_resp.status_code == 200
            items = list_resp.json()
            assert len(items) == 1
            assert items[0]["client_ip"] == "198.51.100.7"
            assert items[0]["event_count"] == 42

            get_resp = await client.get(
                f"/api/v1/projects/{project.id}/incidents/{incident.id}"
            )
            assert get_resp.status_code == 200
            assert get_resp.json()["id"] == str(incident.id)

            patch_resp = await client.patch(
                f"/api/v1/projects/{project.id}/incidents/{incident.id}/status",
                json={
                    "status": "false_positive",
                    "resolution_note": "Known load test",
                },
            )
            assert patch_resp.status_code == 200
            patched = patch_resp.json()
            assert patched["status"] == "false_positive"
            assert patched["resolution_note"] == "Known load test"
            assert patched["resolved_at"] is not None
    finally:
        app.dependency_overrides.clear()
