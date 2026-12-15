from app.features.inspection.domain import (
    InspectDecision,
    InspectionRule,
    find_matching_rule,
)


def test_inspection_rule_strips_query_and_respects_order() -> None:
    specific = InspectionRule(
        id="r1",
        path_pattern="/api/login",
        method="post",
        action="rate_limit",
        limit=5,
        window_seconds=60,
        priority=0,
    )
    wildcard = InspectionRule(
        id="r2",
        path_pattern="/api/*",
        method="any",
        action="block",
        limit=None,
        window_seconds=None,
        priority=10,
    )

    matched = find_matching_rule([specific, wildcard], "/api/login?next=/home", "POST")
    assert matched is not None
    assert matched.id == "r1"

    matched_other = find_matching_rule([specific, wildcard], "/api/users?page=2", "GET")
    assert matched_other is not None
    assert matched_other.id == "r2"

    assert find_matching_rule([specific, wildcard], "/health", "GET") is None
    assert InspectDecision.RATE_LIMIT.value == "rate_limit"
