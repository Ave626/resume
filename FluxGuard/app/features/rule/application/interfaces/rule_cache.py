from abc import ABC, abstractmethod
from app.core.domain.value_objects import ProjectId
from app.features.rule.domain import Rule


class IRuleCache(ABC):
    @abstractmethod
    async def set_project_rules(
        self, project_id: ProjectId, rules: list[Rule]
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def invalidate_project_rules(self, project_id: ProjectId) -> None:
        raise NotImplementedError
