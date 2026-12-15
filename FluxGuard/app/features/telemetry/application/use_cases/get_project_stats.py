from dataclasses import dataclass
from app.features.telemetry.domain import ProjectStats
from app.features.telemetry.application.interfaces.unit_of_work import ITelemetryUnitOfWork
from app.core.domain.value_objects import ProjectId,UserId
from app.features.projects.application.services import get_owned_project
from datetime import datetime,UTC,timedelta

@dataclass(slots=True,frozen=True)
class GetProjectStatsCommand:
    project_id : ProjectId
    user_id : UserId
    hours : int

class GetProjectStatsUseCase:
    def __init__(self,uow : ITelemetryUnitOfWork) -> None:
        self.uow = uow
    
    async def execute(self,command : GetProjectStatsCommand) -> ProjectStats:
        since = datetime.now(tz=UTC) - timedelta(hours=command.hours)
        async with self.uow:
            await get_owned_project(self.uow.projects,project_id=command.project_id,user_id=command.user_id)
            return await self.uow.telemetry.get_project_stats(command.project_id,since)

