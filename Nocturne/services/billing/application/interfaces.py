from typing import Protocol
from uuid import UUID
from services.billing.domain.entities import Wallet,Payment

class WalletRepository(Protocol):
    async def get_by_user_id_for_update(self,user_id : UUID) -> Wallet | None: ...
    async def save(self,wallet : Wallet) -> None: ...


class PaymentRepository(Protocol):
    async def add(self,payment : Payment) -> None: ...

class ProcessedEventRepository(Protocol):
    async def mark_processed(self,event_id : UUID) -> bool: ...

