from pydantic import BaseModel,Field
from uuid import UUID
from datetime import datetime,UTC

class EventEnvelope(BaseModel):
    event_id : UUID
    correlation_id : UUID
    occurred_at : datetime = Field(default_factory=lambda: datetime.now(tz=UTC))