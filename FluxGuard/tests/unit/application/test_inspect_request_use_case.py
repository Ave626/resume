import pytest
from app.core.application.exceptions import UnauthorizedError
from app.features.inspection.application import (
    IInspectionStore,
    ITelemetryPublisher,
    InspectRequestCommand,
    InspectRequestUseCase,
    RateLimitCheckResult,
    TelemetryEvent,
)
from app.features.inspection.domain import InspectDecision, InspectionRule


class _FakeStore(IInspectionStore):
    def __init__(
        self,
        *,
        project_id: str | None = "proj-1",
        blacklisted: bool = False,
        rules: list[InspectionRule] | None = None,
        rl_result: RateLimitCheckResult | None = None,
    ) -> None:
        self._project_id = project_id
        self._blacklisted = blacklisted
        self._rules = rules or []
        self._rl_result = rl_result or RateLimitCheckResult(True, 4, 0)

    async def resolve_project_id(self, api_key: str) -> str | None:
        return self._project_id

    async def is_blacklisted(self, project_id: str, client_ip: str) -> bool:
        return self._blacklisted

    async def get_rules(self, project_id: str) -> list[InspectionRule]:
        return self._rules

    async def check_rate_limit(
        self, rule_id: str, client_ip: str, limit: int, window_seconds: int
    ) -> RateLimitCheckResult:
        return self._rl_result


class _FakePublisher(ITelemetryPublisher):
    def __init__(self, *, fail: bool = False) -> None:
        self.events: list[TelemetryEvent] = []
        self._fail = fail

    async def publish(self, event: TelemetryEvent) -> None:
        if self._fail:
            raise RuntimeError("RabbitMQ unavailable")
        self.events.append(event)


async def test_inspect_rejects_invalid_api_key() -> None:
    uc = InspectRequestUseCase(_FakeStore(project_id=None), _FakePublisher())
    with pytest.raises(UnauthorizedError):
        await uc.execute(InspectRequestCommand("bad", "1.2.3.4", "/", "GET"))


async def test_inspect_blocks_blacklisted_ip_and_publishes_event() -> None:
    pub = _FakePublisher()
    uc = InspectRequestUseCase(_FakeStore(blacklisted=True), pub)
    res = await uc.execute(InspectRequestCommand("fg_live_x", "1.2.3.4", "/api", "GET"))
    assert res.decision == InspectDecision.BLOCK
    assert res.reason == "blacklist"
    assert len(pub.events) == 1
    assert pub.events[0].decision == InspectDecision.BLOCK


async def test_inspect_rate_limit_and_publisher_resilience() -> None:
    rule = InspectionRule("r1", "/login", "post", "rate_limit", 5, 60, 0)
    store = _FakeStore(
        rules=[rule],
        rl_result=RateLimitCheckResult(allowed=False, remaining=0, retry_after_seconds=12),
    )
    pub = _FakePublisher(fail=True)
    uc = InspectRequestUseCase(store, pub)

    res = await uc.execute(InspectRequestCommand("fg_live_x", "1.2.3.4", "/login", "POST"))
    assert res.decision == InspectDecision.RATE_LIMIT
    assert res.retry_after_seconds == 12
    assert res.remaining == 0
