"""`POST /api/test/series/{id}/run-next` (C-07a; T12.5)."""

# ruff: noqa: F811
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.enums import Role, SeriesStatus
from app.models.series import Series
from tests.api.test_series_production_e2e import seed_active_series
from tests.api.test_test_mode import tm_client  # noqa: F401
from tests.factories import add_user, auth_header

pytestmark = pytest.mark.req("C-07")


def _seed(c: TestClient, email: str = "elif@kahveci.test") -> tuple[int, dict[str, str]]:
    uid = add_user(c, email)
    now = c.app.state.clock.now()  # type: ignore[attr-defined]
    return seed_active_series(c.app, uid, now, "18:00"), auth_header(c, email)


@pytest.mark.req("NFR-04")
def test_off_by_default_404(client: TestClient) -> None:
    add_user(client, "elif@kahveci.test")
    h = auth_header(client, "elif@kahveci.test")
    resp = client.post("/api/test/series/1/run-next", headers=h)
    assert (resp.status_code, resp.json()["error"]["code"]) == (404, "NOT_FOUND")


def test_owner_starts_run_and_job_produces(tm_client: TestClient) -> None:
    series_id, h = _seed(tm_client)
    resp = tm_client.post(f"/api/test/series/{series_id}/run-next", headers=h)
    assert resp.status_code == 201
    body = resp.json()
    assert (body["status"], body["reason"]) == ("RUNNING", None)
    assert datetime.fromisoformat(body["slot_at"]) > tm_client.app.state.clock.now()  # type: ignore[attr-defined]
    assert tm_client.app.state.jobs.drain() >= 2  # type: ignore[attr-defined]  # üretim + render
    resp = tm_client.get(f"/api/posts?series_id={series_id}", headers=h)
    assert [p["status"] for p in resp.json()["items"]] == ["PENDING_APPROVAL"]


@pytest.mark.req("NFR-04", "FR-03")
def test_access(tm_client: TestClient) -> None:
    series_id, _ = _seed(tm_client)
    path = f"/api/test/series/{series_id}/run-next"
    assert tm_client.post(path).status_code == 401
    add_user(tm_client, "admin@aivo.test", role=Role.ADMIN)
    resp = tm_client.post(path, headers=auth_header(tm_client, "admin@aivo.test"))
    assert resp.status_code == 403
    add_user(tm_client, "baska@isletme.test")
    resp = tm_client.post(path, headers=auth_header(tm_client, "baska@isletme.test"))
    assert (resp.status_code, resp.json()["error"]["code"]) == (404, "NOT_FOUND")


def test_paused_series_409(tm_client: TestClient) -> None:
    series_id, h = _seed(tm_client)
    with tm_client.app.state.session_factory() as s:  # type: ignore[attr-defined]
        s.get_one(Series, series_id).status = SeriesStatus.PAUSED
        s.commit()
    resp = tm_client.post(f"/api/test/series/{series_id}/run-next", headers=h)
    assert (resp.status_code, resp.json()["error"]["code"]) == (409, "SERIES_STATE_INVALID")


@pytest.mark.req("FR-18")
def test_runs_history_api(tm_client: TestClient) -> None:
    series_id, h = _seed(tm_client)
    assert tm_client.get(f"/api/series/{series_id}/runs", headers=h).json() == []
    tm_client.post(f"/api/test/series/{series_id}/run-next", headers=h)
    tm_client.app.state.jobs.drain()  # type: ignore[attr-defined]
    [run] = tm_client.get(f"/api/series/{series_id}/runs", headers=h).json()
    assert (run["status"], run["post_status"], run["reason"]) == (
        "COMPLETED",
        "PENDING_APPROVAL",
        None,
    )
    assert run["topic_text"] == "V60 ile filtre kahve demleme"
    assert run["project_id"] and run["post_id"]
    add_user(tm_client, "baska@isletme.test")
    other = auth_header(tm_client, "baska@isletme.test")
    resp = tm_client.get(f"/api/series/{series_id}/runs", headers=other)
    assert resp.status_code == 404
