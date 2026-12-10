import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from app.core.application.exceptions import UnauthorizedError
from app.features.inspection.application.dto import TelemetryEvent
from app.features.inspection.application.interfaces import (
    IInspectionStore,
    ITelemetryPublisher,
)
from app.features.inspection.domain import (
    InspectDecision,
    InspectionResult,
    find_matching_rule,
)

logger = logging.getLogger(__name__)


@dataclass(slots=True, frozen=True)
class InspectRequestCommand:
    api_key: str
    client_ip: str
    path: str
    method: str


class InspectRequestUseCase:
    def __init__(
        self,
        store: IInspectionStore,
        publisher: ITelemetryPublisher,
    ) -> None:
        self.store = store
        self.publisher = publisher

    async def execute(self, command: InspectRequestCommand) -> InspectionResult:
        start = time.perf_counter()
        project_id = await self.store.resolve_project_id(command.api_key)
        if project_id is None:
            raise UnauthorizedError("Invalid or inactive API key.")

        result = await self._evaluate(project_id, command)
        latency_ms = (time.perf_counter() - start) * 1000.0
        await self._publish_safe(project_id, command, result, latency_ms)
        return result

    async def _evaluate(
        self, project_id: str, command: InspectRequestCommand
    ) -> InspectionResult:
        if await self.store.is_blacklisted(project_id, command.client_ip):
            return InspectionResult(
                decision=InspectDecision.BLOCK,
                reason="blacklist",
            )

        rules = await self.store.get_rules(project_id)
        rule = find_matching_rule(rules, command.path, command.method)
        if rule is None:
            return InspectionResult(
                decision=InspectDecision.ALLOW,
                reason="no_matching_rule",
            )

        if rule.action == "allow":
            return InspectionResult(
                decision=InspectDecision.ALLOW,
                rule_id=rule.id,
                reason="rule_allow",
            )

        if rule.action == "block":
            return InspectionResult(
                decision=InspectDecision.BLOCK,
                rule_id=rule.id,
                reason="rule_block",
            )

        if rule.action == "rate_limit":
            if rule.limit is None or rule.window_seconds is None:
                logger.warning(
                    "Invalid rate_limit rule %s in cache (missing limit/window).",
                    rule.id,
                )
                return InspectionResult(
                    decision=InspectDecision.ALLOW,
                    rule_id=rule.id,
                    reason="invalid_rule_fail_open",
                )

            rl = await self.store.check_rate_limit(
                rule_id=rule.id,
                client_ip=command.client_ip,
                limit=rule.limit,
                window_seconds=rule.window_seconds,
            )
            if rl.allowed:
                return InspectionResult(
                    decision=InspectDecision.ALLOW,
                    rule_id=rule.id,
                    remaining=rl.remaining,
                    reason="rate_limit_ok",
                )
            return InspectionResult(
                decision=InspectDecision.RATE_LIMIT,
                rule_id=rule.id,
                remaining=0,
                retry_after_seconds=rl.retry_after_seconds,
                reason="rate_limit_exceeded",
            )

        logger.warning("Unknown rule action '%s' for rule %s.", rule.action, rule.id)
        return InspectionResult(
            decision=InspectDecision.ALLOW,
            rule_id=rule.id,
            reason="unknown_action_fail_open",
        )

    async def _publish_safe(
        self,
        project_id: str,
        command: InspectRequestCommand,
        result: InspectionResult,
        latency_ms: float,
    ) -> None:
        event = TelemetryEvent(
            project_id=project_id,
            client_ip=command.client_ip,
            path=command.path,
            method=command.method,
            decision=result.decision,
            rule_id=result.rule_id,
            reason=result.reason,
            latency_ms=round(latency_ms, 3),
            timestamp=datetime.now(tz=UTC),
        )
        try:
            await self.publisher.publish(event)
        except Exception:
            logger.warning("Failed to publish telemetry event.", exc_info=True)
