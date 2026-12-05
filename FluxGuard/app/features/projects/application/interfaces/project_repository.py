from abc import ABC,abstractmethod
from uuid import UUID
from app.features.projects.domain import Project
from app.core.domain.value_objects import UserId,ProjectId

class ProjectRepository(ABC):
    @abstractmethod
    async def get_by_api_key(self,api_key : str) -> Project | None:
        raise NotImplementedError
    
    @abstractmethod
    async def get_by_user_id(self,user_id : UserId) -> list[Project]:
        raise NotImplementedError

    @abstractmethod
    async def get_by_id(self,project_id : ProjectId) -> Project | None:
        raise NotImplementedError
    
    @abstractmethod
    async def add(self,project : Project) -> None:
        raise NotImplementedError
    
    @abstractmethod
    async def delete(self,project : Project) -> None:
        raise NotImplementedError
    
    @abstractmethod
    async def update(self,project : Project) -> None:
        raise NotImplementedError