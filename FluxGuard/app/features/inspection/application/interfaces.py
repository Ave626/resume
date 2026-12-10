from abc import ABC, abstractmethod
from app.features.inspection.application.dto import (
    RateLimitCheckResult,
    TelemetryEvent,
)
from app.features.inspection.domain.decision import InspectionRule


class IInspectionStore(ABC):
    @abstractmethod
    async def resolve_project_id(self, api_key: str) -> str | None:
        raise NotImplementedError

    @abstractmethod
    async def is_blacklisted(self, project_id: str, client_ip: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def get_rules(self, project_id: str) -> list[InspectionRule]:
        raise NotImplementedError

    @abstractmethod
    async def check_rate_limit(
        self,
        rule_id: str,
        client_ip: str,
        limit: int,
        window_seconds: int,
    ) -> RateLimitCheckResult:
        raise NotImplementedError


class ITelemetryPublisher(ABC):
    @abstractmethod
    async def publish(self, event: TelemetryEvent) -> None:
        raise NotImplementedError
