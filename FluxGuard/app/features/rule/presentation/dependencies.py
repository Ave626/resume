from fastapi import Depends
from app.core.infrastructure.database.database import session_factory
from app.core.infrastructure.redis.client import redis_client
from app.features.rule.application.interfaces import IRuleCache, IRuleUnitOfWork
from app.features.rule.application.use_cases import (
    CreateRuleUseCase,
    DeleteRuleUseCase,
    GetProjectRulesUseCase,
    UpdateRuleUseCase,
)
from app.features.rule.infrastructure import RedisRuleCache
from app.features.rule.infrastructure.database import SqlAlchemyRuleUnitOfWork


async def get_rule_uow() -> IRuleUnitOfWork:
    return SqlAlchemyRuleUnitOfWork(session_factory=session_factory)


async def get_rule_cache() -> IRuleCache:
    return RedisRuleCache(redis_client=redis_client)


async def get_create_rule_use_case(
    uow: IRuleUnitOfWork = Depends(get_rule_uow),
    rule_cache: IRuleCache = Depends(get_rule_cache),
) -> CreateRuleUseCase:
    return CreateRuleUseCase(uow=uow, rule_cache=rule_cache)


async def get_project_rules_use_case(
    uow: IRuleUnitOfWork = Depends(get_rule_uow),
) -> GetProjectRulesUseCase:
    return GetProjectRulesUseCase(uow=uow)


async def get_update_rule_use_case(
    uow: IRuleUnitOfWork = Depends(get_rule_uow),
    rule_cache: IRuleCache = Depends(get_rule_cache),
) -> UpdateRuleUseCase:
    return UpdateRuleUseCase(uow=uow, rule_cache=rule_cache)


async def get_delete_rule_use_case(
    uow: IRuleUnitOfWork = Depends(get_rule_uow),
    rule_cache: IRuleCache = Depends(get_rule_cache),
) -> DeleteRuleUseCase:
    return DeleteRuleUseCase(uow=uow, rule_cache=rule_cache)
