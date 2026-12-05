from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.features.rule.domain import HttpMethod, RuleAction


class RuleUpsertRequest(BaseModel):
    path_pattern: str = Field(min_length=1, max_length=255)
    method: HttpMethod = HttpMethod.ANY
    action: RuleAction
    limit: int | None = Field(default=None, gt=0)
    window_seconds: int | None = Field(default=None, gt=0)
    priority: int = Field(default=0, ge=0)
    is_active: bool = True


class RuleResponse(BaseModel):
    id: UUID
    project_id: UUID
    path_pattern: str
    method: HttpMethod
    action: RuleAction
    limit: int | None
    window_seconds: int | None
    priority: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
