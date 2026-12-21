from datetime import datetime
from uuid import UUID
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from app.core.infrastructure.database.database import Base


class IncidentModel(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        Index(
            "ix_incidents_project_status_last_seen",
            "project_id",
            "status",
            "last_seen_at",
        ),
        Index(
            "ix_incidents_active_lookup",
            "project_id",
            "client_ip",
            "path",
            "incident_type",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    project_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rule_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("rules.id", ondelete="SET NULL"),
        nullable=True,
    )
    client_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    path: Mapped[str] = mapped_column(String(512), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    incident_type: Mapped[str] = mapped_column(String(32), nullable=False)
    event_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
