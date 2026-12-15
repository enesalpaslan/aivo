"""`POST /api/posts/{id}/approve|reject` (FR-19; T13.1) — test modunda uçtan uca."""

# ruff: noqa: F811
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from tests.api.test_run_next_api import _seed
from tests.api.test_test_mode import tm_client  # noqa: F401
from tests.factories import auth_header

pytestmark = pytest.mark.req("FR-19")

# D-009: saat sabitlenir (İstanbul 09:00). Gerçek saatle başlayan FakeClock, 18:00 slotunun
# onay penceresi (slot − 60 dk) kapandıktan sonra (17:00–18:00) testleri düşürüyordu.
START = datetime(2026, 6, 1, 6, 0, tzinfo=UTC)


def _pending_post(c: TestClient) -> tuple[int, int, dict[str, str]]:
    c.app.state.clock.set(START)  # type: ignore[attr-defined]
    series_id, h = _seed(c)
    c.post(f"/api/test/series/{series_id}/run-next", headers=h)
    c.app.state.jobs.drain()  # type: ignore[attr-defined]
    [run] = c.get(f"/api/series/{series_id}/runs", headers=h).json()
    return series_id, run["post_id"], h


def test_approve_then_second_call_state_invalid(tm_client: TestClient) -> None:
    _, post_id, h = _pending_post(tm_client)
    resp = tm_client.post(f"/api/posts/{post_id}/approve", headers=h)
    assert (resp.status_code, resp.json()["status"]) == (200, "SCHEDULED")
    resp = tm_client.post(f"/api/posts/{post_id}/reject", headers=h)
    assert (resp.status_code, resp.json()["error"]["code"]) == (409, "POST_STATE_INVALID")


def test_reject_removes_topic(tm_client: TestClient) -> None:
    series_id, post_id, h = _pending_post(tm_client)
    resp = tm_client.post(f"/api/posts/{post_id}/reject", headers=h)
    assert (resp.status_code, resp.json()["status"]) == (200, "REJECTED")
    assert tm_client.get(f"/api/series/{series_id}/topics", headers=h).json() == []


def test_window_closed_after_clock_advance(tm_client: TestClient) -> None:
    _, post_id, h = _pending_post(tm_client)
    post = tm_client.get(f"/api/posts/{post_id}", headers=h).json()
    now = tm_client.app.state.clock.now()  # type: ignore[attr-defined]
    minutes = int((datetime.fromisoformat(post["scheduled_at"]) - now).total_seconds() // 60) - 59
    tm_client.app.state.clock.advance(timedelta(minutes=minutes))  # type: ignore[attr-defined]
    h = auth_header(tm_client, "elif@kahveci.test")  # oturum saatle doldu
    resp = tm_client.post(f"/api/posts/{post_id}/approve", headers=h)
    assert (resp.status_code, resp.json()["error"]["code"]) == (409, "APPROVAL_WINDOW_CLOSED")


@pytest.mark.req("BR-17")
def test_clock_advance_expires_and_requeues(tm_client: TestClient) -> None:
    """Saat ileri alınınca tick çalışır (C-07b): EXPIRED + konu kuyruğun başına."""
    from tests.api.test_test_mode import _admin

    series_id, post_id, h = _pending_post(tm_client)
    post = tm_client.get(f"/api/posts/{post_id}", headers=h).json()
    now = tm_client.app.state.clock.now()  # type: ignore[attr-defined]
    minutes = int((datetime.fromisoformat(post["scheduled_at"]) - now).total_seconds() // 60) - 59
    tm_client.post("/api/test/clock/advance", json={"minutes": minutes}, headers=_admin(tm_client))
    h = auth_header(tm_client, "elif@kahveci.test")
    assert tm_client.get(f"/api/posts/{post_id}", headers=h).json()["status"] == "EXPIRED"
    [topic] = tm_client.get(f"/api/series/{series_id}/topics", headers=h).json()
    assert topic["status"] == "QUEUED"


def test_approval_deadline_and_seconds_left(tm_client: TestClient) -> None:
    """T13.3: kalan süre sunucu (test) saatiyle; yalnızca PENDING_APPROVAL'da."""
    series_id, post_id, h = _pending_post(tm_client)
    post = tm_client.get(f"/api/posts/{post_id}", headers=h).json()
    deadline = datetime.fromisoformat(post["scheduled_at"]) - timedelta(minutes=60)
    assert datetime.fromisoformat(post["approval_deadline"]) == deadline
    now = tm_client.app.state.clock.now()  # type: ignore[attr-defined]
    assert post["approval_seconds_left"] == int((deadline - now).total_seconds())
    [item] = tm_client.get(f"/api/posts?series_id={series_id}", headers=h).json()["items"]
    assert item["approval_seconds_left"] == post["approval_seconds_left"]
    approved = tm_client.post(f"/api/posts/{post_id}/approve", headers=h).json()
    assert (approved["approval_deadline"], approved["approval_seconds_left"]) == (None, None)
