"""T5.2 — POST /api/projects (FR-05, BR-01, BR-02, BR-18, FR-15b)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models.project import VideoProject
from tests.api.test_brand_profile import MODA
from tests.factories import add_user, auth_header

URL = "/api/projects"
BODY: dict[str, Any] = {
    "topic": "  Kış için sıcak çikolata tarifimiz  ",
    "target_platforms": ["YOUTUBE_SHORTS", "TIKTOK"],
    "language": "TR",
    "voice": "TR_FEMALE",
    "visual_style": "MINIMAL",
    "target_duration": 60,
}


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    add_user(client, "elif@kahveci.test")
    return auth_header(client, "elif@kahveci.test")


@pytest.fixture
def with_profile(client: TestClient, elif_: dict[str, str]) -> dict[str, str]:
    assert client.put("/api/brand-profile", json=MODA, headers=elif_).status_code == 200
    return elif_


def _count(client: TestClient) -> int:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        return s.scalar(select(func.count()).select_from(VideoProject)) or 0


@pytest.mark.req("FR-05", "BR-01")
def test_valid_request_creates_draft(client: TestClient, with_profile: dict[str, str]) -> None:
    resp = client.post(URL, json=BODY, headers=with_profile)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "DRAFT"
    assert body["topic"] == "Kış için sıcak çikolata tarifimiz"
    assert body["target_platforms"] == ["YOUTUBE_SHORTS", "TIKTOK"]
    assert (body["language"], body["voice"], body["visual_style"]) == ("TR", "TR_FEMALE", "MINIMAL")
    assert body["target_duration"] == 60
    assert body["script_title"] is None
    assert body["scenes"] == []
    assert _count(client) == 1


@pytest.mark.req("FR-15", "FR-05")
def test_without_brand_profile_409(client: TestClient, elif_: dict[str, str]) -> None:
    resp = client.post(URL, json=BODY, headers=elif_)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "BRAND_PROFILE_REQUIRED"
    assert _count(client) == 0


@pytest.mark.req("FR-05", "BR-02", "BR-18")
@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"topic": "kısa konu"}, "topic"),
        ({"target_platforms": []}, "target_platforms"),
        ({"target_platforms": ["TIKTOK", "TIKTOK"]}, "target_platforms"),
        ({"target_duration": 61}, "target_duration"),
        ({"target_duration": "30"}, "target_duration"),
        ({"target_duration": 30.5}, "target_duration"),
        ({"voice": "EN_MALE"}, "voice"),
    ],
)
def test_invalid_request_creates_nothing(
    client: TestClient, with_profile: dict[str, str], override: dict[str, Any], field: str
) -> None:
    resp = client.post(URL, json={**BODY, **override}, headers=with_profile)
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert set(err["fields"]) == {field}
    assert _count(client) == 0


@pytest.mark.req("FR-05")
def test_non_object_body_is_validation_error(
    client: TestClient, with_profile: dict[str, str]
) -> None:
    resp = client.post(URL, json=[1, 2], headers=with_profile)
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
