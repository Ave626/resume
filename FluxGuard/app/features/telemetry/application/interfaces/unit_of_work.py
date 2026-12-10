from app.core.application.interfaces.unit_of_work import IUnitOfWork
from app.features.projects.application.interfaces import ProjectRepository
from app.features.telemetry.application.interfaces.telemetry_repository import (
    ITelemetryRepository,
)


class ITelemetryUnitOfWork(IUnitOfWork):
    telemetry: ITelemetryRepository
    projects: ProjectRepository
