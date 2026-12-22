class DomainError(Exception):
    pass

class InvalidPaymentAmountError(DomainError):
    pass

class InsufficientFundsError(DomainError):
    pass

class InvalidWalletError(DomainError):
    pass

class InvalidPaymentError(DomainError):
    pass
