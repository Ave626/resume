from dataclasses import dataclass
from uuid import UUID,uuid4
from decimal import Decimal
from services.billing.application.unit_of_work import UnitOfWork
from services.billing.domain.entities import Payment,PaymentStatus
from services.billing.application.exceptions import DuplicateEventError
from services.billing.domain.exceptions import InsufficientFundsError

@dataclass(slots=True,frozen=True)
class ChargeWalletCommand:
    event_id : UUID
    order_id : UUID
    user_id : UUID
    amount : Decimal
    currency : str


class ChargeWalletUseCase:
    def __init__(self,uow : UnitOfWork) -> None:
        self.uow = uow
    
    async def execute(self,command : ChargeWalletCommand) -> Payment:
        async with self.uow:
            is_new = await self.uow.processed_events.mark_processed(command.event_id)
            if not is_new:
                raise DuplicateEventError("Duplicate")
            
            wallet = await self.uow.wallets.get_by_user_id_for_update(command.user_id)

            if wallet is None:
                payment = Payment(
                    id=uuid4(),
                    order_id=command.order_id,
                    user_id=command.user_id,
                    amount=command.amount,
                    currency=command.currency,
                    status=PaymentStatus.FAILED,
                    reason="wallet_not_found"
                )
            elif wallet.currency != command.currency:
                payment = Payment(
                    id=uuid4(),
                    order_id=command.order_id,
                    user_id=command.user_id,
                    amount=command.amount,
                    currency=command.currency,
                    status=PaymentStatus.FAILED,
                    reason="currency_mismatch"
                )
            else:
                try:
                    wallet.charge(command.amount)
                    await self.uow.wallets.save(wallet)
                    payment = Payment(
                        id=uuid4(),
                        order_id=command.order_id,
                        user_id=command.user_id,
                        amount=command.amount,
                        currency=command.currency,
                        status=PaymentStatus.SUCCESS,
                    )
                except InsufficientFundsError:
                    payment = Payment(
                        id=uuid4(),
                        order_id=command.order_id,
                        user_id=command.user_id,
                        amount=command.amount,
                        currency=command.currency,
                        status=PaymentStatus.FAILED,
                        reason="insufficient_funds"
                    )
            await self.uow.payments.add(payment)
            await self.uow.commit()
            return payment
            


