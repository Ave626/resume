from sqlalchemy.orm import mapped_column,Mapped
from sqlalchemy import Uuid,Numeric,String,DateTime
from services.billing.infrastructure.db.session import Base
from decimal import Decimal
from datetime import datetime,UTC
from uuid import UUID


class WalletModel(Base):
    __tablename__ = "wallets"

    user_id : Mapped[UUID] = mapped_column(Uuid,primary_key=True)
    balance : Mapped[Decimal] = mapped_column(Numeric(12,2),nullable=False)
    currency : Mapped[str] = mapped_column(String(3),nullable=False,default="RUB")

class PaymentModel(Base):
    __tablename__ = "payments"

    id : Mapped[UUID] = mapped_column(Uuid,primary_key=True)
    order_id : Mapped[UUID] = mapped_column(Uuid,index=True,nullable=False)
    user_id : Mapped[UUID] = mapped_column(Uuid,index=True,nullable=False)
    amount : Mapped[Decimal] = mapped_column(Numeric(12,2),nullable=False)
    status : Mapped[str] = mapped_column(String(16),nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    reason : Mapped[str | None] = mapped_column(String(64),nullable=True)
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True),default=lambda:datetime.now(tz=UTC))

class ProcessedEventModel(Base):
    __tablename__ = "processed_events"
    event_id : Mapped[UUID] = mapped_column(Uuid,primary_key=True)
    processed_at : Mapped[datetime] = mapped_column(DateTime(timezone=True),default=lambda:datetime.now(tz=UTC))

