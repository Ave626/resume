from faststream.rabbit import ExchangeType,RabbitBroker,RabbitExchange,RabbitQueue
from shared.contracts.billing import PaymentRequested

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
