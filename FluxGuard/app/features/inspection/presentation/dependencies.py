from functools import lru_cache
from fastapi import Depends
from app.core.infrastructure.broker.rabbitmq import rabbitmq_client
from app.core.infrastructure.database.database import session_factory
from app.core.infrastructure.redis.client import redis_client
from app.features.inspection.application import (
    IInspectionStore,
    ITelemetryPublisher,
    InspectRequestUseCase,
)
from app.features.inspection.infrastructure import (
    RabbitMqTelemetryPublisher,
    RedisInspectionStore,
)


@lru_cache(maxsize=1)
def get_inspection_store() -> IInspectionStore:
    return RedisInspectionStore(
        redis_client=redis_client,
        session_factory=session_factory,
    )


@lru_cache(maxsize=1)
def get_telemetry_publisher() -> ITelemetryPublisher:
    return RabbitMqTelemetryPublisher(client=rabbitmq_client)


def get_inspect_request_use_case(
    store: IInspectionStore = Depends(get_inspection_store),
    publisher: ITelemetryPublisher = Depends(get_telemetry_publisher),
) -> InspectRequestUseCase:
    return InspectRequestUseCase(store=store, publisher=publisher)
