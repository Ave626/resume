from decimal import Decimal
from uuid import uuid4

import pytest

from services.billing.domain.entities import Payment, PaymentStatus, Wallet
from services.billing.domain.exceptions import (
    InsufficientFundsError,
    InvalidPaymentAmountError,
    InvalidPaymentError,
    InvalidWalletError,
)


class TestWallet:
    def test_create_valid_wallet(self) -> None:
        user_id = uuid4()
        wallet = Wallet(user_id=user_id, balance=Decimal("100.00"), currency="RUB")

        assert wallet.user_id == user_id
        assert wallet.balance == Decimal("100.00")
        assert wallet.currency == "RUB"

    def test_negative_balance_raises(self) -> None:
        with pytest.raises(InvalidWalletError):
            Wallet(user_id=uuid4(), balance=Decimal("-0.01"), currency="RUB")

    @pytest.mark.parametrize("currency", ["", "RU", "RUBX"])
    def test_invalid_currency_raises(self, currency: str) -> None:
        with pytest.raises(InvalidWalletError):
            Wallet(user_id=uuid4(), balance=Decimal("10.00"), currency=currency)

    def test_can_charge_exact_balance(self) -> None:
        wallet = Wallet(user_id=uuid4(), balance=Decimal("100.00"))

        assert wallet.can_charge(Decimal("100.00")) is True
        assert wallet.can_charge(Decimal("100.01")) is False
        assert wallet.can_charge(Decimal("0")) is False
        assert wallet.can_charge(Decimal("-5")) is False

    def test_charge_decreases_balance(self) -> None:
        wallet = Wallet(user_id=uuid4(), balance=Decimal("1000.00"))

        wallet.charge(Decimal("350.50"))

        assert wallet.balance == Decimal("649.50")

    def test_charge_exact_balance_leaves_zero(self) -> None:
        wallet = Wallet(user_id=uuid4(), balance=Decimal("250.00"))

        wallet.charge(Decimal("250.00"))

        assert wallet.balance == Decimal("0.00")

    def test_charge_insufficient_funds_raises_and_preserves_balance(self) -> None:
        wallet = Wallet(user_id=uuid4(), balance=Decimal("100.00"))

        with pytest.raises(InsufficientFundsError):
            wallet.charge(Decimal("100.01"))

        assert wallet.balance == Decimal("100.00")

    @pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-10.00")])
    def test_charge_non_positive_amount_raises(self, amount: Decimal) -> None:
        wallet = Wallet(user_id=uuid4(), balance=Decimal("100.00"))

        with pytest.raises(InvalidPaymentAmountError):
            wallet.charge(amount)

    def test_top_up_increases_balance(self) -> None:
        wallet = Wallet(user_id=uuid4(), balance=Decimal("100.00"))

        wallet.top_up(Decimal("50.25"))

        assert wallet.balance == Decimal("150.25")

    @pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-1.00")])
    def test_top_up_non_positive_amount_raises(self, amount: Decimal) -> None:
        wallet = Wallet(user_id=uuid4(), balance=Decimal("100.00"))

        with pytest.raises(InvalidPaymentAmountError):
            wallet.top_up(amount)


class TestPayment:
    def test_create_success_payment(self) -> None:
        payment = Payment(
            id=uuid4(),
            order_id=uuid4(),
            user_id=uuid4(),
            amount=Decimal("500.00"),
            status=PaymentStatus.SUCCESS,
            currency="RUB",
        )

        assert payment.status == PaymentStatus.SUCCESS
        assert payment.reason is None

    def test_failed_payment_without_reason_raises(self) -> None:
        with pytest.raises(InvalidPaymentError):
            Payment(
                id=uuid4(),
                order_id=uuid4(),
                user_id=uuid4(),
                amount=Decimal("500.00"),
                status=PaymentStatus.FAILED,
                currency="RUB",
                reason=None,
            )

    @pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-100.00")])
    def test_non_positive_payment_amount_raises(self, amount: Decimal) -> None:
        with pytest.raises(InvalidPaymentAmountError):
            Payment(
                id=uuid4(),
                order_id=uuid4(),
                user_id=uuid4(),
                amount=amount,
                status=PaymentStatus.SUCCESS,
                currency="RUB",
            )

    @pytest.mark.parametrize("currency", ["", "US", "USDD"])
    def test_invalid_payment_currency_raises(self, currency: str) -> None:
        with pytest.raises(InvalidPaymentError):
            Payment(
                id=uuid4(),
                order_id=uuid4(),
                user_id=uuid4(),
                amount=Decimal("10.00"),
                status=PaymentStatus.SUCCESS,
                currency=currency,
            )
