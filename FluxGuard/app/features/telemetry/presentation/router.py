from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from app.core.domain.value_objects import ProjectId, UserId
from app.features.auth.domain import User
from app.features.auth.presentation.dependencies import get_current_user
from app.features.telemetry.application.use_cases import (
    GetProjectStatsCommand,
    GetProjectStatsUseCase,
)
from app.features.telemetry.presentation.dependencies import (
    get_project_stats_use_case,
)
from app.features.telemetry.presentation.schemas import (
    ProjectStatsResponse,
    TopStatItemResponse,
)

router = APIRouter(prefix="/projects/{project_id}/telemetry")


@router.get(
    "/stats",
    status_code=status.HTTP_200_OK,
    response_model=ProjectStatsResponse,
)
async def get_project_stats(
    project_id: UUID,
    hours: int = Query(default=24, ge=1, le=720),
    current_user: User = Depends(get_current_user),
    use_case: GetProjectStatsUseCase = Depends(get_project_stats_use_case),
) -> ProjectStatsResponse:
    stats = await use_case.execute(
        GetProjectStatsCommand(
            project_id=ProjectId(project_id),
            user_id=UserId(current_user.id),
            hours=hours,
        )
    )
    return ProjectStatsResponse(
        project_id=stats.project_id,
        total_requests=stats.total_requests,
        allowed_requests=stats.allowed_requests,
        blocked_requests=stats.blocked_requests,
        rate_limited_requests=stats.rate_limited_requests,
        avg_latency_ms=stats.avg_latency_ms,
        top_blocked_ips=[
            TopStatItemResponse(key=k, count=c) for k, c in stats.top_blocked_ips
        ],
        top_paths=[
            TopStatItemResponse(key=k, count=c) for k, c in stats.top_paths
        ],
    )
