from typing import Self
from app.core.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.features.projects.application.interfaces import IProjectUnitOfWork
from app.features.projects.infrastructure.database.repository import (
    SqlAlchemyProjectRepository,
)


class SqlAlchemyProjectUnitOfWork(SqlAlchemyUnitOfWork, IProjectUnitOfWork):
    async def __aenter__(self) -> Self:
        await super().__aenter__()
        self.projects = SqlAlchemyProjectRepository(self.session)
        return self
