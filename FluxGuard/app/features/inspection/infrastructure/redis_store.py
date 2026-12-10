import json
import math
from uuid import UUID
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from app.features.inspection.application.dto import RateLimitCheckResult
from app.features.inspection.application.interfaces import IInspectionStore
from app.features.inspection.domain.decision import InspectionRule
from app.features.inspection.infrastructure.lua_scripts import GCRA_RATE_LIMIT_LUA
from app.features.projects.infrastructure.database.models import ProjectModel
from app.features.rule.infrastructure.database.models import RuleModel

class RedisInspectionStore(IInspectionStore):
    def __init__(self,redis_client : Redis,session_factory : async_sessionmaker[AsyncSession]):
        self._redis = redis_client
        self._session_factory = session_factory
        self._gcra_script = self._redis.register_script(GCRA_RATE_LIMIT_LUA)
    
    async def resolve_project_id(self, api_key: str) -> str | None:
        cache_key = f"fg:apikey:{api_key}"
        cached = await self._redis.get(cache_key)
        if cached == "__invalid__":
            return None
        if cached is not None:
            return cached
        
        async with self._session_factory() as session:
            stmt = select(ProjectModel.id,ProjectModel.is_active).where(ProjectModel.api_key == api_key)
            row = (await session.execute(stmt)).first()
            if row is None or not row.is_active:
                await self._redis.set(cache_key,"__invalid__",ex=60)
                return None
            else:
                project_id = str(row.id)
                await self._redis.set(cache_key,project_id,ex=3600)
                return project_id
    
    async def is_blacklisted(self, project_id: str, client_ip: str) -> bool:
        return bool(await self._redis.sismember(f"fg:blacklist:{project_id}", client_ip))

    async def get_rules(self, project_id: str) -> list[InspectionRule]:
        cache_key = f"fg:rules:{project_id}"
        cached = await self._redis.get(cache_key)
        if cached is not None:
            raw_rules = json.loads(cached)
            return [InspectionRule(**item) for item in raw_rules]

        async with self._session_factory() as session:
            stmt = (
                select(RuleModel)
                .where(
                    RuleModel.project_id == UUID(project_id),
                    RuleModel.is_active.is_(True),
                )
                .order_by(RuleModel.priority.asc(), RuleModel.created_at.asc())
            )
            models = (await session.execute(stmt)).scalars().all()

        payload = [
            {
                "id": str(model.id),
                "path_pattern": model.path_pattern,
                "method": model.method,
                "action": model.action,
                "limit": model.limit,
                "window_seconds": model.window_seconds,
                "priority": model.priority,
            }
            for model in models
        ]
        await self._redis.set(cache_key, json.dumps(payload), ex=3600)
        return [InspectionRule(**item) for item in payload]

    async def check_rate_limit(
        self,
        rule_id: str,
        client_ip: str,
        limit: int,
        window_seconds: int,
    ) -> RateLimitCheckResult:
        key = f"fg:rl:{rule_id}:{client_ip}"
        allowed_int, remaining, retry_after_ms = await self._gcra_script(
            keys=[key],
            args=[limit, window_seconds],
        )
        retry_after_seconds = (
            math.ceil(int(retry_after_ms) / 1000) if int(retry_after_ms) > 0 else 0
        )
        return RateLimitCheckResult(
            allowed=bool(int(allowed_int)),
            remaining=int(remaining),
            retry_after_seconds=retry_after_seconds,
        )
    
    
