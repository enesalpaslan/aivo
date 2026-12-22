"""T8.1 — /api/social-accounts uçları (FR-04a–c, NFR-03b/c), sandbox ile uçtan uca."""

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.clock import FakeClock, get_clock
from app.models.social_account import SocialAccount
from tests.factories import add_user, auth_header

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-04")


@pytest.fixture
def clock(client: TestClient) -> FakeClock:
    c = FakeClock(T0)
    client.app.dependency_overrides[get_clock] = lambda: c  # type: ignore[attr-defined]
    client.app.state.adapters.clock = c  # type: ignore[attr-defined]
    return c


def _connect(
    client: TestClient,
    headers: dict[str, str],
    platform: str = "INSTAGRAM_REELS",
    handle: str = "modakahve",
) -> tuple[int, dict]:  # type: ignore[type-arg]
    resp = client.post("/api/social-accounts/connect", json={"platform": platform}, headers=headers)
    assert resp.status_code == 200, resp.text
    url = resp.json()["authorization_url"]
    assert url.startswith("/api/sandbox/oauth/authorize?")
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    decision = client.get(
        "/api/sandbox/oauth/decision",
        params={**q, "decision": "allow", "handle": handle},
        follow_redirects=False,
    )
    back = urlparse(decision.headers["location"])
    assert back.path == "/sosyal-hesaplar/geri-donus"
    params = {k: v[0] for k, v in parse_qs(back.query).items()}
    cb = client.get("/api/social-accounts/callback", params=params, headers=headers)
    return cb.status_code, cb.json()


def _accounts(client: TestClient) -> list[SocialAccount]:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        return list(s.scalars(select(SocialAccount)).all())


def test_connect_and_list_without_token(client: TestClient, clock: FakeClock) -> None:
    """AC-03.1, NFR-03c: hesap ACTIVE listelenir; belirteç hiçbir yanıtta yok."""
    add_user(client, "elif@kahveci.test")
    h = auth_header(client, "elif@kahveci.test")
    status, body = _connect(client, h)
    assert status == 200
    assert body == {
        "id": body["id"],
        "platform": "INSTAGRAM_REELS",
        "handle": "@modakahve",
        "status": "ACTIVE",
        "token_expires_at": "2027-03-11T09:00:00Z",
        "created_at": "2027-01-10T09:00:00Z",
        "visibility_limit": None,  # FR-22e: sandbox kısıt bildirmez
        "auto_renews": False,  # sandbox yenileme kimliği tutmaz
    }
    listing = client.get("/api/social-accounts", headers=h)
    assert listing.status_code == 200
    assert listing.json() == [body]
    (row,) = _accounts(client)
    assert row.token_encrypted.startswith("v1:")
    assert "sbx-tok." not in row.token_encrypted
    assert "sbx-tok." not in listing.text and "token_encrypted" not in listing.text


def test_list_only_own_accounts_newest_first_and_expired(
    client: TestClient, clock: FakeClock
) -> None:
    add_user(client, "elif@kahveci.test")
    add_user(client, "baska@x.test")
    h = auth_header(client, "elif@kahveci.test")
    _connect(client, h, "TIKTOK", "eski")
    clock.advance(timedelta(days=1))
    h = auth_header(client, "elif@kahveci.test")
    _connect(client, h, "YOUTUBE_SHORTS", "yeni")
    _connect(client, auth_header(client, "baska@x.test"), "TIKTOK", "onun")
    clock.advance(timedelta(days=59, seconds=1))  # ilk hesabın süresi doldu
    h = auth_header(client, "elif@kahveci.test")  # oturum 60 dk; yeniden giriş
    items = client.get("/api/social-accounts", headers=h).json()
    assert [(i["handle"], i["status"]) for i in items] == [
        ("@yeni", "ACTIVE"),
        ("@eski", "EXPIRED"),
    ]


def test_already_connected(client: TestClient, clock: FakeClock) -> None:
    """AC-03.2."""
    add_user(client, "elif@kahveci.test")
    h = auth_header(client, "elif@kahveci.test")
    _connect(client, h)
    status, body = _connect(client, h)
    assert status == 409
    assert body["error"]["code"] == "ACCOUNT_ALREADY_CONNECTED"
    assert len(_accounts(client)) == 1


def test_reconnect_expired(client: TestClient, clock: FakeClock) -> None:
    """AC-03.3."""
    add_user(client, "elif@kahveci.test")
    h = auth_header(client, "elif@kahveci.test")
    _, first = _connect(client, h)
    clock.advance(timedelta(days=61))
    h = auth_header(client, "elif@kahveci.test")
    assert client.get("/api/social-accounts", headers=h).json()[0]["status"] == "EXPIRED"
    status, again = _connect(client, h)
    assert status == 200
    assert again["id"] == first["id"] and again["status"] == "ACTIVE"
    assert len(_accounts(client)) == 1


def test_state_mismatch(
    client: TestClient, clock: FakeClock, caplog: pytest.LogCaptureFixture
) -> None:
    """UC-01 E2: kayıt yok, olay loglanır (kod loglanmaz)."""
    add_user(client, "elif@kahveci.test")
    h = auth_header(client, "elif@kahveci.test")
    client.post("/api/social-accounts/connect", json={"platform": "TIKTOK"}, headers=h)
    resp = client.get(
        "/api/social-accounts/callback",
        params={"code": "sbx.gizlikod", "state": "uydurma"},
        headers=h,
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {"state": "VALIDATION_ERROR"}
    assert _accounts(client) == []
    assert "state" in caplog.text and "gizlikod" not in caplog.text


def test_callback_requires_code_and_state(client: TestClient, clock: FakeClock) -> None:
    add_user(client, "elif@kahveci.test")
    resp = client.get(
        "/api/social-accounts/callback", headers=auth_header(client, "elif@kahveci.test")
    )
    assert resp.status_code == 400


def test_connect_validates_platform(client: TestClient, clock: FakeClock) -> None:
    add_user(client, "elif@kahveci.test")
    resp = client.post(
        "/api/social-accounts/connect",
        json={"platform": "FACEBOOK"},
        headers=auth_header(client, "elif@kahveci.test"),
    )
    assert resp.status_code == 400


def test_delete_own_account(client: TestClient, clock: FakeClock) -> None:
    """FR-04d / AC-03.4 (yayın ve seri etkileri T9.5 / T11.2 kancalarıyla)."""
    add_user(client, "elif@kahveci.test")
    h = auth_header(client, "elif@kahveci.test")
    _, body = _connect(client, h)
    resp = client.delete(f"/api/social-accounts/{body['id']}", headers=h)
    assert resp.status_code == 204
    assert resp.content == b""
    assert client.get("/api/social-accounts", headers=h).json() == []
    assert _accounts(client) == []
    again = client.delete(f"/api/social-accounts/{body['id']}", headers=h)
    assert again.status_code == 404


def test_delete_other_users_account_is_404(client: TestClient, clock: FakeClock) -> None:
    """NFR-04b: başkasının hesabı yok gibi davranır."""
    add_user(client, "elif@kahveci.test")
    add_user(client, "baska@x.test")
    _, body = _connect(client, auth_header(client, "elif@kahveci.test"))
    resp = client.delete(
        f"/api/social-accounts/{body['id']}", headers=auth_header(client, "baska@x.test")
    )
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"
    assert len(_accounts(client)) == 1
