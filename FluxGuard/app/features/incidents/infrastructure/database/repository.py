from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.domain.value_objects import IncidentId, IpAddress, ProjectId
from app.features.incidents.application.interfaces import IIncidentRepository
from app.features.incidents.domain import Incident, IncidentStatus, IncidentType
from app.features.incidents.infrastructure.database.mappers import (
    IncidentMapper,
)
from app.features.incidents.infrastructure.database.models import IncidentModel

_ACTIVE_STATUSES = (
    IncidentStatus.OPEN.value,
    IncidentStatus.INVESTIGATING.value,
)


class SqlAlchemyIncidentRepository(IIncidentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, incident: Incident) -> None:
        self._session.add(IncidentMapper.to_model(incident))

    async def get_by_id(self, incident_id: IncidentId) -> Incident | None:
        stmt = select(IncidentModel).where(IncidentModel.id == incident_id)
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return IncidentMapper.to_domain(model) if model else None

    async def find_active(
        self,
        project_id: ProjectId,
        client_ip: IpAddress,
        path: str,
        incident_type: IncidentType,
    ) -> Incident | None:
        stmt = (
            select(IncidentModel)
            .where(
                IncidentModel.project_id == project_id,
                IncidentModel.client_ip == client_ip.value,
                IncidentModel.path == path,
                IncidentModel.incident_type == incident_type.value,
                IncidentModel.status.in_(_ACTIVE_STATUSES),
            )
            .order_by(IncidentModel.last_seen_at.desc())
            .limit(1)
        )
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return IncidentMapper.to_domain(model) if model else None

    async def list_by_project_id(
        self,
        project_id: ProjectId,
        status: IncidentStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Incident]:
        stmt = select(IncidentModel).where(
            IncidentModel.project_id == project_id
        )
        if status is not None:
            stmt = stmt.where(IncidentModel.status == status.value)
        stmt = (
            stmt.order_by(IncidentModel.last_seen_at.desc())
            .limit(limit)
            .offset(offset)
        )
        models = (await self._session.execute(stmt)).scalars().all()
        return [IncidentMapper.to_domain(m) for m in models]

    async def update(self, incident: Incident) -> None:
        stmt = (
            update(IncidentModel)
            .where(IncidentModel.id == incident.id)
            .values(
                severity=incident.severity.value,
                event_count=incident.event_count,
                last_seen_at=incident.last_seen_at,
                status=incident.status.value,
                resolved_at=incident.resolved_at,
                resolution_note=incident.resolution_note,
            )
        )
        await self._session.execute(stmt)
