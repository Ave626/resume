from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.domain.project import Project
from app.features.projects.infrastructure.database.models import ProjectModel


class ProjectMapper:
    @staticmethod
    def to_domain(model: ProjectModel) -> Project:
        return Project(
            id=ProjectId(model.id),
            user_id=UserId(model.user_id),
            name=model.name,
            api_key=model.api_key,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: Project) -> ProjectModel:
        return ProjectModel(
            id=entity.id,
            user_id=entity.user_id,
            name=entity.name,
            api_key=entity.api_key,
            is_active=entity.is_active,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
