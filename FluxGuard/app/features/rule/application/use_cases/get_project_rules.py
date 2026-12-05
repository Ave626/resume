from dataclasses import dataclass
from app.core.domain.value_objects import ProjectId, UserId
from app.features.rule.application.interfaces import IRuleUnitOfWork
from app.features.rule.application.use_cases._helpers import ensure_project_owner
from app.features.rule.domain import Rule


@dataclass(slots=True)
class GetProjectRulesCommand:
    project_id: ProjectId
    user_id: UserId


class GetProjectRulesUseCase:
    def __init__(self, uow: IRuleUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, command: GetProjectRulesCommand) -> list[Rule]:
        async with self.uow:
            await ensure_project_owner(self.uow, command.project_id, command.user_id)
            return await self.uow.rules.get_by_project_id(command.project_id)
