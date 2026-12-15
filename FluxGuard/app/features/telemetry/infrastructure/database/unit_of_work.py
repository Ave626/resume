from app.core.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.features.telemetry.application.interfaces.unit_of_work import ITelemetryUnitOfWork
from app.features.projects.infrastructure.database.repository import SqlAlchemyProjectRepository
from app.features.telemetry.infrastructure.database.repository import SqlAlchemyTelemetryRepository
from typing import Self

class SqlAlchemyTelemetryUnitOfWork(SqlAlchemyUnitOfWork,ITelemetryUnitOfWork):
    async def __aenter__(self) -> Self:
        await super().__aenter__()
        self.telemetry = SqlAlchemyTelemetryRepository(self.session)
        self.projects = SqlAlchemyProjectRepository(self.session)
        return self