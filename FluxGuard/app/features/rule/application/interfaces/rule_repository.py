from abc import ABC, abstractmethod
from app.core.domain.value_objects import ProjectId, RuleId
from app.features.rule.domain import Rule


class RuleRepository(ABC):
    @abstractmethod
    async def get_by_id(self, rule_id: RuleId) -> Rule | None:
        raise NotImplementedError

    @abstractmethod
    async def get_by_project_id(self, project_id: ProjectId) -> list[Rule]:
        raise NotImplementedError

    @abstractmethod
    async def get_active_by_project_id(self, project_id: ProjectId) -> list[Rule]:
        raise NotImplementedError

    @abstractmethod
    async def add(self, rule: Rule) -> None:
        raise NotImplementedError

    @abstractmethod
    async def update(self, rule: Rule) -> None:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, rule: Rule) -> None:
        raise NotImplementedError
