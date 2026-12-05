from app.core.application.interfaces.unit_of_work import IUnitOfWork
from app.features.projects.application.interfaces.project_repository import ProjectRepository

class IProjectUnitOfWork(IUnitOfWork):
    projects : ProjectRepository
