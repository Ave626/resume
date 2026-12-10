from dataclasses import dataclass
from enum import StrEnum


class InspectDecision(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    RATE_LIMIT = "rate_limit"


@dataclass(slots=True, frozen=True)
class InspectionResult:
    decision: InspectDecision
    rule_id: str | None = None
    remaining: int | None = None
    retry_after_seconds: int | None = None
    reason: str | None = None


@dataclass(slots=True, frozen=True)
class InspectionRule:
    id: str
    path_pattern: str
    method: str
    action: str
    limit: int | None
    window_seconds: int | None
    priority: int

    def matches(self, path: str, method: str) -> bool:
        return self._matches_normalized(path.split("?", 1)[0], method.lower())

    def _matches_normalized(self, clean_path: str, norm_method: str) -> bool:
        if self.method != "any" and self.method != norm_method:
            return False
        if self.path_pattern.endswith("/*"):
            prefix = self.path_pattern[:-1]
            return clean_path == self.path_pattern[:-2] or clean_path.startswith(prefix)
        return clean_path == self.path_pattern


def find_matching_rule(
    rules: list[InspectionRule], path: str, method: str
) -> InspectionRule | None:
    """Return the first rule matching the request path and HTTP method."""
    clean_path = path.split("?", 1)[0]
    norm_method = method.lower()
    for rule in rules:
        if rule._matches_normalized(clean_path, norm_method):
            return rule
    return None