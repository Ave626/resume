import json
from app.core.infrastructure.broker.rabbitmq import (
    TELEMETRY_QUEUE_NAME,
    RabbitMQClient,
)
from app.features.inspection.application import ITelemetryPublisher, TelemetryEvent


class RabbitMqTelemetryPublisher(ITelemetryPublisher):
    def __init__(self, client: RabbitMQClient) -> None:
        self._client = client

    async def publish(self, event: TelemetryEvent) -> None:
        payload = {
            "project_id": event.project_id,
            "client_ip": event.client_ip,
            "path": event.path,
            "method": event.method,
            "decision": event.decision.value,
            "rule_id": event.rule_id,
            "reason": event.reason,
            "latency_ms": event.latency_ms,
            "timestamp": event.timestamp.isoformat(),
        }
        await self._client.publish(
            routing_key=TELEMETRY_QUEUE_NAME,
            body=json.dumps(payload).encode("utf-8"),
        )

