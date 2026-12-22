from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import pytest
from faststream.rabbit import RabbitBroker, RabbitQueue, TestRabbitBroker
from pydantic import ValidationError

from services.billing.domain.entities import Wallet
from services.billing.presentation.messaging.handlers import (
    handle_payment_requested,
    handle_top_up_wallet,
    router,
)
from services.billing.presentation.messaging.middlewares import exc_middleware
from services.billing.presentation.messaging.topology import (
    billing_exchange,
    payment_requested_queue,
    wallet_top_up_queue,
)
from shared.contracts.billing import PaymentFailed, PaymentSucceeded
from services.billing.tests.unit.application.test_use_cases import FakeUnitOfWork


def _build_test_broker() -> RabbitBroker:
    test_broker = RabbitBroker(middlewares=(exc_middleware,))
    test_broker.include_router(router)
    return test_broker


@pytest.mark.asyncio
class TestBillingHandlers:
    async def test_payment_requested_publishes_succeeded(self) -> None:
        user_id = uuid4()
        order_id = uuid4()
        correlation_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("1000.00"))})
        broker = _build_test_broker()

        succeeded_queue = RabbitQueue(
            "test.payment_succeeded",
            routing_key="payment.succeeded",
            durable=False,
        )
        received: list[PaymentSucceeded] = []

        @broker.subscriber(succeeded_queue, billing_exchange)
        async def capture(event: PaymentSucceeded) -> None:
            received.append(event)

        payload = {
            "event_id": str(uuid4()),
            "correlation_id": str(correlation_id),
            "order_id": str(order_id),
            "user_id": str(user_id),
            "amount": "400.00",
            "currency": "RUB",
        }

        with patch(
            "services.billing.presentation.messaging.dependencies.SqlAlchemyUnitOfWork",
            return_value=uow,
        ):
            async with TestRabbitBroker(broker) as br:
                await br.publish(
                    payload,
                    queue=payment_requested_queue,
                    exchange=billing_exchange,
                )

                handle_payment_requested.mock.assert_called_once()

        assert uow.wallet_store[user_id].balance == Decimal("600.00")
        assert len(received) == 1
        assert received[0].order_id == order_id
        assert received[0].correlation_id == correlation_id
        assert received[0].event_id != payload["event_id"]
        assert received[0].amount == Decimal("400.00")

    async def test_payment_requested_insufficient_funds_publishes_failed(self) -> None:
        user_id = uuid4()
        order_id = uuid4()
        correlation_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("100.00"))})
        broker = _build_test_broker()

        failed_queue = RabbitQueue(
            "test.payment_failed",
            routing_key="payment.failed",
            durable=False,
        )
        received: list[PaymentFailed] = []

        @broker.subscriber(failed_queue, billing_exchange)
        async def capture(event: PaymentFailed) -> None:
            received.append(event)

        payload = {
            "event_id": str(uuid4()),
            "correlation_id": str(correlation_id),
            "order_id": str(order_id),
            "user_id": str(user_id),
            "amount": "900.00",
            "currency": "RUB",
        }

        with patch(
            "services.billing.presentation.messaging.dependencies.SqlAlchemyUnitOfWork",
            return_value=uow,
        ):
            async with TestRabbitBroker(broker) as br:
                await br.publish(
                    payload,
                    queue=payment_requested_queue,
                    exchange=billing_exchange,
                )

        assert uow.wallet_store[user_id].balance == Decimal("100.00")
        assert len(received) == 1
        assert received[0].order_id == order_id
        assert received[0].correlation_id == correlation_id
        assert received[0].reason == "insufficient_funds"

    async def test_duplicate_payment_event_swallowed_by_middleware(self) -> None:
        user_id = uuid4()
        event_id = uuid4()
        uow = FakeUnitOfWork({user_id: Wallet(user_id=user_id, balance=Decimal("1000.00"))})
        broker = _build_test_broker()

        succeeded_queue = RabbitQueue(
            "test.payment_succeeded_dup",
            routing_key="payment.succeeded",
            durable=False,
        )
        received: list[PaymentSucceeded] = []

        @broker.subscriber(succeeded_queue, billing_exchange)
        async def capture(event: PaymentSucceeded) -> None:
            received.append(event)

        payload = {
            "event_id": str(event_id),
            "correlation_id": str(uuid4()),
            "order_id": str(uuid4()),
            "user_id": str(user_id),
            "amount": "200.00",
            "currency": "RUB",
        }

        with patch(
            "services.billing.presentation.messaging.dependencies.SqlAlchemyUnitOfWork",
            return_value=uow,
        ):
            async with TestRabbitBroker(broker) as br:
                await br.publish(
                    payload,
                    queue=payment_requested_queue,
                    exchange=billing_exchange,
                )
                await br.publish(
                    payload,
                    queue=payment_requested_queue,
                    exchange=billing_exchange,
                )

        assert uow.wallet_store[user_id].balance == Decimal("800.00")
        assert len(uow.payment_store) == 1
        assert len(received) == 1

    async def test_invalid_payment_amount_rejected_by_pydantic(self) -> None:
        broker = _build_test_broker()
        payload = {
            "event_id": str(uuid4()),
            "correlation_id": str(uuid4()),
            "order_id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount": "-10.00",
            "currency": "RUB",
        }

        async with TestRabbitBroker(broker) as br:
            with pytest.raises(ValidationError):
                await br.publish(
                    payload,
                    queue=payment_requested_queue,
                    exchange=billing_exchange,
                )

    async def test_wallet_top_up_creates_and_increments_wallet(self) -> None:
        user_id = uuid4()
        uow = FakeUnitOfWork()
        broker = _build_test_broker()

        first = {
            "event_id": str(uuid4()),
            "correlation_id": str(uuid4()),
            "user_id": str(user_id),
            "amount": "500.00",
            "currency": "RUB",
        }
        second = {
            "event_id": str(uuid4()),
            "correlation_id": str(uuid4()),
            "user_id": str(user_id),
            "amount": "250.00",
            "currency": "RUB",
        }

        with patch(
            "services.billing.presentation.messaging.dependencies.SqlAlchemyUnitOfWork",
            return_value=uow,
        ):
            async with TestRabbitBroker(broker) as br:
                await br.publish(
                    first,
                    queue=wallet_top_up_queue,
                    exchange=billing_exchange,
                )
                await br.publish(
                    second,
                    queue=wallet_top_up_queue,
                    exchange=billing_exchange,
                )

                assert handle_top_up_wallet.mock.call_count == 2

        assert uow.wallet_store[user_id].balance == Decimal("750.00")
