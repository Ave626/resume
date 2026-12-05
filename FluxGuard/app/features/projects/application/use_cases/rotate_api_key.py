from dataclasses import dataclass
from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.application.interfaces import IProjectUnitOfWork
from app.features.projects.application.use_cases._helpers import (
    generate_api_key,
    get_owned_project,
)
from app.features.projects.domain import Project


@dataclass(slots=True)
class RotateApiKeyCommand:
    project_id: ProjectId
    user_id: UserId


class RotateApiKeyUseCase:
    def __init__(self, uow: IProjectUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, command: RotateApiKeyCommand) -> Project:
        async with self.uow:
            project = await get_owned_project(
                self.uow, command.project_id, command.user_id
            )
            project.rotate_api_key(generate_api_key())
            await self.uow.projects.update(project)
            await self.uow.commit()
        return project
