from app.core.infrastructure.broker.taskiq import broker
from taskiq import TaskiqEvents, TaskiqState
from app.core.infrastructure.redis.client import close_redis
from app.core.infrastructure.database.database import engine
from app.features.auth.infrastructure.workers.tasks import send_otp_email_task
from app.features.telemetry.infrastructure import TelemetryBatchConsumer
from app.core.infrastructure.config.settings import settings
from app.core.infrastructure.database.database import session_factory


import logging

logger = logging.getLogger("worker")

telemetry = TelemetryBatchConsumer(rabbit_url=settings.rabbitmq_url,session_factory=session_factory)

@broker.on_event(TaskiqEvents.WORKER_STARTUP)
async def startup(_state: TaskiqState) -> None:
    logger.info("Запуск воркера")
    telemetry.start()


@broker.on_event(TaskiqEvents.WORKER_SHUTDOWN)
async def shutdown(_state: TaskiqState) -> None:
    await telemetry.stop()
    await close_redis()
    await engine.dispose()
