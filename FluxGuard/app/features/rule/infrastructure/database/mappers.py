from app.core.domain.value_objects import ProjectId, RuleId
from app.features.rule.domain import HttpMethod, Rule, RuleAction
from app.features.rule.infrastructure.database.models import RuleModel


class RuleMapper:
    @staticmethod
    def to_domain(model: RuleModel) -> Rule:
        return Rule(
            id=RuleId(model.id),
            project_id=ProjectId(model.project_id),
            path_pattern=model.path_pattern,
            method=HttpMethod(model.method),
            action=RuleAction(model.action),
            limit=model.limit,
            window_seconds=model.window_seconds,
            priority=model.priority,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: Rule) -> RuleModel:
        return RuleModel(
            id=entity.id,
            project_id=entity.project_id,
            path_pattern=entity.path_pattern,
            method=entity.method.value,
            action=entity.action.value,
            limit=entity.limit,
            window_seconds=entity.window_seconds,
            priority=entity.priority,
            is_active=entity.is_active,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
