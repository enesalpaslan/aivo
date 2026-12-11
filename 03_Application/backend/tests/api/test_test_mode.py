"""T10.1 — test modu saati (C-07b): kapalıyken /api/test/* 404, açıkken ADMIN saati ileri alır
ve zamanlayıcı hemen tetiklenir."""

from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.db import Base
from app.enums import Role
from app.main import create_app
from tests.conftest import make_settings
from tests.factories import add_user, auth_header

pytestmark = pytest.mark.req("C-07")
ROUTES = [("GET", "/api/test/clock"), ("POST", "/api/test/clock/advance")]


@pytest.fixture
def tm_client(tmp_path: Path) -> Iterator[TestClient]:
    application = create_app(make_settings(tmp_path, test_mode=True))
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as c:
        yield c


def _admin(c: TestClient) -> dict[str, str]:
    add_user(c, "admin@aivo.test", role=Role.ADMIN)
    return auth_header(c, "admin@aivo.test")


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(("method", "path"), ROUTES)
def test_off_by_default_everything_404(client: TestClient, method: str, path: str) -> None:
    """Varsayılan kapalı; yönetici oturumuyla bile 404 (varlık sızmaz)."""
    assert client.app.state.settings.test_mode is False  # type: ignore[attr-defined]
    assert not isinstance(client.app.state.clock, FakeClock)  # type: ignore[attr-defined]
    resp = client.request(method, path, json={"minutes": 5}, headers=_admin(client))
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_admin_reads_and_advances_clock(tm_client: TestClient) -> None:
    h = _admin(tm_client)
    clock: FakeClock = tm_client.app.state.clock  # type: ignore[attr-defined]
    before = clock.now()
    got = tm_client.get("/api/test/clock", headers=h).json()
    assert datetime.fromisoformat(got["now"]) == before
    resp = tm_client.post("/api/test/clock/advance", json={"minutes": 90}, headers=h)
    assert resp.status_code == 200
    assert clock.now() == before + timedelta(minutes=90)
    assert datetime.fromisoformat(resp.json()["now"]) == clock.now()


def test_advance_triggers_scheduler_tick(tm_client: TestClient) -> None:
    seen: list[datetime] = []

    def task(session: Session, now: datetime) -> None:
        seen.append(now)

    tm_client.app.state.jobs.add_tick_task("t10_1_probe", task)  # type: ignore[attr-defined]
    h = _admin(tm_client)
    resp = tm_client.post("/api/test/clock/advance", json={"minutes": 15}, headers=h)
    assert resp.status_code == 200
    assert seen == [datetime.fromisoformat(resp.json()["now"])]


@pytest.mark.req("NFR-04", "FR-03")
@pytest.mark.parametrize(("method", "path"), ROUTES)
def test_business_forbidden_and_anonymous_401(
    tm_client: TestClient, method: str, path: str
) -> None:
    assert tm_client.request(method, path, json={"minutes": 5}).status_code == 401
    add_user(tm_client, "elif@kahveci.test")
    h = auth_header(tm_client, "elif@kahveci.test")
    resp = tm_client.request(method, path, json={"minutes": 5}, headers=h)
    assert (resp.status_code, resp.json()["error"]["code"]) == (403, "FORBIDDEN")


@pytest.mark.parametrize(
    ("minutes", "ok"),
    [(0, False), (1, True), (86_400, True), (86_401, False), (-5, False), ("x", False)],
)
def test_advance_bounds(tm_client: TestClient, minutes: object, ok: bool) -> None:
    """K-42: 1 dk … 60 gün; saat geri alınamaz."""
    h = _admin(tm_client)
    resp = tm_client.post("/api/test/clock/advance", json={"minutes": minutes}, headers=h)
    if ok:
        assert resp.status_code == 200
    else:
        assert (resp.status_code, resp.json()["error"]["code"]) == (400, "VALIDATION_ERROR")


def test_sessions_follow_test_clock(tm_client: TestClient) -> None:
    """Uygulama saati her yerde aynı: 60 dk'yı geçen ilerleme oturumu da sonlandırır (FR-02)."""
    h = _admin(tm_client)
    tm_client.post("/api/test/clock/advance", json={"minutes": 61}, headers=h)
    assert tm_client.get("/api/test/clock", headers=h).status_code == 401
