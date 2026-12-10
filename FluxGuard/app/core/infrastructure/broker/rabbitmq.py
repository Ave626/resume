import aio_pika
from aio_pika import DeliveryMode, Message
from aio_pika.abc import AbstractChannel, AbstractRobustConnection
from app.core.infrastructure.config.settings import settings

TELEMETRY_QUEUE_NAME = "telemetry.events"


class RabbitMQClient:
    def __init__(self, url: str) -> None:
        self._url = url
        self._connection: AbstractRobustConnection | None = None
        self._channel: AbstractChannel | None = None

    async def connect(self) -> None:
        if self._connection is not None and not self._connection.is_closed:
            return
        self._connection = await aio_pika.connect_robust(self._url)
        self._channel = await self._connection.channel(publisher_confirms=False)
        await self._channel.declare_queue(TELEMETRY_QUEUE_NAME, durable=True)

    async def publish(self, routing_key: str, body: bytes) -> None:
        if self._channel is None or self._channel.is_closed:
            await self.connect()
        assert self._channel is not None
        await self._channel.default_exchange.publish(
            Message(
                body=body,
                content_type="application/json",
                delivery_mode=DeliveryMode.PERSISTENT,
            ),
            routing_key=routing_key,
        )

    async def close(self) -> None:
        if self._channel is not None and not self._channel.is_closed:
            await self._channel.close()
        if self._connection is not None and not self._connection.is_closed:
            await self._connection.close()
        self._channel = None
        self._connection = None


rabbitmq_client = RabbitMQClient(settings.rabbitmq_url)

