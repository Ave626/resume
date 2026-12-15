from app.core.infrastructure.database.database import session_factory
from app.features.telemetry.infrastructure.database.unit_of_work import SqlAlchemyTelemetryUnitOfWork
from app.features.telemetry.application.use_cases import GetProjectStatsUseCase
from fastapi import Depends


def get_telemetry_uow() -> SqlAlchemyTelemetryUnitOfWork:
    return SqlAlchemyTelemetryUnitOfWork(session_factory)

def get_project_stats_use_case(uow : SqlAlchemyTelemetryUnitOfWork = Depends(get_telemetry_uow)) -> GetProjectStatsUseCase:
    return GetProjectStatsUseCase(uow)