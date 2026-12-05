from dataclasses import dataclass
from app.core.domain.value_objects import ProjectId, RuleId, UserId
from app.features.rule.application.interfaces import IRuleCache, IRuleUnitOfWork
from app.features.rule.application.use_cases._helpers import (
    get_owned_rule,
    sync_project_rules_cache,
)
from app.features.rule.domain import HttpMethod, Rule, RuleAction


@dataclass(slots=True)
class UpdateRuleCommand:
    project_id: ProjectId
    rule_id: RuleId
    user_id: UserId
    path_pattern: str
    method: HttpMethod
    action: RuleAction
    limit: int | None = None
    window_seconds: int | None = None
    priority: int = 0
    is_active: bool = True


class UpdateRuleUseCase:
    def __init__(self, uow: IRuleUnitOfWork, rule_cache: IRuleCache) -> None:
        self.uow = uow
        self.rule_cache = rule_cache

    async def execute(self, command: UpdateRuleCommand) -> Rule:
        async with self.uow:
            rule = await get_owned_rule(
                self.uow, command.project_id, command.rule_id, command.user_id
            )
            rule.update(
                path_pattern=command.path_pattern,
                method=command.method,
                action=command.action,
                limit=command.limit,
                window_seconds=command.window_seconds,
                priority=command.priority,
            )
            if command.is_active:
                rule.activate()
            else:
                rule.deactivate()

            await self.uow.rules.update(rule)
            await self.uow.commit()
            await sync_project_rules_cache(
                self.uow, self.rule_cache, command.project_id
            )
        return rule
