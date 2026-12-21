from enum import StrEnum
from dataclasses import dataclass
from uuid import UUID
from decimal import Decimal
from services.billing.domain.exceptions import InsufficientFundsError,InvalidPaymentAmountError,InvalidWalletError

class PaymentStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"

@dataclass(slots=True)
class Wallet:
    user_id : UUID
    balance : Decimal
    currency : str = "RUB"

    def __post_init__(self):
        self._validate()

    def _validate(self):
        if self.balance < 0:
            raise InvalidWalletError("Balance cannot be negative")
        if len(self.currency) != 3:
            raise InvalidWalletError("Currency must be a 3-letter ISO code")

    def can_charge(self,amount : Decimal) -> bool:
        return amount > 0 and self.balance >= amount
    
    def charge(self,amount : Decimal) -> None:
        if amount <= 0:
            raise InvalidPaymentAmountError("Amount must be positive")
        if self.balance < amount:
            raise InsufficientFundsError("No money for payment")
        self.balance -= amount
        
