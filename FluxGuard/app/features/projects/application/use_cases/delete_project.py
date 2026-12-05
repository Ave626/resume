from dataclasses import dataclass
from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.application.interfaces import IProjectUnitOfWork
from app.features.projects.application.use_cases._helpers import get_owned_project


@dataclass(slots=True)
class DeleteProjectCommand:
    project_id: ProjectId
    user_id: UserId


class DeleteProjectUseCase:
    def __init__(self, uow: IProjectUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, command: DeleteProjectCommand) -> None:
        async with self.uow:
            project = await get_owned_project(
                self.uow, command.project_id, command.user_id
            )
            await self.uow.projects.delete(project)
            await self.uow.commit()
