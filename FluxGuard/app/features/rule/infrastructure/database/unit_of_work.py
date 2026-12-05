from typing import Self
from app.core.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.features.projects.infrastructure.database import SqlAlchemyProjectRepository
from app.features.rule.application.interfaces import IRuleUnitOfWork
from app.features.rule.infrastructure.database.repository import (
    SqlAlchemyRuleRepository,
)


class SqlAlchemyRuleUnitOfWork(SqlAlchemyUnitOfWork, IRuleUnitOfWork):
    async def __aenter__(self) -> Self:
        await super().__aenter__()
        self.rules = SqlAlchemyRuleRepository(self.session)
        self.projects = SqlAlchemyProjectRepository(self.session)
        return self
