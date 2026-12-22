from decimal import Decimal
from types import TracebackType
from typing import Self
from uuid import UUID, uuid4

import pytest

from services.billing.application.exceptions import DuplicateEventError
from services.billing.application.use_cases.charge_wallet import (
    ChargeWalletCommand,
    ChargeWalletUseCase,
)
from services.billing.application.use_cases.top_up_wallet import (
    TopUpWalletCommand,
    TopUpWalletUseCase,
)
from services.billing.domain.entities import Payment, PaymentStatus, Wallet
from services.billing.domain.exceptions import InvalidWalletError


class FakeWalletRepository:
    def __init__(self, store: dict[UUID, Wallet]) -> None:
        self._store = store

    async def get_by_user_id_for_update(self, user_id: UUID) -> Wallet | None:
        wallet = self._store.get(user_id)
        if wallet is None:
            return None
        return Wallet(
            user_id=wallet.user_id,
            balance=wallet.balance,
            currency=wallet.currency,
        )

    async def save(self, wallet: Wallet) -> None:
        self._store[wallet.user_id] = Wallet(
            user_id=wallet.user_id,
            balance=wallet.balance,
            currency=wallet.currency,
        )


class FakePaymentRepository:
    def __init__(self, store: list[Payment]) -> None:
        self._store = store

    async def add(self, payment: Payment) -> None:
        self._store.append(payment)


class FakeProcessedEventRepository:
    def __init__(self, store: set[UUID]) -> None:
        self._store = store

    async def mark_processed(self, event_id: UUID) -> bool:
        if event_id in self._store:
            return False
        self._store.add(event_id)
        return True


class FakeUnitOfWork:
    def __init__(self, wallets: dict[UUID, Wallet] | None = None) -> None:
        self.wallet_store: dict[UUID, Wallet] = wallets if wallets is not None else {}
        self.payment_store: list[Payment] = []
        self.processed_store: set[UUID] = set()
        self.committed = False
        self.rolled_back = False

        self.wallets = FakeWalletRepository(self.wallet_store)
        self.payments = FakePaymentRepository(self.payment_store)
        self.processed_events = FakeProcessedEventRepository(self.processed_store)

    async def __aenter__(self) -> Self:
        self.committed = False
        self.rolled_back = False
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True


@pytest.mark.asyncio
class TestChargeWalletUseCase:
    async def test_charge_success(self) -> None:
        user_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("1000.00"))})
        use_case = ChargeWalletUseCase(uow)
        cmd = ChargeWalletCommand(
            event_id=uuid4(),
            order_id=uuid4(),
            user_id=user_id,
            amount=Decimal("400.00"),
            currency="RUB",
        )

        payment = await use_case.execute(cmd)

        assert payment.status == PaymentStatus.SUCCESS
        assert payment.reason is None
        assert uow.wallet_store[user_id].balance == Decimal("600.00")
        assert len(uow.payment_store) == 1
        assert cmd.event_id in uow.processed_store
        assert uow.committed is True

    async def test_duplicate_event_raises_without_charging(self) -> None:
        user_id = uuid4()
        event_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("1000.00"))})
        uow.processed_store.add(event_id)
        use_case = ChargeWalletUseCase(uow)
        cmd = ChargeWalletCommand(
            event_id=event_id,
            order_id=uuid4(),
            user_id=user_id,
            amount=Decimal("400.00"),
            currency="RUB",
        )

        with pytest.raises(DuplicateEventError):
            await use_case.execute(cmd)

        assert uow.wallet_store[user_id].balance == Decimal("1000.00")
        assert uow.payment_store == []
        assert uow.committed is False
        assert uow.rolled_back is True

    async def test_insufficient_funds_records_failed_payment(self) -> None:
        user_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("100.00"))})
        use_case = ChargeWalletUseCase(uow)
        cmd = ChargeWalletCommand(
            event_id=uuid4(),
            order_id=uuid4(),
            user_id=user_id,
            amount=Decimal("500.00"),
            currency="RUB",
        )

        payment = await use_case.execute(cmd)

        assert payment.status == PaymentStatus.FAILED
        assert payment.reason == "insufficient_funds"
        assert uow.wallet_store[user_id].balance == Decimal("100.00")
        assert uow.committed is True

    async def test_wallet_not_found_records_failed_payment(self) -> None:
        uow = FakeUnitOfWork()
        use_case = ChargeWalletUseCase(uow)
        cmd = ChargeWalletCommand(
            event_id=uuid4(),
            order_id=uuid4(),
            user_id=uuid4(),
            amount=Decimal("50.00"),
            currency="RUB",
        )

        payment = await use_case.execute(cmd)

        assert payment.status == PaymentStatus.FAILED
        assert payment.reason == "wallet_not_found"
        assert uow.committed is True

    async def test_currency_mismatch_records_failed_payment(self) -> None:
        user_id = uuid4()
        uow = FakeUnitOfWork(
            {user_id: Wallet(user_id=user_id, balance=Decimal("1000.00"), currency="USD")}
        )
        use_case = ChargeWalletUseCase(uow)
        cmd = ChargeWalletCommand(
            event_id=uuid4(),
            order_id=uuid4(),
            user_id=user_id,
            amount=Decimal("100.00"),
            currency="RUB",
        )

        payment = await use_case.execute(cmd)

        assert payment.status == PaymentStatus.FAILED
        assert payment.reason == "currency_mismatch"
        assert uow.wallet_store[user_id].balance == Decimal("1000.00")
        assert uow.committed is True


@pytest.mark.asyncio
class TestTopUpWalletUseCase:
    async def test_creates_new_wallet(self) -> None:
        user_id = uuid4()
        uow = FakeUnitOfWork()
        use_case = TopUpWalletUseCase(uow)
        cmd = TopUpWalletCommand(
            event_id=uuid4(),
            user_id=user_id,
            amount=Decimal("500.00"),
            currency="RUB",
        )

        wallet = await use_case.execute(cmd)

        assert wallet.user_id == user_id
        assert wallet.balance == Decimal("500.00")
        assert uow.wallet_store[user_id].balance == Decimal("500.00")
        assert uow.committed is True

    async def test_tops_up_existing_wallet(self) -> None:
        user_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("500.00"))})
        use_case = TopUpWalletUseCase(uow)
        cmd = TopUpWalletCommand(
            event_id=uuid4(),
            user_id=user_id,
            amount=Decimal("250.00"),
            currency="RUB",
        )

        wallet = await use_case.execute(cmd)

        assert wallet.balance == Decimal("750.00")
        assert uow.wallet_store[user_id].balance == Decimal("750.00")
        assert uow.committed is True

    async def test_duplicate_top_up_raises(self) -> None:
        user_id = uuid4()
        event_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("500.00"))})
        uow.processed_store.add(event_id)
        use_case = TopUpWalletUseCase(uow)
        cmd = TopUpWalletCommand(
            event_id=event_id,
            user_id=user_id,
            amount=Decimal("250.00"),
            currency="RUB",
        )

        with pytest.raises(DuplicateEventError):
            await use_case.execute(cmd)

        assert uow.wallet_store[user_id].balance == Decimal("500.00")
        assert uow.committed is False

    async def test_currency_mismatch_raises(self) -> None:
        user_id = uuid4()
        uow = FakeUnitOfWork(
            {user_id: Wallet(user_id=user_id, balance=Decimal("500.00"), currency="USD")}
        )
        use_case = TopUpWalletUseCase(uow)
        cmd = TopUpWalletCommand(
            event_id=uuid4(),
            user_id=user_id,
            amount=Decimal("100.00"),
            currency="RUB",
        )

        with pytest.raises(InvalidWalletError):
            await use_case.execute(cmd)

        assert uow.wallet_store[user_id].balance == Decimal("500.00")
        assert uow.committed is False
        assert uow.rolled_back is True
