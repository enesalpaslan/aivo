"""T23.2 — gerçek OAuth geri dönüşü (FR-04a, FR-22a, K-107).

Platform kullanıcıyı `GET /api/social/callback/{platform}` adresine döndürür. Oturum belirteci
yoktur (başka kökenden gelinebilir, ör. ngrok); kullanıcıyı tek kullanımlık `state` tanımlar.
Sonuç uygulamanın hesaplar sayfasına yönlendirilir.
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.base import AuthorizedAccount, PublishError
from app.clock import FakeClock, get_clock
from app.config import AdapterMode
from app.enums import Platform
from app.models.social_account import SocialAccount
from app.security import TokenCipher
from app.services.social_accounts import REDIRECT_PATH, redirect_uri_for
from tests.conftest import make_settings
from tests.factories import add_user, auth_header

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-04", "FR-22")


class FakeRealPublisher:
    def __init__(self, outcome: AuthorizedAccount | PublishError) -> None:
        self.outcome = outcome
        self.redirects: list[str] = []

    def authorize_url(self, *, platform: Platform, state: str, redirect_uri: str) -> str:
        self.redirects.append(redirect_uri)
        return f"https://platform.example/auth?state={state}"

    def exchange_code(
        self, *, platform: Platform, code: str, redirect_uri: str
    ) -> AuthorizedAccount:
        self.redirects.append(redirect_uri)
        if isinstance(self.outcome, PublishError):
            raise self.outcome
        return self.outcome


AUTH = AuthorizedAccount(
    platform_account_id="oid-1",
    handle="@palermo",
    access_token="act",
    expires_at=T0 + timedelta(days=1),
    refresh_token="rft",
    scopes="user.info.basic,video.publish",
    visibility_limit="SELF_ONLY",
)


@pytest.fixture
def real(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> FakeRealPublisher:
    clock = FakeClock(T0)
    client.app.dependency_overrides[get_clock] = lambda: clock  # type: ignore[attr-defined]
    client.app.state.adapters.clock = clock  # type: ignore[attr-defined]
    publisher = FakeRealPublisher(AUTH)
    monkeypatch.setattr(client.app.state.adapters, "platform_publisher", lambda: publisher)  # type: ignore[attr-defined]
    return publisher


def _begin(client: TestClient, headers: dict[str, str], platform: str = "TIKTOK") -> str:
    resp = client.post("/api/social-accounts/connect", json={"platform": platform}, headers=headers)
    assert resp.status_code == 200, resp.text
    return parse_qs(urlsplit(resp.json()["authorization_url"]).query)["state"][0]


def _redirect(resp: Any) -> tuple[str, dict[str, str]]:
    assert resp.status_code == 302, resp.text
    loc = urlsplit(resp.headers["location"])
    return f"{loc.scheme}://{loc.netloc}{loc.path}", {
        k: v[0] for k, v in parse_qs(loc.query).items()
    }


def test_callback_connects_account_without_session_and_redirects(
    client: TestClient, real: FakeRealPublisher
) -> None:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    add_user(client, "elif@kahveci.test")
    headers = auth_header(client, "elif@kahveci.test")
    state = _begin(client, headers)
    resp = client.get(
        "/api/social/callback/TIKTOK",
        params={"code": "kod", "state": state},
        follow_redirects=False,
    )
    target, q = _redirect(resp)
    assert target == "http://localhost:5173/hesaplar"
    assert q == {"baglandi": "TIKTOK"}
    with factory() as s:
        account = s.scalars(select(SocialAccount)).one()
        cipher = TokenCipher.from_settings(client.app.state.settings)  # type: ignore[attr-defined]
        assert (
            account.refresh_token_encrypted
            and cipher.decrypt(account.refresh_token_encrypted) == "rft"
        )
        assert "rft" not in account.refresh_token_encrypted  # NFR-03: şifreli
        assert (account.scopes, account.visibility_limit) == (AUTH.scopes, "SELF_ONLY")
    # Yenileme kimliği olan bağlantı kendini yeniler: arayüz bitiş saati yerine bunu gösterir
    listed = client.get("/api/social-accounts", headers=headers).json()
    assert [a["auto_renews"] for a in listed] == [True]
    # state tek kullanımlık
    again = client.get(
        "/api/social/callback/TIKTOK",
        params={"code": "kod", "state": state},
        follow_redirects=False,
    )
    assert _redirect(again)[1] == {"hata": "VALIDATION_ERROR"}


@pytest.mark.parametrize(
    ("params", "path_platform", "error"),
    [
        ({"code": "kod", "state": "yanlis"}, "TIKTOK", "VALIDATION_ERROR"),
        ({"code": "kod"}, "TIKTOK", "VALIDATION_ERROR"),
        ({"error": "access_denied"}, "TIKTOK", "ACCESS_DENIED"),
        (None, "YOUTUBE_SHORTS", "VALIDATION_ERROR"),  # yol ile state'in platformu farklı
    ],
)
def test_callback_failures_redirect_with_error(
    client: TestClient,
    real: FakeRealPublisher,
    params: dict[str, str] | None,
    path_platform: str,
    error: str,
) -> None:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    add_user(client, "elif@kahveci.test")
    headers = auth_header(client, "elif@kahveci.test")
    state = _begin(client, headers)
    resp = client.get(
        f"/api/social/callback/{path_platform}",
        params=params if params is not None else {"code": "kod", "state": state},
        follow_redirects=False,
    )
    assert _redirect(resp)[1] == {"hata": error}
    with factory() as s:
        assert s.scalars(select(SocialAccount)).first() is None


def test_callback_maps_platform_outage_to_internal_error(
    client: TestClient, real: FakeRealPublisher
) -> None:
    real.outcome = PublishError("PLATFORM_5XX", transient=True)
    add_user(client, "elif@kahveci.test")
    headers = auth_header(client, "elif@kahveci.test")
    state = _begin(client, headers)
    resp = client.get(
        "/api/social/callback/TIKTOK",
        params={"code": "kod", "state": state},
        follow_redirects=False,
    )
    assert _redirect(resp)[1] == {"hata": "INTERNAL_ERROR"}


def test_redirect_uri_depends_on_mode_and_platform(tmp_path: Any) -> None:
    mock = make_settings(tmp_path)
    assert redirect_uri_for(mock, Platform.TIKTOK) == REDIRECT_PATH  # DENEME: sandbox aynen
    real = make_settings(
        tmp_path,
        adapter_mode=AdapterMode.REAL,
        gemini_api_key="g",
        public_base_url="https://ornek.ngrok-free.app/",
    )
    assert redirect_uri_for(real, Platform.YOUTUBE_SHORTS) == (
        "http://localhost:5173/api/social/callback/YOUTUBE_SHORTS"
    )
    assert redirect_uri_for(real, Platform.INSTAGRAM_REELS) == (
        "https://ornek.ngrok-free.app/api/social/callback/INSTAGRAM_REELS"
    )


def test_real_mode_with_instagram_or_tiktok_needs_public_base_url(tmp_path: Any) -> None:
    with pytest.raises(ValueError, match="PUBLIC_BASE_URL"):
        make_settings(
            tmp_path, adapter_mode=AdapterMode.REAL, gemini_api_key="g", tiktok_client_key="k"
        )


def test_real_mode_with_instagram_needs_unified_login_config(tmp_path: Any) -> None:
    """K-122: birleşik girişte izinler panel yapılandırmasındadır; kimliği olmadan bağlanamaz."""
    with pytest.raises(ValueError, match="INSTAGRAM_CONFIG_ID"):
        make_settings(
            tmp_path,
            adapter_mode=AdapterMode.REAL,
            gemini_api_key="g",
            instagram_app_id="ig",
            public_base_url="https://ornek.ngrok-free.app",
        )
