from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.application.interfaces.project_repository import ProjectRepository
from sqlalchemy.ext.asyncio import AsyncSession
from app.features.projects.domain.project import Project
from app.features.projects.infrastructure.database.mappers import ProjectMapper
from app.features.projects.infrastructure.database.models import ProjectModel
from sqlalchemy import select, update

class SqlAlchemyProjectRepository(ProjectRepository):
    def __init__(self,session : AsyncSession) -> None:
        self._session = session
    
    async def get_by_api_key(self,api_key : str) -> Project | None:
        stmt = select(ProjectModel).where(ProjectModel.api_key == api_key)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return ProjectMapper.to_domain(model) if model else None
    
    async def get_by_user_id(self,user_id : UserId) -> list[Project]:
        stmt = select(ProjectModel).where(ProjectModel.user_id == user_id)
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [ProjectMapper.to_domain(model) for model in models]
    
    async def get_by_id(self,project_id : ProjectId) -> Project | None:
        model = await self._session.get(ProjectModel,project_id)
        return ProjectMapper.to_domain(model) if model else None
    
    async def add(self,project : Project):
        self._session.add(ProjectMapper.to_model(project))
        await self._session.flush()
    
    async def delete(self,project : Project) -> None:
        model = await self._session.get(ProjectModel,project.id)
        if model is not None:
            await self._session.delete(model)
            await self._session.flush()

    async def update(self, project: Project) -> None:
        stmt = (
            update(ProjectModel)
            .where(ProjectModel.id == project.id)
            .values(
                name=project.name,
                api_key=project.api_key,
                is_active=project.is_active,
                updated_at=project.updated_at,
            )
        )
        await self._session.execute(stmt)
        await self._session.flush()