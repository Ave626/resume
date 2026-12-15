from sqlalchemy.orm import mapped_column,Mapped
from sqlalchemy import ForeignKey,Integer,String,Uuid,Float,DateTime,Index,text
from datetime import datetime,timezone
from app.core.infrastructure.database.database import Base
from uuid import UUID

class TelemetryRecordModel(Base):
    __tablename__="telemetry_records"

    id : Mapped[UUID] = mapped_column(Uuid,primary_key=True)
    project_id : Mapped[UUID] = mapped_column(Uuid,ForeignKey("projects.id",ondelete="CASCADE"),nullable=False)
    client_ip : Mapped[str] = mapped_column(String(45),nullable=False)
    path : Mapped[str] = mapped_column(String(512),nullable=False)
    method : Mapped[str] = mapped_column(String(16),nullable=False)
    decision : Mapped[str] = mapped_column(String(16),nullable=False)
    rule_id : Mapped[UUID | None] = mapped_column(Uuid)
    reason : Mapped[str | None] = mapped_column(String(64))
    latency_ms : Mapped[float] = mapped_column(Float,nullable=False)
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True),nullable=False)

    __table_args__ = (
        Index("project_time_index",project_id,created_at),
        Index("ix_telemetry_project_decision_created",project_id,created_at,postgresql_where=text("decision != 'allow'"))
    )