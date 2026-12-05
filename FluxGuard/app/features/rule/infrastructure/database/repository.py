from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.domain.value_objects import ProjectId, RuleId
from app.features.rule.application.interfaces import RuleRepository
from app.features.rule.domain import Rule
from app.features.rule.infrastructure.database.mappers import RuleMapper
from app.features.rule.infrastructure.database.models import RuleModel


class SqlAlchemyRuleRepository(RuleRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, rule_id: RuleId) -> Rule | None:
        model = await self._session.get(RuleModel, rule_id)
        return RuleMapper.to_domain(model) if model else None

    async def _get_project_rules(
        self, project_id: ProjectId, *, active_only: bool
    ) -> list[Rule]:
        stmt = select(RuleModel).where(RuleModel.project_id == project_id)
        if active_only:
            stmt = stmt.where(RuleModel.is_active.is_(True))
        stmt = stmt.order_by(RuleModel.priority.asc(), RuleModel.created_at.asc())
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [RuleMapper.to_domain(model) for model in models]

    async def get_by_project_id(self, project_id: ProjectId) -> list[Rule]:
        return await self._get_project_rules(project_id, active_only=False)

    async def get_active_by_project_id(self, project_id: ProjectId) -> list[Rule]:
        return await self._get_project_rules(project_id, active_only=True)

    async def add(self, rule: Rule) -> None:
        self._session.add(RuleMapper.to_model(rule))
        await self._session.flush()

    async def update(self, rule: Rule) -> None:
        stmt = (
            update(RuleModel)
            .where(RuleModel.id == rule.id)
            .values(
                path_pattern=rule.path_pattern,
                method=rule.method.value,
                action=rule.action.value,
                limit=rule.limit,
                window_seconds=rule.window_seconds,
                priority=rule.priority,
                is_active=rule.is_active,
                updated_at=rule.updated_at,
            )
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def delete(self, rule: Rule) -> None:
        model = await self._session.get(RuleModel, rule.id)
        if model is not None:
            await self._session.delete(model)
            await self._session.flush()
