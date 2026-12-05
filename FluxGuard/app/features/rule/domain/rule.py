from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from app.core.domain.base import Entity
from app.core.domain.exceptions import InvalidValueObjectError
from app.core.domain.value_objects import ProjectId, RuleId


class HttpMethod(StrEnum):
    GET = "get"
    PUT = "put"
    PATCH = "patch"
    POST = "post"
    DELETE = "delete"
    ANY = "any"


class RuleAction(StrEnum):
    RATE_LIMIT = "rate_limit"
    BLOCK = "block"
    ALLOW = "allow"


@dataclass(slots=True, kw_only=True)
class Rule(Entity[RuleId]):
    id: RuleId
    project_id: ProjectId
    path_pattern: str
    method: HttpMethod
    action: RuleAction
    limit: int | None = None
    window_seconds: int | None = None
    priority: int = 0
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        pattern = self.path_pattern.strip()
        if not pattern or not pattern.startswith("/") or " " in pattern:
            raise InvalidValueObjectError(
                "path_pattern must be non-empty, start with '/', and contain no spaces"
            )
        if len(pattern) > 255:
            raise InvalidValueObjectError("path_pattern length must be <= 255")
        self.path_pattern = pattern

        if self.priority < 0:
            raise InvalidValueObjectError("priority must be >= 0")

        if self.action == RuleAction.RATE_LIMIT:
            if (
                self.limit is None
                or self.limit <= 0
                or self.window_seconds is None
                or self.window_seconds <= 0
            ):
                raise InvalidValueObjectError(
                    "RATE_LIMIT rule requires limit > 0 and window_seconds > 0"
                )
        elif self.limit is not None or self.window_seconds is not None:
            raise InvalidValueObjectError(
                "limit and window_seconds must be None for BLOCK/ALLOW rules"
            )

    def matches(self, path: str, method: str) -> bool:
        if not self.is_active:
            return False
        if self.method != HttpMethod.ANY and self.method.value != method.lower():
            return False
        if self.path_pattern.endswith("/*"):
            prefix = self.path_pattern[:-1]
            return path == self.path_pattern[:-2] or path.startswith(prefix)
        return path == self.path_pattern

    def update(
        self,
        *,
        path_pattern: str,
        method: HttpMethod,
        action: RuleAction,
        limit: int | None = None,
        window_seconds: int | None = None,
        priority: int = 0,
    ) -> None:
        self.path_pattern = path_pattern
        self.method = method
        self.action = action
        self.limit = limit
        self.window_seconds = window_seconds
        self.priority = priority
        self.updated_at = datetime.now(tz=UTC)
        self._validate()

    def activate(self) -> None:
        self.is_active = True
        self.updated_at = datetime.now(tz=UTC)

    def deactivate(self) -> None:
        self.is_active = False
        self.updated_at = datetime.now(tz=UTC)
