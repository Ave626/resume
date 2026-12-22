from enum import StrEnum
from dataclasses import dataclass
from uuid import UUID
from decimal import Decimal
from services.billing.domain.exceptions import InsufficientFundsError,InvalidPaymentAmountError,InvalidWalletError,InvalidPaymentError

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
    
    def top_up(self,amount : Decimal) -> None:
        if amount <= 0 :
            raise InvalidPaymentAmountError("Amount must be positive")
        self.balance += amount
        

@dataclass(slots=True)
class Payment:
    id : UUID
    order_id : UUID
    user_id : UUID
    amount : Decimal
    status : PaymentStatus
    currency : str = "RUB"
    reason : str | None = None

    def __post_init__(self):
        self._validate()

    def _validate(self):
        if len(self.currency) != 3:
            raise InvalidPaymentError("Currency must be a 3-letter ISO code")
        if self.amount <= 0:
            raise InvalidPaymentAmountError("No below zero amount")
        if self.status == PaymentStatus.FAILED and (not self.reason or not self.reason.strip()):
            raise InvalidPaymentError("Failed without reason")
        
