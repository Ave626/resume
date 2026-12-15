from datetime import UTC, datetime
from uuid import uuid4
import pytest
from app.core.domain.exceptions import InvalidValueObjectError
from app.core.domain.value_objects import ProjectId, RuleId
from app.features.rule.domain import HttpMethod, Rule, RuleAction


def _make_rule(
    *,
    path_pattern: str = "/api/v1/login",
    method: HttpMethod = HttpMethod.POST,
    action: RuleAction = RuleAction.RATE_LIMIT,
    limit: int | None = 5,
    window_seconds: int | None = 60,
    priority: int = 0,
    is_active: bool = True,
) -> Rule:
    now = datetime.now(tz=UTC)
    return Rule(
        id=RuleId(uuid4()),
        project_id=ProjectId(uuid4()),
        path_pattern=path_pattern,
        method=method,
        action=action,
        limit=limit,
        window_seconds=window_seconds,
        priority=priority,
        is_active=is_active,
        created_at=now,
        updated_at=now,
    )


def test_rule_exact_and_prefix_matching() -> None:
    exact = _make_rule(path_pattern="/api/v1/login", method=HttpMethod.POST)
    assert exact.matches("/api/v1/login", "POST") is True
    assert exact.matches("/api/v1/login", "GET") is False
    assert exact.matches("/api/v1/login/extra", "POST") is False

    prefix = _make_rule(
        path_pattern="/api/v1/*",
        method=HttpMethod.ANY,
        action=RuleAction.BLOCK,
        limit=None,
        window_seconds=None,
    )
    assert prefix.matches("/api/v1", "GET") is True
    assert prefix.matches("/api/v1/users/42", "DELETE") is True
    assert prefix.matches("/api/v2/users", "GET") is False


def test_inactive_rule_never_matches() -> None:
    rule = _make_rule(is_active=False)
    assert rule.matches("/api/v1/login", "POST") is False


@pytest.mark.parametrize("bad_path", ["", "api/login", "/api /login", "/" + "x" * 255])
def test_rule_rejects_invalid_path_pattern(bad_path: str) -> None:
    with pytest.raises(InvalidValueObjectError):
        _make_rule(path_pattern=bad_path)


def test_rule_validates_action_and_limit_consistency() -> None:
    with pytest.raises(InvalidValueObjectError):
        _make_rule(action=RuleAction.RATE_LIMIT, limit=None, window_seconds=60)

    with pytest.raises(InvalidValueObjectError):
        _make_rule(action=RuleAction.RATE_LIMIT, limit=0, window_seconds=60)

    with pytest.raises(InvalidValueObjectError):
        _make_rule(action=RuleAction.BLOCK, limit=10, window_seconds=60)

    with pytest.raises(InvalidValueObjectError):
        _make_rule(priority=-1)
