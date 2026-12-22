from shared.contracts.envelope import EventEnvelope
from uuid import UUID
from decimal import Decimal
from pydantic import Field

class PaymentRequested(EventEnvelope):
    order_id : UUID
    user_id : UUID
    amount : Decimal = Field(gt=0)
    currency : str = "RUB"

class PaymentSucceeded(EventEnvelope):
    order_id : UUID
    payment_id : UUID
    amount : Decimal
    currency : str = "RUB"

class PaymentFailed(EventEnvelope):
    order_id : UUID
    reason : str

class WalletTopUpRequested(EventEnvelope):
    user_id : UUID
    amount : Decimal = Field(gt=0)
    currency : str = "RUB"
    