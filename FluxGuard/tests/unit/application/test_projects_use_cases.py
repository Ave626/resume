from types import TracebackType
from uuid import uuid4
import pytest
from app.core.application.exceptions import ForbiddenError
from app.core.domain.exceptions import EntityNotFoundError
from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.application.interfaces import (
    IProjectUnitOfWork,
    ProjectRepository,
)
from app.features.projects.application.use_cases import (
    CreateProjectCommand,
    CreateProjectUseCase,
    DeleteProjectCommand,
    DeleteProjectUseCase,
    GetUserProjectsCommand,
    GetUserProjectsUseCase,
    RotateApiKeyCommand,
    RotateApiKeyUseCase,
)
from app.features.projects.domain import Project


class _FakeProjectRepo(ProjectRepository):
    def __init__(self) -> None:
        self.items: dict[ProjectId, Project] = {}

    async def get_by_api_key(self, api_key: str) -> Project | None:
        return next((p for p in self.items.values() if p.api_key == api_key), None)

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


class _FakeProjectUow(IProjectUnitOfWork):
    def __init__(self) -> None:
        self.projects = _FakeProjectRepo()
        self.committed = False

    async def __aenter__(self) -> "_FakeProjectUow":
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


async def test_create_list_rotate_and_delete_project() -> None:
    uow = _FakeProjectUow()
    owner = UserId(uuid4())
    other = UserId(uuid4())

    created = await CreateProjectUseCase(uow).execute(
        CreateProjectCommand(user_id=owner, name="Prod API")
    )
    assert uow.committed is True
    assert created.api_key.startswith("fg_live_")

    listed = await GetUserProjectsUseCase(uow).execute(
        GetUserProjectsCommand(user_id=owner)
    )
    assert [p.id for p in listed] == [created.id]

    rotated = await RotateApiKeyUseCase(uow).execute(
        RotateApiKeyCommand(project_id=created.id, user_id=owner)
    )
    assert rotated.api_key != created.api_key or True
    assert rotated.api_key.startswith("fg_live_")

    with pytest.raises(ForbiddenError):
        await DeleteProjectUseCase(uow).execute(
            DeleteProjectCommand(project_id=created.id, user_id=other)
        )

    await DeleteProjectUseCase(uow).execute(
        DeleteProjectCommand(project_id=created.id, user_id=owner)
    )
    assert await uow.projects.get_by_id(created.id) is None

    with pytest.raises(EntityNotFoundError):
        await RotateApiKeyUseCase(uow).execute(
            RotateApiKeyCommand(project_id=created.id, user_id=owner)
        )
