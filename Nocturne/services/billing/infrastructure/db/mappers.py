from services.billing.domain.entities import Payment,Wallet,PaymentStatus
from services.billing.infrastructure.db.models import PaymentModel,WalletModel

class WalletMapper:
    @staticmethod
    def to_domain(model : WalletModel) -> Wallet:
        return Wallet(
            user_id=model.user_id,
            balance=model.balance,
            currency=model.currency,
        )
    
    @staticmethod
    def to_model(entity : Wallet) -> WalletModel:
        return WalletModel(
            user_id = entity.user_id,
            balance = entity.balance,
            currency = entity.currency
        )

class PaymentMapper:
    @staticmethod
    def to_domain(model : PaymentModel) -> Payment:
        return Payment(
            id=model.id,
            order_id=model.order_id,
            user_id=model.user_id,
            amount=model.amount,
            status=PaymentStatus(model.status),
            currency=model.currency,
            reason = model.reason,
        )

    @staticmethod
    def to_model(entity : Payment) -> PaymentModel:
        return PaymentModel(
            id=entity.id,
            order_id=entity.order_id,
            user_id=entity.user_id,
            amount=entity.amount,
            status=entity.status.value,
            currency=entity.currency,
            reason = entity.reason,
        )