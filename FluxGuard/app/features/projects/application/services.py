import secrets
from app.core.application.exceptions import ForbiddenError
from app.core.domain.exceptions import EntityNotFoundError
from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.application.interfaces import ProjectRepository
from app.features.projects.domain import Project


def generate_api_key() -> str:
    """Generate a cryptographically random FluxGuard API key."""
    return f"fg_live_{secrets.token_urlsafe(32)}"


async def get_owned_project(
    projects: ProjectRepository, project_id: ProjectId, user_id: UserId
) -> Project:
    """Load project by ID and verify ownership."""
    project = await projects.get_by_id(project_id)
    if project is None:
        raise EntityNotFoundError("Project not found.")
    if project.user_id != user_id:
        raise ForbiddenError("You do not have access to this project.")
    return project
