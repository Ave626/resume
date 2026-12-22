from faststream import FastStream,Logger,AckPolicy
from faststream.rabbit import ExchangeType,RabbitBroker,RabbitExchange,RabbitQueue
from shared.contracts.billing import PaymentRequested
from services.billing.presentation.messaging.handlers import router
from services.billing.infrastructure.db.session import engine
from services.billing.presentation.messaging.topology import billing_dlx, payment_requested_dlq,wallet_top_up_dlq
from services.billing.presentation.messaging.middlewares import exc_middleware


broker = RabbitBroker("amqp://nocturne:nocturne@localhost:5672/",middlewares=(exc_middleware,))

app = FastStream(broker)

broker.include_router(router)


@app.after_startup
async def setup_dlq() -> None:
    dlx = await broker.declare_exchange(billing_dlx)
    dlq = await broker.declare_queue(payment_requested_dlq)
    top_up_dlq = await broker.declare_queue(wallet_top_up_dlq)
    await top_up_dlq.bind(dlx, routing_key="wallet.top_up.dlq")
    await dlq.bind(dlx,routing_key="payment.requested.dlq")

@app.after_shutdown
async def close() -> None:
    await engine.dispose()



