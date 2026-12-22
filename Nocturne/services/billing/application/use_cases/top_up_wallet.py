from dataclasses import dataclass
from uuid import UUID
from decimal import Decimal
from services.billing.application.unit_of_work import UnitOfWork
from services.billing.application.exceptions import DuplicateEventError
from services.billing.domain.exceptions import InvalidWalletError
from services.billing.domain.entities import Wallet

@dataclass(frozen=True,slots=True)
class TopUpWalletCommand:
    event_id : UUID
    user_id : UUID
    amount : Decimal
    currency : str

class TopUpWalletUseCase:
    def __init__(self,uow : UnitOfWork) -> None:
        self.uow = uow
    
    async def execute(self,command : TopUpWalletCommand):
        async with self.uow:
            is_new = await self.uow.processed_events.mark_processed(command.event_id)
            if not is_new:
                raise DuplicateEventError("Duplicate")
            
            wallet = await self.uow.wallets.get_by_user_id_for_update(command.user_id)
            if wallet is None:
                wallet = Wallet(
                    command.user_id,
                    command.amount,
                    command.currency,
                )
            else:
                if wallet.currency == command.currency:
                    wallet.top_up(command.amount)
                else:
                    raise InvalidWalletError("Different currency")
            await self.uow.wallets.save(wallet)
            await self.uow.commit()
            return wallet
