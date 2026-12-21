```python
from faststream import FastStream,Logger,AckPolicy
from faststream.rabbit import ExchangeType,RabbitBroker,RabbitExchange,RabbitQueue
from shared.contracts.billing import PaymentRequested

broker = RabbitBroker("amqp://nocturne:nocturne@localhost:5672/")

app = FastStream(broker)

billing_exchange = RabbitExchange("billing.events",type=ExchangeType.DIRECT,durable=True)

payment_requested_queue = RabbitQueue(
    "billing.payment_requested",
    routing_key="payment.requested",
    durable=True,
    arguments={
        "x-dead-letter-exchange": "billing.dlx",
        "x-dead-letter-routing-key": "payment.requested.dlq",
    }
    )

billing_dlx = RabbitExchange("billing.dlx",type=ExchangeType.DIRECT,durable=True)
payment_requested_dlq = RabbitQueue("billing.payment_requested.dlq",routing_key="payment.requested.dlq",durable=True)

@app.after_startup
async def setup_dlq() -> None:
    dlx = await broker.declare_exchange(billing_dlx)
    dlq = await broker.declare_queue(payment_requested_dlq)
    await dlq.bind(dlx,routing_key="payment.requested.dlq")

@broker.subscriber(payment_requested_queue,billing_exchange,ack_policy=AckPolicy.REJECT_ON_ERROR)
async def handle_payment_requested(event : PaymentRequested,logger : Logger) -> None:
    logger.info(
        "Payment requested: order=%s user=%s amount=%s %s corr=%s",
        event.order_id,
        event.user_id,
        event.amount,
        event.currency,
        event.correlation_id,
    )
```