"""T9.2 — POST /api/posts (FR-10) uç noktası: yanıt biçimi, gövde doğrulama, sahiplik."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.clock import FakeClock, get_clock
from app.enums import Language, Platform, ProjectStatus, VisualStyle, Voice
from app.models.brand_profile import BrandProfile
from app.models.project import VideoProject
from app.models.social_account import SocialAccount
from tests.factories import add_user, auth_header

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-10")


@pytest.fixture
def setup(client: TestClient) -> dict[str, Any]:
    clock = FakeClock(T0)
    client.app.dependency_overrides[get_clock] = lambda: clock  # type: ignore[attr-defined]
    uid = add_user(client, "elif@kahveci.test")
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        s.add(
            BrandProfile(
                user_id=uid,
                business_name="Moda Kahve",
                sector="FOOD_BEVERAGE",
                audience="Kadıköy kahve severler",
                tone="FRIENDLY",
                cta=None,
                banned_words=["ucuz"],
                created_at=T0,
                updated_at=T0,
            )
        )
        project = VideoProject(
            user_id=uid,
            topic="Filtre kahve nasıl demlenir?",
            target_platforms=[Platform.YOUTUBE_SHORTS],
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            status=ProjectStatus.RENDERED,
            video_path="videos/x.mp4",
            video_duration=45.0,
            created_at=T0,
            updated_at=T0,
        )
        account = SocialAccount(
            user_id=uid,
            platform=Platform.YOUTUBE_SHORTS,
            platform_account_id="yt-modakahve",
            handle="@modakahve",
            token_encrypted="v1:x",
            token_expires_at=T0 + timedelta(days=60),
            created_at=T0,
        )
        s.add_all([project, account])
        s.commit()
        return {
            "h": auth_header(client, "elif@kahveci.test"),
            "project_id": project.id,
            "account_id": account.id,
        }


def _body(setup: dict[str, Any], **over: Any) -> dict[str, Any]:
    body = {
        "project_id": setup["project_id"],
        "social_account_id": setup["account_id"],
        "scheduled_at": "2027-01-11T12:00:00+03:00",
        "caption": {"text": "Kış menümüz", "hashtags": ["#kahve"]},
    }
    body.update(over)
    return body


def test_create_post_201(client: TestClient, setup: dict[str, Any]) -> None:
    resp = client.post("/api/posts", json=_body(setup), headers=setup["h"])
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data == {
        "id": data["id"],
        "project_id": setup["project_id"],
        "social_account_id": setup["account_id"],
        "platform": "YOUTUBE_SHORTS",
        "account_handle": "@modakahve",
        "scheduled_at": "2027-01-11T09:00:00Z",
        "caption_text": "Kış menümüz #kahve",
        "status": "SCHEDULED",
        "attempt_count": 0,
        "next_attempt_at": None,
        "platform_post_id": None,
        "platform_url": None,
        "platform_visibility": None,
        "approval_deadline": None,
        "approval_seconds_left": None,
        "created_at": "2027-01-10T09:00:00Z",
    }


def test_caption_optional(client: TestClient, setup: dict[str, Any]) -> None:
    body = _body(setup)
    del body["caption"]
    resp = client.post("/api/posts", json=body, headers=setup["h"])
    assert resp.status_code == 400
    assert resp.json()["error"] == {
        "code": "CAPTION_INVALID",
        "message": "Açıklama veya hashtag'ler platform kurallarına uymuyor.",
        "fields": {"caption.text": "CAPTION_INVALID"},
    }


@pytest.mark.req("BR-13")
def test_banned_word(client: TestClient, setup: dict[str, Any]) -> None:
    body = _body(setup, caption={"text": "En ucuz kahve", "hashtags": []})
    resp = client.post("/api/posts", json=body, headers=setup["h"])
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {"caption.text": "BRAND_WORD_VIOLATION"}


@pytest.mark.parametrize(
    "over",
    [
        {"scheduled_at": "2027-01-11T12:00:30+03:00"},
        {"scheduled_at": "2027-01-11T12:00:00"},
        {"scheduled_at": "yarın"},
        {"project_id": "x"},
        {"caption": {"text": "a", "hashtags": "#a"}},
    ],
)
def test_invalid_body(client: TestClient, setup: dict[str, Any], over: dict[str, Any]) -> None:
    resp = client.post("/api/posts", json=_body(setup, **over), headers=setup["h"])
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("field", ["project_id", "social_account_id"])
def test_unknown_ids_404(client: TestClient, setup: dict[str, Any], field: str) -> None:
    resp = client.post("/api/posts", json=_body(setup, **{field: 999}), headers=setup["h"])
    assert resp.status_code == 404


@pytest.mark.req("FR-11")
def test_cancel_and_reschedule_endpoints(client: TestClient, setup: dict[str, Any]) -> None:
    pid = client.post("/api/posts", json=_body(setup), headers=setup["h"]).json()["id"]
    moved = client.patch(
        f"/api/posts/{pid}", json={"scheduled_at": "2027-01-11T21:00:00+03:00"}, headers=setup["h"]
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["scheduled_at"] == "2027-01-11T18:00:00Z"
    assert moved.json()["status"] == "SCHEDULED"
    bad = client.patch(f"/api/posts/{pid}", json={"scheduled_at": "x"}, headers=setup["h"])
    assert bad.status_code == 400
    cancelled = client.post(f"/api/posts/{pid}/cancel", headers=setup["h"])
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    again = client.post(f"/api/posts/{pid}/cancel", headers=setup["h"])
    assert (again.status_code, again.json()["error"]["code"]) == (409, "POST_STATE_INVALID")
    missing = client.post("/api/posts/999/cancel", headers=setup["h"])
    assert missing.status_code == 404


@pytest.mark.req("FR-13")
def test_list_endpoint(client: TestClient, setup: dict[str, Any]) -> None:
    client.post("/api/posts", json=_body(setup), headers=setup["h"])
    resp = client.get(
        "/api/posts?status=SCHEDULED&platform=YOUTUBE_SHORTS"
        "&scheduled_from=2027-01-11&scheduled_to=2027-01-11&page=1",
        headers=setup["h"],
    )
    assert resp.status_code == 200
    data = resp.json()
    assert (data["page"], data["page_size"], data["total"]) == (1, 20, 1)
    assert data["items"][0]["caption_text"] == "Kış menümüz #kahve"
    assert client.get("/api/posts?status=CANCELLED", headers=setup["h"]).json()["total"] == 0


@pytest.mark.req("FR-13")
@pytest.mark.parametrize(
    "query",
    [
        "status=X",
        "platform=X",
        "scheduled_from=2027-13-01",
        "page=0",
        "scheduled_from=2027-01-12&scheduled_to=2027-01-11",
    ],
)
def test_list_invalid_query(client: TestClient, setup: dict[str, Any], query: str) -> None:
    resp = client.get(f"/api/posts?{query}", headers=setup["h"])
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.req("FR-04")
def test_removing_account_cancels_its_posts(client: TestClient, setup: dict[str, Any]) -> None:
    pid = client.post("/api/posts", json=_body(setup), headers=setup["h"]).json()["id"]
    resp = client.delete(f"/api/social-accounts/{setup['account_id']}", headers=setup["h"])
    assert resp.status_code == 204
    item = client.get("/api/posts", headers=setup["h"]).json()["items"][0]
    assert (item["id"], item["status"], item["social_account_id"]) == (pid, "CANCELLED", None)
    assert item["account_handle"] == "@modakahve"


@pytest.mark.req("FR-12")
def test_post_detail_with_attempts(client: TestClient, setup: dict[str, Any]) -> None:
    from app.enums import AttemptResult
    from app.models.post import PublishAttempt

    pid = client.post("/api/posts", json=_body(setup), headers=setup["h"]).json()["id"]
    detail = client.get(f"/api/posts/{pid}", headers=setup["h"])
    assert detail.status_code == 200
    assert detail.json()["attempts"] == []
    factory = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        s.add_all(
            [
                PublishAttempt(post_id=pid, attempt_no=2, started_at=T0 + timedelta(minutes=1)),
                PublishAttempt(
                    post_id=pid,
                    attempt_no=1,
                    started_at=T0,
                    result=AttemptResult.TRANSIENT_ERROR,
                    error_code="PLATFORM_5XX",
                ),
            ]
        )
        s.commit()
    data = client.get(f"/api/posts/{pid}", headers=setup["h"]).json()
    assert data["caption_text"] == "Kış menümüz #kahve"
    assert data["attempts"] == [
        {
            "attempt_no": 1,
            "started_at": "2027-01-10T09:00:00Z",
            "result": "TRANSIENT_ERROR",
            "error_code": "PLATFORM_5XX",
        },
        {"attempt_no": 2, "started_at": "2027-01-10T09:01:00Z", "result": None, "error_code": None},
    ]
    assert client.get("/api/posts/999", headers=setup["h"]).status_code == 404
