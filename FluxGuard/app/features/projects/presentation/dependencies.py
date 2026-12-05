from fastapi import Depends
from app.core.infrastructure.database.database import session_factory
from app.features.projects.application.interfaces import IProjectUnitOfWork
from app.features.projects.application.use_cases import (
    CreateProjectUseCase,
    DeleteProjectUseCase,
    GetUserProjectsUseCase,
    RotateApiKeyUseCase,
)
from app.features.projects.infrastructure.database import SqlAlchemyProjectUnitOfWork


async def get_project_uow() -> IProjectUnitOfWork:
    return SqlAlchemyProjectUnitOfWork(session_factory=session_factory)


async def get_create_project_use_case(
    uow: IProjectUnitOfWork = Depends(get_project_uow),
) -> CreateProjectUseCase:
    return CreateProjectUseCase(uow=uow)


async def get_user_projects_use_case(
    uow: IProjectUnitOfWork = Depends(get_project_uow),
) -> GetUserProjectsUseCase:
    return GetUserProjectsUseCase(uow=uow)


async def get_rotate_api_key_use_case(
    uow: IProjectUnitOfWork = Depends(get_project_uow),
) -> RotateApiKeyUseCase:
    return RotateApiKeyUseCase(uow=uow)


async def get_delete_project_use_case(
    uow: IProjectUnitOfWork = Depends(get_project_uow),
) -> DeleteProjectUseCase:
    return DeleteProjectUseCase(uow=uow)
