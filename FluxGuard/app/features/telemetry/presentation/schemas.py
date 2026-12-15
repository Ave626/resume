from pydantic import BaseModel
from uuid import UUID

class TopStatItemResponse(BaseModel):
    key : str
    count : int

class ProjectStatsResponse(BaseModel):
    project_id : UUID
    total_requests : int
    allowed_requests : int
    blocked_requests : int
    rate_limited_requests : int
    avg_latency_ms : float
    top_blocked_ips : list[TopStatItemResponse]
    top_paths : list[TopStatItemResponse]

