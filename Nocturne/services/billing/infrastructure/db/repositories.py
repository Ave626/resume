from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from services.billing.infrastructure.db.models import WalletModel,ProcessedEventModel
from services.billing.infrastructure.db.mappers import PaymentMapper,WalletMapper
from services.billing.domain.entities import Wallet,Payment
from datetime import UTC, datetime
from sqlalchemy.dialects.postgresql import insert
from uuid import UUID


class SqlAlchemyWalletRepository:
    def __init__(self,session : AsyncSession) -> None:
        self.session = session
    
    async def get_by_user_id_for_update(self,user_id) -> Wallet | None:
        stmt = select(WalletModel).where(WalletModel.user_id == user_id).with_for_update()
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return WalletMapper.to_domain(model) if model else None
    
    async def save(self,wallet : Wallet) -> None:
        await self.session.merge(WalletMapper.to_model(wallet))
        await self.session.flush()
    

class SqlAlchemyPaymentRepository:
    def __init__(self,session : AsyncSession) ->  None:
        self.session = session
    async def add(self,payment : Payment) -> None:
        self.session.add(PaymentMapper.to_model(payment))
        await self.session.flush()
    

class SqlAlchemyProcessedEventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def mark_processed(self, event_id: UUID) -> bool:
        stmt = (
            insert(ProcessedEventModel)
            .values(event_id=event_id, processed_at=datetime.now(tz=UTC))
            .on_conflict_do_nothing(index_elements=[ProcessedEventModel.event_id])
            .returning(ProcessedEventModel.event_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None


