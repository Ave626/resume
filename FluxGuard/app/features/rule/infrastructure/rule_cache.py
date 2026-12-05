import json
from redis.asyncio import Redis
from app.core.domain.value_objects import ProjectId
from app.features.rule.application.interfaces import IRuleCache
from app.features.rule.domain import Rule


class RedisRuleCache(IRuleCache):
    _DEFAULT_TTL_SECONDS = 3600

    def __init__(
        self, redis_client: Redis, ttl_seconds: int | None = _DEFAULT_TTL_SECONDS
    ) -> None:
        self._redis = redis_client
        self._ttl_seconds = ttl_seconds

    @staticmethod
    def _key(project_id: ProjectId) -> str:
        return f"fg:rules:{project_id}"

    async def set_project_rules(
        self, project_id: ProjectId, rules: list[Rule]
    ) -> None:
        payload = [
            {
                "id": str(rule.id),
                "path_pattern": rule.path_pattern,
                "method": rule.method.value,
                "action": rule.action.value,
                "limit": rule.limit,
                "window_seconds": rule.window_seconds,
                "priority": rule.priority,
            }
            for rule in rules
        ]
        await self._redis.set(
            self._key(project_id),
            json.dumps(payload),
            ex=self._ttl_seconds,
        )

    async def invalidate_project_rules(self, project_id: ProjectId) -> None:
        await self._redis.delete(self._key(project_id))
