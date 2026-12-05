from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4
from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.application.interfaces import IProjectUnitOfWork
from app.features.projects.application.use_cases._helpers import generate_api_key
from app.features.projects.domain import Project


@dataclass(slots=True)
class CreateProjectCommand:
    user_id: UserId
    name: str


class CreateProjectUseCase:
    def __init__(self, uow: IProjectUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, command: CreateProjectCommand) -> Project:
        now = datetime.now(tz=UTC)
        project = Project(
            id=ProjectId(uuid4()),
            user_id=command.user_id,
            name=command.name,
            api_key=generate_api_key(),
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        async with self.uow:
            await self.uow.projects.add(project)
            await self.uow.commit()
        return project
