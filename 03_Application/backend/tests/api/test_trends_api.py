"""Trend raporu uçları (FR-23, BR-21, NFR-04; T24.4): başlat → arka planda tamamla → detay."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.clock import FakeClock, get_clock
from tests.api.test_brand_profile import MODA
from tests.factories import add_user, auth_header

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-23", "BR-21")


@pytest.fixture
def clock(client: TestClient) -> FakeClock:
    c = FakeClock(T0)
    client.app.dependency_overrides[get_clock] = lambda: c  # type: ignore[attr-defined]
    client.app.state.adapters.clock = c  # type: ignore[attr-defined]
    client.app.state.jobs._clock = c  # type: ignore[attr-defined]
    return c


def test_report_runs_in_background_and_shows_sources_and_ideas(
    client: TestClient, clock: FakeClock
) -> None:
    add_user(client, "a@x.test")
    h = auth_header(client, "a@x.test")
    no_profile = client.post("/api/trends", headers=h).json()
    assert no_profile["error"]["code"] == "BRAND_PROFILE_REQUIRED"
    assert client.put("/api/brand-profile", json=MODA, headers=h).status_code == 200
    started = client.post("/api/trends", headers=h)
    assert started.status_code == 201 and started.json()["status"] == "QUEUED"
    again = client.post("/api/trends", headers=h)
    assert (again.status_code, again.json()["error"]["code"]) == (409, "TREND_REPORT_RUNNING")
    client.app.state.jobs.drain()  # type: ignore[attr-defined]
    rid = started.json()["id"]
    detail = client.get(f"/api/trends/{rid}", headers=h).json()
    assert detail["status"] == "COMPLETED" and len(detail["queries"]) >= 3
    assert 3 <= len(detail["videos"]) <= 10 and detail["videos"][0]["analysis"]["why"]
    assert 1 <= len(detail["ideas"]) <= 8
    video_ids = {v["id"] for v in detail["videos"]}
    assert all(set(i["source_video_ids"]) <= video_ids for i in detail["ideas"])
    assert [r["id"] for r in client.get("/api/trends", headers=h).json()] == [rid]


def test_other_users_report_is_404(client: TestClient, clock: FakeClock) -> None:
    add_user(client, "a@x.test")
    add_user(client, "b@x.test")
    a, b = auth_header(client, "a@x.test"), auth_header(client, "b@x.test")
    client.put("/api/brand-profile", json=MODA, headers=a)
    rid = client.post("/api/trends", headers=a).json()["id"]
    assert client.get(f"/api/trends/{rid}", headers=b).status_code == 404
    assert client.get("/api/trends", headers=b).json() == []


def test_system_info_reports_trends_available(client: TestClient) -> None:
    assert client.get("/api/system/info").json()["trends"] is True  # DENEME modunda mock
