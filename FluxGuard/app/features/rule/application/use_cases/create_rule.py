from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4
from app.core.domain.value_objects import ProjectId, RuleId, UserId
from app.features.projects.application import get_owned_project
from app.features.rule.application.interfaces import IRuleCache, IRuleUnitOfWork
from app.features.rule.application.use_cases._helpers import sync_project_rules_cache
from app.features.rule.domain import HttpMethod, Rule, RuleAction


@dataclass(slots=True)
class CreateRuleCommand:
    project_id: ProjectId
    user_id: UserId
    path_pattern: str
    method: HttpMethod
    action: RuleAction
    limit: int | None = None
    window_seconds: int | None = None
    priority: int = 0
    is_active: bool = True


class CreateRuleUseCase:
    def __init__(self, uow: IRuleUnitOfWork, rule_cache: IRuleCache) -> None:
        self.uow = uow
        self.rule_cache = rule_cache

    async def execute(self, command: CreateRuleCommand) -> Rule:
        now = datetime.now(tz=UTC)
        rule = Rule(
            id=RuleId(uuid4()),
            project_id=command.project_id,
            path_pattern=command.path_pattern,
            method=command.method,
            action=command.action,
            limit=command.limit,
            window_seconds=command.window_seconds,
            priority=command.priority,
            is_active=command.is_active,
            created_at=now,
            updated_at=now,
        )
        async with self.uow:
            await get_owned_project(
                self.uow.projects, command.project_id, command.user_id
            )
            await self.uow.rules.add(rule)
            await self.uow.commit()
            await sync_project_rules_cache(
                self.uow, self.rule_cache, command.project_id
            )
        return rule
