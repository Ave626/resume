class ApplicationError(Exception):
    pass

class WalletNotFoundError(ApplicationError):
    pass

class DuplicateEventError(ApplicationError):
    pass
