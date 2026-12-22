from sqlalchemy.ext.asyncio import AsyncSession,async_sessionmaker
from services.billing.infrastructure.db.repositories import SqlAlchemyPaymentRepository,SqlAlchemyProcessedEventRepository,SqlAlchemyWalletRepository
from typing import Self

class SqlAlchemyUnitOfWork:
    def __init__(self,session_factory : async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
    
    async def __aenter__(self) -> Self:
        self._session = self._session_factory()
        self.wallets = SqlAlchemyWalletRepository(self._session)
        self.payments = SqlAlchemyPaymentRepository(self._session)
        self.processed_events = SqlAlchemyProcessedEventRepository(self._session)
        return self
    
    async def __aexit__(self,exc_type,exc_val,exc_tb) -> None:
        try:
            if exc_type is not None:
                await self.rollback()
        finally:
            await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()
    
    async def rollback(self) -> None:
        await self._session.rollback()