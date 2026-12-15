from datetime import UTC, datetime
from types import TracebackType
from uuid import uuid4
import pytest
from app.core.application.exceptions import ForbiddenError
from app.core.domain.value_objects import ProjectId, RuleId, UserId
from app.features.projects.application.interfaces import ProjectRepository
from app.features.projects.domain import Project
from app.features.rule.application.interfaces import (
    IRuleCache,
    IRuleUnitOfWork,
    RuleRepository,
)
from app.features.rule.application.use_cases import (
    CreateRuleCommand,
    CreateRuleUseCase,
    DeleteRuleCommand,
    DeleteRuleUseCase,
    GetProjectRulesCommand,
    GetProjectRulesUseCase,
    UpdateRuleCommand,
    UpdateRuleUseCase,
)
from app.features.rule.domain import HttpMethod, Rule, RuleAction


class _FakeProjectRepo(ProjectRepository):
    def __init__(self, project: Project) -> None:
        self._projects = {project.id: project}

    async def get_by_api_key(self, api_key: str) -> Project | None:
        return None

    async def get_by_user_id(self, user_id: UserId) -> list[Project]:
        return []

    async def get_by_id(self, project_id: ProjectId) -> Project | None:
        return self._projects.get(project_id)

    async def add(self, project: Project) -> None:
        self._projects[project.id] = project

    async def delete(self, project: Project) -> None:
        self._projects.pop(project.id, None)

    async def update(self, project: Project) -> None:
        self._projects[project.id] = project


class _FakeRuleRepo(RuleRepository):
    def __init__(self) -> None:
        self.items: dict[RuleId, Rule] = {}

    async def get_by_id(self, rule_id: RuleId) -> Rule | None:
        return self.items.get(rule_id)

    async def get_by_project_id(self, project_id: ProjectId) -> list[Rule]:
        return [r for r in self.items.values() if r.project_id == project_id]

    async def get_active_by_project_id(self, project_id: ProjectId) -> list[Rule]:
        return [
            r for r in self.items.values() if r.project_id == project_id and r.is_active
        ]

    async def add(self, rule: Rule) -> None:
        self.items[rule.id] = rule

    async def update(self, rule: Rule) -> None:
        self.items[rule.id] = rule

    async def delete(self, rule: Rule) -> None:
        self.items.pop(rule.id, None)


class _FakeRuleUow(IRuleUnitOfWork):
    def __init__(self, project: Project) -> None:
        self.projects = _FakeProjectRepo(project)
        self.rules = _FakeRuleRepo()
        self.committed = False

    async def __aenter__(self) -> "_FakeRuleUow":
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


class _FakeRuleCache(IRuleCache):
    def __init__(self, *, fail_on_set: bool = False) -> None:
        self.fail_on_set = fail_on_set
        self.cached: dict[ProjectId, list[Rule]] = {}
        self.invalidated: list[ProjectId] = []

    async def set_project_rules(
        self, project_id: ProjectId, rules: list[Rule]
    ) -> None:
        if self.fail_on_set:
            raise RuntimeError("Redis down")
        self.cached[project_id] = list(rules)

    async def invalidate_project_rules(self, project_id: ProjectId) -> None:
        self.invalidated.append(project_id)


def _project(owner: UserId) -> Project:
    now = datetime.now(tz=UTC)
    return Project(
        id=ProjectId(uuid4()),
        user_id=owner,
        name="Web",
        api_key="fg_live_key123",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


async def test_rule_crud_and_cache_sync() -> None:
    owner = UserId(uuid4())
    project = _project(owner)
    uow = _FakeRuleUow(project)
    cache = _FakeRuleCache()

    rule = await CreateRuleUseCase(uow, cache).execute(
        CreateRuleCommand(
            project_id=project.id,
            user_id=owner,
            path_pattern="/login",
            method=HttpMethod.POST,
            action=RuleAction.RATE_LIMIT,
            limit=5,
            window_seconds=60,
        )
    )
    assert uow.committed is True
    assert len(cache.cached[project.id]) == 1

    rules = await GetProjectRulesUseCase(uow).execute(
        GetProjectRulesCommand(project_id=project.id, user_id=owner)
    )
    assert len(rules) == 1

    updated = await UpdateRuleUseCase(uow, cache).execute(
        UpdateRuleCommand(
            project_id=project.id,
            rule_id=rule.id,
            user_id=owner,
            path_pattern="/login",
            method=HttpMethod.POST,
            action=RuleAction.BLOCK,
            is_active=False,
        )
    )
    assert updated.action == RuleAction.BLOCK
    assert cache.cached[project.id] == []

    await DeleteRuleUseCase(uow, cache).execute(
        DeleteRuleCommand(project_id=project.id, rule_id=rule.id, user_id=owner)
    )
    assert await uow.rules.get_by_id(rule.id) is None


async def test_rule_cache_failure_triggers_invalidation_and_checks_ownership() -> None:
    owner = UserId(uuid4())
    other = UserId(uuid4())
    project = _project(owner)
    uow = _FakeRuleUow(project)
    cache = _FakeRuleCache(fail_on_set=True)

    await CreateRuleUseCase(uow, cache).execute(
        CreateRuleCommand(
            project_id=project.id,
            user_id=owner,
            path_pattern="/admin/*",
            method=HttpMethod.ANY,
            action=RuleAction.BLOCK,
        )
    )
    assert cache.invalidated == [project.id]

    with pytest.raises(ForbiddenError):
        await GetProjectRulesUseCase(uow).execute(
            GetProjectRulesCommand(project_id=project.id, user_id=other)
        )
