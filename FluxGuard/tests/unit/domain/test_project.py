from datetime import UTC, datetime
from uuid import uuid4
import pytest
from app.core.domain.exceptions import InvalidValueObjectError
from app.core.domain.value_objects import ProjectId, UserId
from app.features.projects.domain import Project


def _make_project(name: str = "My API", api_key: str = "fg_live_abc123") -> Project:
    now = datetime.now(tz=UTC)
    return Project(
        id=ProjectId(uuid4()),
        user_id=UserId(uuid4()),
        name=name,
        api_key=api_key,
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def test_project_valid_creation_and_mutations() -> None:
    project = _make_project()
    old_updated = project.updated_at

    project.update("Renamed API")
    assert project.name == "Renamed API"
    assert project.updated_at >= old_updated

    project.rotate_api_key("fg_live_newkey456")
    assert project.api_key == "fg_live_newkey456"

    project.deactive()
    assert project.is_active is False
    project.activate()
    assert project.is_active is True


@pytest.mark.parametrize("bad_name", ["", "   ", "a" * 101])
def test_project_rejects_invalid_name(bad_name: str) -> None:
    with pytest.raises(InvalidValueObjectError):
        _make_project(name=bad_name)


@pytest.mark.parametrize("bad_key", ["", "sk_test_123", "fg_test_123"])
def test_project_rejects_invalid_api_key(bad_key: str) -> None:
    with pytest.raises(InvalidValueObjectError):
        _make_project(api_key=bad_key)
