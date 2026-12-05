from uuid import UUID
from fastapi import APIRouter, Depends, status
from app.core.domain.value_objects import ProjectId, UserId
from app.features.auth.domain import User
from app.features.auth.presentation.dependencies import get_current_user
from app.features.projects.application.use_cases import (
    CreateProjectCommand,
    CreateProjectUseCase,
    DeleteProjectCommand,
    DeleteProjectUseCase,
    GetUserProjectsCommand,
    GetUserProjectsUseCase,
    RotateApiKeyCommand,
    RotateApiKeyUseCase,
)
from app.features.projects.presentation.dependencies import (
    get_create_project_use_case,
    get_delete_project_use_case,
    get_rotate_api_key_use_case,
    get_user_projects_use_case,
)
from app.features.projects.presentation.schemas import (
    CreateProjectRequest,
    ProjectResponse,
    ProjectWithKeyResponse,
)

router = APIRouter(prefix="/projects")


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ProjectWithKeyResponse,
)
async def create_project(
    body: CreateProjectRequest,
    current_user: User = Depends(get_current_user),
    use_case: CreateProjectUseCase = Depends(get_create_project_use_case),
) -> ProjectWithKeyResponse:
    project = await use_case.execute(
        CreateProjectCommand(user_id=UserId(current_user.id), name=body.name)
    )
    return ProjectWithKeyResponse.model_validate(project)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[ProjectResponse],
)
async def get_projects(
    current_user: User = Depends(get_current_user),
    use_case: GetUserProjectsUseCase = Depends(get_user_projects_use_case),
) -> list[ProjectResponse]:
    projects = await use_case.execute(
        GetUserProjectsCommand(user_id=UserId(current_user.id))
    )
    return [ProjectResponse.model_validate(p) for p in projects]


@router.post(
    "/{project_id}/rotate-key",
    status_code=status.HTTP_200_OK,
    response_model=ProjectWithKeyResponse,
)
async def rotate_api_key(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    use_case: RotateApiKeyUseCase = Depends(get_rotate_api_key_use_case),
) -> ProjectWithKeyResponse:
    project = await use_case.execute(
        RotateApiKeyCommand(
            project_id=ProjectId(project_id),
            user_id=UserId(current_user.id),
        )
    )
    return ProjectWithKeyResponse.model_validate(project)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    use_case: DeleteProjectUseCase = Depends(get_delete_project_use_case),
) -> None:
    await use_case.execute(
        DeleteProjectCommand(
            project_id=ProjectId(project_id),
            user_id=UserId(current_user.id),
        )
    )
