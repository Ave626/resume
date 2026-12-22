from faststream import FastStream,Logger,AckPolicy,Depends
from faststream.rabbit import RabbitRouter
from services.billing.presentation.messaging.topology import payment_requested_queue,billing_exchange
from services.billing.application.use_cases.charge_wallet import ChargeWalletCommand,ChargeWalletUseCase
from services.billing.presentation.messaging.dependencies import get_charge_wallet_use_case
from services.billing.application.exceptions import DuplicateEventError
from shared.contracts.billing import PaymentRequested

router = RabbitRouter()

@router.subscriber(payment_requested_queue,billing_exchange,ack_policy=AckPolicy.REJECT_ON_ERROR)
async def handle_payment_requested(event : PaymentRequested,logger : Logger,use_case : ChargeWalletUseCase = Depends(get_charge_wallet_use_case,cast=False)) -> None:
    try:
        payment = await use_case.execute(
            ChargeWalletCommand(
                event_id=event.event_id,
                order_id=event.order_id,
                user_id=event.user_id,
                amount=event.amount,
                currency=event.currency,
            )
        )
    except DuplicateEventError:
        logger.warning(
            "Duplicate event skipped: event_id=%s order=%s",
            event.event_id,
            event.order_id
        )
        return
    logger.info("Payment processed: id=%s status=%s reason=%s", payment.id, payment.status, payment.reason)

