import logging
from app.core.application.exceptions import ForbiddenError
from app.core.domain.exceptions import EntityNotFoundError
from app.core.domain.value_objects import ProjectId, RuleId, UserId
from app.features.rule.application.interfaces import IRuleCache, IRuleUnitOfWork
from app.features.rule.domain import Rule

logger = logging.getLogger(__name__)


async def ensure_project_owner(
    uow: IRuleUnitOfWork, project_id: ProjectId, user_id: UserId
) -> None:
    """Verify project exists and belongs to the user."""
    project = await uow.projects.get_by_id(project_id)
    if project is None:
        raise EntityNotFoundError("Project not found.")
    if project.user_id != user_id:
        raise ForbiddenError("You do not have access to this project.")


async def get_owned_rule(
    uow: IRuleUnitOfWork,
    project_id: ProjectId,
    rule_id: RuleId,
    user_id: UserId,
) -> Rule:
    """Verify project ownership and return rule belonging to that project."""
    await ensure_project_owner(uow, project_id, user_id)
    rule = await uow.rules.get_by_id(rule_id)
    if rule is None or rule.project_id != project_id:
        raise EntityNotFoundError("Rule not found.")
    return rule


async def sync_project_rules_cache(
    uow: IRuleUnitOfWork, cache: IRuleCache, project_id: ProjectId
) -> None:
    """Sync active project rules to Redis; invalidate best-effort on failure."""
    active_rules = await uow.rules.get_active_by_project_id(project_id)
    try:
        await cache.set_project_rules(project_id, active_rules)
    except Exception:
        logger.warning(
            "Failed to update rule cache for project %s; invalidating.",
            project_id,
            exc_info=True,
        )
        try:
            await cache.invalidate_project_rules(project_id)
        except Exception:
            logger.warning(
                "Failed to invalidate rule cache for project %s.",
                project_id,
                exc_info=True,
            )
