from faststream import Logger,AckPolicy,Depends,Context
from faststream.rabbit import RabbitRouter,RabbitBroker
from services.billing.presentation.messaging.topology import payment_requested_queue,billing_exchange,wallet_top_up_queue
from services.billing.application.use_cases.charge_wallet import ChargeWalletCommand,ChargeWalletUseCase
from services.billing.application.use_cases.top_up_wallet import TopUpWalletCommand,TopUpWalletUseCase
from services.billing.presentation.messaging.dependencies import get_charge_wallet_use_case,get_top_up_wallet_use_case
from services.billing.application.exceptions import DuplicateEventError
from services.billing.domain.entities import PaymentStatus
from shared.contracts.billing import PaymentFailed,PaymentSucceeded,PaymentRequested,WalletTopUpRequested
from uuid import uuid4

router = RabbitRouter()

@router.subscriber(payment_requested_queue,billing_exchange,ack_policy=AckPolicy.REJECT_ON_ERROR)
async def handle_payment_requested(
        event : PaymentRequested,
        logger : Logger,use_case : ChargeWalletUseCase = Depends(get_charge_wallet_use_case,cast=False),
        broker : RabbitBroker = Context("broker")
    ) -> None:
    payment = await use_case.execute(
        ChargeWalletCommand(
            event_id=event.event_id,
            order_id=event.order_id,
            user_id=event.user_id,
            amount=event.amount,
            currency=event.currency,
        )
    )
    if payment.status == PaymentStatus.SUCCESS:
            result_event = PaymentSucceeded(
                event_id=uuid4(),
                correlation_id=event.correlation_id,
                order_id=payment.order_id,
                payment_id=payment.id,
                amount=payment.amount,
                currency=payment.currency,
            )
            await broker.publish(
                result_event,
                exchange=billing_exchange,
                routing_key="payment.succeeded",
            )
    else:
            result_event = PaymentFailed(
                 event_id=uuid4(),
                correlation_id=event.correlation_id,
                order_id=payment.order_id,
                reason=payment.reason or "unknown",
            )
            await broker.publish(
                result_event,
                exchange=billing_exchange,
                routing_key="payment.failed",
            )


@router.subscriber(wallet_top_up_queue,billing_exchange,ack_policy=AckPolicy.REJECT_ON_ERROR)
async def handle_top_up_wallet(event: WalletTopUpRequested, logger: Logger, use_case: TopUpWalletUseCase = Depends(get_top_up_wallet_use_case, cast=False)):
    wallet = await use_case.execute(
        TopUpWalletCommand(
            event_id=event.event_id,
            user_id=event.user_id,
            amount=event.amount,
            currency=event.currency
        )
    )
    logger.info("Wallet topped up: user=%s balance=%s %s", wallet.user_id, wallet.balance, wallet.currency)