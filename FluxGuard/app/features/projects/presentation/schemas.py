from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CreateProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class _ProjectBaseResponse(BaseModel):
    id: UUID
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ProjectResponse(_ProjectBaseResponse):
    api_key: str

    @field_validator("api_key", mode="before")
    @classmethod
    def mask_api_key(cls, value: str) -> str:
        if len(value) <= 12:
            return "****"
        return f"{value[:8]}...{value[-4:]}"


class ProjectWithKeyResponse(_ProjectBaseResponse):
    api_key: str
