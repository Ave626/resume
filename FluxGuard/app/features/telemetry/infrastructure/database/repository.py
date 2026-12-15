from app.features.telemetry.application.interfaces.telemetry_repository import ITelemetryRepository
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert,select,func
from app.features.telemetry.domain import TelemetryRecord,ProjectStats
from app.features.telemetry.infrastructure.database import TelemetryRecordModel
from datetime import datetime
from app.core.domain.value_objects import ProjectId

class SqlAlchemyTelemetryRepository(ITelemetryRepository):
    def __init__(self,session : AsyncSession) -> None:
        self._session = session
    
    async def bulk_insert(self, records: list[TelemetryRecord]) -> None:
        rows = []
        if not records:
            return None
        for x in records:
            rows.append(dict(
                id=x.id,
                project_id=x.project_id,
                client_ip=x.client_ip,
                path=x.path[:512],
                method=x.method[:16],
                decision=x.decision[:16],
                rule_id=x.rule_id,
                reason=x.reason[:64] if x.reason else None,
                latency_ms=x.latency_ms,
                created_at=x.created_at
            ))
        await self._session.execute(insert(TelemetryRecordModel),rows)
    
    async def get_project_stats(
        self, project_id: ProjectId, since: datetime
    ) -> ProjectStats:
        stmt = select(
            func.count(TelemetryRecordModel.id).label("total"),
            func.count(TelemetryRecordModel.id).filter(TelemetryRecordModel.decision == "allow").label("allowed"),
            func.count(TelemetryRecordModel.id).filter(TelemetryRecordModel.decision == "block").label("blocked"),
            func.count(TelemetryRecordModel.id).filter(TelemetryRecordModel.decision == "rate_limit").label("rate_limited"),
            func.coalesce(func.avg(TelemetryRecordModel.latency_ms),0.0).label("avg_latency"),
        ).where(TelemetryRecordModel.project_id == project_id,TelemetryRecordModel.created_at >= since)
        result = await self._session.execute(stmt)
        summary_main = result.one()

        stmt = select(
            TelemetryRecordModel.client_ip,
            func.count(TelemetryRecordModel.id).label("cnt"),
            ).where(
                TelemetryRecordModel.project_id == project_id,
                TelemetryRecordModel.created_at >= since,
                TelemetryRecordModel.decision != "allow",
            ).group_by(TelemetryRecordModel.client_ip).order_by(func.count(TelemetryRecordModel.id).desc()).limit(5)
        
        result = await self._session.execute(stmt)
        summary_twice = [(x.client_ip,int(x.cnt)) for x in result.all()]
    
        stmt = select(
            TelemetryRecordModel.path,
            func.count(TelemetryRecordModel.id).label("cnt"),
            ).where(
                TelemetryRecordModel.project_id == project_id,
                TelemetryRecordModel.created_at >= since,
            ).group_by(TelemetryRecordModel.path).order_by(func.count(TelemetryRecordModel.id).desc()).limit(5)
        
        result = await self._session.execute(stmt)
        summary_third = [(x.path,int(x.cnt)) for x in result.all()]

        return ProjectStats(
            project_id=project_id,
            total_requests=int(summary_main.total),
            allowed_requests=int(summary_main.allowed),
            blocked_requests=int(summary_main.blocked),
            rate_limited_requests=int(summary_main.rate_limited),
            avg_latency_ms=round(float(summary_main.avg_latency),3),
            top_blocked_ips=summary_twice,
            top_paths=summary_third,
        )
        
        
