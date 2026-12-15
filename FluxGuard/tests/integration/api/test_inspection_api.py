from httpx import ASGITransport, AsyncClient
from app.features.inspection.application import (
    IInspectionStore,
    ITelemetryPublisher,
    InspectRequestUseCase,
    RateLimitCheckResult,
    TelemetryEvent,
)
from app.features.inspection.domain import InspectionRule
from app.features.inspection.presentation.dependencies import (
    get_inspect_request_use_case,
)
from app.main import app


class _ApiFakeStore(IInspectionStore):
    def __init__(self, *, rate_limit_allowed: bool) -> None:
        self._allowed = rate_limit_allowed

    async def resolve_project_id(self, api_key: str) -> str | None:
        return "proj-1" if api_key == "fg_live_valid" else None

    async def is_blacklisted(self, project_id: str, client_ip: str) -> bool:
        return client_ip == "10.0.0.99"

    async def get_rules(self, project_id: str) -> list[InspectionRule]:
        return [
            InspectionRule("r1", "/login", "post", "rate_limit", 5, 60, 0),
        ]

    async def check_rate_limit(
        self, rule_id: str, client_ip: str, limit: int, window_seconds: int
    ) -> RateLimitCheckResult:
        if self._allowed:
            return RateLimitCheckResult(allowed=True, remaining=4, retry_after_seconds=0)
        return RateLimitCheckResult(allowed=False, remaining=0, retry_after_seconds=12)


class _ApiFakePublisher(ITelemetryPublisher):
    async def publish(self, event: TelemetryEvent) -> None:
        return None


async def test_health_and_inspect_endpoints() -> None:
    try:
        app.dependency_overrides[get_inspect_request_use_case] = lambda: (
            InspectRequestUseCase(_ApiFakeStore(rate_limit_allowed=True), _ApiFakePublisher())
        )
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            health = await client.get("/health")
            assert health.status_code == 200
            assert health.json() == {"status": "ok"}

            ok = await client.get(
                "/api/v1/inspect",
                headers={
                    "X-FluxGuard-Key": "fg_live_valid",
                    "X-Real-IP": "10.0.0.1",
                    "X-Original-URI": "/login",
                    "X-Original-Method": "POST",
                },
            )
            assert ok.status_code == 200
            assert ok.headers["X-FluxGuard-Decision"] == "allow"
            assert ok.headers["X-RateLimit-Remaining"] == "4"

            blocked = await client.get(
                "/api/v1/inspect",
                headers={
                    "X-FluxGuard-Key": "fg_live_valid",
                    "X-Real-IP": "10.0.0.99",
                    "X-Original-URI": "/",
                    "X-Original-Method": "GET",
                },
            )
            assert blocked.status_code == 403
            assert blocked.headers["X-FluxGuard-Decision"] == "block"

        app.dependency_overrides[get_inspect_request_use_case] = lambda: (
            InspectRequestUseCase(_ApiFakeStore(rate_limit_allowed=False), _ApiFakePublisher())
        )
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            limited = await client.get(
                "/api/v1/inspect",
                headers={
                    "X-FluxGuard-Key": "fg_live_valid",
                    "X-Real-IP": "10.0.0.1",
                    "X-Original-URI": "/login",
                    "X-Original-Method": "POST",
                },
            )
            assert limited.status_code == 429
            assert limited.headers["Retry-After"] == "12"
            assert limited.headers["X-RateLimit-Remaining"] == "0"
    finally:
        app.dependency_overrides.clear()
