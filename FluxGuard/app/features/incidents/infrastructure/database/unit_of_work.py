from types import TracebackType
from typing import Self
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.features.incidents.application.interfaces import IIncidentUnitOfWork
from app.features.incidents.infrastructure.database.repository import (
    SqlAlchemyIncidentRepository,
)
from app.features.projects.infrastructure.database.repository import (
    SqlAlchemyProjectRepository,
)


class SqlAlchemyIncidentUnitOfWork(IIncidentUnitOfWork):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> Self:
        self._session = self._session_factory()
        self.incidents = SqlAlchemyIncidentRepository(self._session)
        self.projects = SqlAlchemyProjectRepository(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._session is None:
            return
        try:
            if exc_type is not None:
                await self.rollback()
        finally:
            await self._session.close()
            self._session = None

    async def commit(self) -> None:
        if self._session is not None:
            await self._session.commit()

    async def rollback(self) -> None:
        if self._session is not None:
            await self._session.rollback()
