from dataclasses import dataclass
from app.core.domain.value_objects import ProjectId, RuleId, UserId
from app.features.rule.application.interfaces import IRuleCache, IRuleUnitOfWork
from app.features.rule.application.use_cases._helpers import (
    get_owned_rule,
    sync_project_rules_cache,
)


@dataclass(slots=True)
class DeleteRuleCommand:
    project_id: ProjectId
    rule_id: RuleId
    user_id: UserId


class DeleteRuleUseCase:
    def __init__(self, uow: IRuleUnitOfWork, rule_cache: IRuleCache) -> None:
        self.uow = uow
        self.rule_cache = rule_cache

    async def execute(self, command: DeleteRuleCommand) -> None:
        async with self.uow:
            rule = await get_owned_rule(
                self.uow, command.project_id, command.rule_id, command.user_id
            )
            await self.uow.rules.delete(rule)
            await self.uow.commit()
            await sync_project_rules_cache(
                self.uow, self.rule_cache, command.project_id
            )
