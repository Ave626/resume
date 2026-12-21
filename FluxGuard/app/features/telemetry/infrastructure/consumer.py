from app.core.infrastructure.config.settings import get_settings
from sqlalchemy.ext.asyncio import async_sessionmaker,AsyncSession
import asyncio
import aio_pika
import time
from app.features.telemetry.domain.telemetry import TelemetryRecord
from app.core.infrastructure.broker.rabbitmq import TELEMETRY_QUEUE_NAME
from app.features.incidents.application import DetectIncidentsFromTelemetryUseCase
from app.features.incidents.infrastructure import SqlAlchemyIncidentUnitOfWork
from app.features.telemetry.infrastructure.database.unit_of_work import SqlAlchemyTelemetryUnitOfWork
from uuid import uuid4,UUID
from app.core.domain.value_objects import ProjectId
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)            


class TelemetryBatchConsumer:
    def __init__(self,rabbit_url : str,session_factory : async_sessionmaker[AsyncSession],batch_size=200,flush_interval=1.0,prefetch_count=500):
        self.rabbit_url = rabbit_url
        self.session_factory = session_factory
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.prefetch_count = prefetch_count
        self.flag = asyncio.Event()
        self.task : asyncio.Task | None = None

    def start(self) -> None:
        if self.task is None or self.task.done():
            self.flag.clear()
            self.task = asyncio.create_task(self._run())
    
    async def stop(self) -> None:
        self.flag.set()
        if self.task is not None:
            try:
                await asyncio.wait_for(self.task,timeout=10)
            except TimeoutError:
                self.task.cancel()
        self.task = None

    async def _run(self):
        connect = await aio_pika.connect_robust(self.rabbit_url)
        try:
            channel = await connect.channel()
            await channel.set_qos(prefetch_count=self.prefetch_count)
            queue = await channel.declare_queue(TELEMETRY_QUEUE_NAME,durable=True)
            batch = []
            last_flush = time.monotonic()
            while not self.flag.is_set():
                timeout = max(0.05,(self.flush_interval -(time.monotonic() - last_flush)))
                message = await queue.get(timeout=timeout,fail=False)
                if message is not None:
                    record = self._parse_message(message)
                    if record is None:
                        await message.nack(requeue=False)
                    else:
                        batch.append((message,record))
                if len(batch) >= self.batch_size or (batch != [] and (time.monotonic() - last_flush) >= self.flush_interval):
                    await self._flush_batch(batch)
                    batch.clear()
                    last_flush = time.monotonic()
            if batch != []:
                await self._flush_batch(batch)
            
        finally:
            await connect.close()
    
    @staticmethod
    def _parse_message(message):
        try:
            data = json.loads(message.body.decode("utf-8"))
            return TelemetryRecord(
                id = uuid4(),
                project_id=ProjectId(UUID(data["project_id"])),
                client_ip = str(data["client_ip"]),
                path = str(data["path"]),
                method=str(data["method"]),
                decision=str(data["decision"]),
                rule_id = UUID(data.get("rule_id")) if data.get("rule_id") else None,
                reason = data.get("reason"),
                latency_ms=float(data["latency_ms"]),
                created_at = datetime.fromisoformat(data["timestamp"]),
            )
        except Exception:
            logger.warning("Failed to parse telemetry message",exc_info=True)

    async def _flush_batch(self,batch):
        records = [x[1] for x in batch]
        try:
            async with SqlAlchemyTelemetryUnitOfWork(self.session_factory) as uow:
                await uow.telemetry.bulk_insert(records)
                await uow.commit()
            for message in batch:
                await message[0].ack()
        except Exception:
            logger.warning("Failed to flush batch",exc_info=True)
            for message in batch:   
                await message[0].nack(requeue=True)
            return

        try:
            detector = DetectIncidentsFromTelemetryUseCase(
                SqlAlchemyIncidentUnitOfWork(self.session_factory)
            )
            await detector.execute(records)
        except Exception:
            logger.warning("Failed to detect incidents from telemetry batch", exc_info=True)

        