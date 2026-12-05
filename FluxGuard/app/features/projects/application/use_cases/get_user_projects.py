from dataclasses import dataclass
from app.core.domain.value_objects import UserId
from app.features.projects.application.interfaces import IProjectUnitOfWork
from app.features.projects.domain import Project


@dataclass(slots=True)
class GetUserProjectsCommand:
    user_id: UserId


class GetUserProjectsUseCase:
    def __init__(self, uow: IProjectUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, command: GetUserProjectsCommand) -> list[Project]:
        async with self.uow:
            return await self.uow.projects.get_by_user_id(command.user_id)
