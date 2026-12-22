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

wallet_top_up_queue = RabbitQueue("billing.wallet_top_up",routing_key="wallet.top_up",durable=True,arguments={
    "x-dead-letter-exchange": "billing.dlx",
    "x-dead-letter-routing-key": "wallet.top_up.dlq",
})

wallet_top_up_dlq = RabbitQueue(
    "billing.wallet_top_up.dlq",
    routing_key="wallet.top_up.dlq",
    durable=True,
)