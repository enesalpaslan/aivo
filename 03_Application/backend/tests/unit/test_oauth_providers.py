"""T23.2 — gerçek platform OAuth istemcileri (FR-22a, BR-09, K-106). Ağa çıkmaz (sahte HTTP)."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest

from app.adapters.base import PublishError, UploadResult
from app.adapters.real.http import HttpResponse
from app.adapters.real.oauth import (
    InstagramOAuth,
    OAuthCredentials,
    PlatformNotConfigured,
    RealPlatformPublisher,
    TikTokOAuth,
    YouTubeOAuth,
)
from app.clock import FakeClock
from app.enums import Platform
from tests.unit.test_real_adapters import FakeHttp

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
CREDS = OAuthCredentials("istemci-1", "gizli-1")
REDIRECT = "https://ornek.ngrok-free.app/api/social/callback/x"
pytestmark = pytest.mark.req("FR-22")


def ok(data: dict[str, Any]) -> HttpResponse:
    return HttpResponse(200, json.dumps(data).encode())


def query(url: str) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def form(call: dict[str, Any]) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(call["body"].decode()).items()}


# --- YouTube ---


def test_youtube_authorize_url_asks_offline_access() -> None:
    url = YouTubeOAuth(FakeHttp(), CREDS, FakeClock(T0)).authorize_url("st", REDIRECT)
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    q = query(url)
    assert q["client_id"] == "istemci-1"
    assert q["state"] == "st"
    assert q["redirect_uri"] == REDIRECT
    assert q["access_type"] == "offline" and q["prompt"] == "consent"
    assert set(q["scope"].split()) == {
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube.readonly",
    }


def test_youtube_exchange_reads_channel_and_refresh_token() -> None:
    http = FakeHttp(
        ok({"access_token": "at", "expires_in": 3599, "refresh_token": "rt", "scope": "a b"}),
        ok(
            {
                "items": [
                    {"id": "UC123", "snippet": {"title": "Palermo Kafe", "customUrl": "@palermo"}}
                ]
            }
        ),
    )
    auth = YouTubeOAuth(http, CREDS, FakeClock(T0)).exchange("kod", REDIRECT)
    assert form(http.calls[0]) == {
        "grant_type": "authorization_code",
        "code": "kod",
        "client_id": "istemci-1",
        "client_secret": "gizli-1",
        "redirect_uri": REDIRECT,
    }
    assert http.calls[1]["headers"]["Authorization"] == "Bearer at"
    assert (auth.platform_account_id, auth.handle) == ("UC123", "@palermo")
    assert (auth.access_token, auth.refresh_token, auth.scopes) == ("at", "rt", "a b")
    assert auth.expires_at == T0 + timedelta(seconds=3599)
    assert auth.visibility_limit is None


def test_youtube_refresh_keeps_refresh_token_when_not_rotated() -> None:
    http = FakeHttp(ok({"access_token": "at2", "expires_in": 3600}))
    grant = YouTubeOAuth(http, CREDS, FakeClock(T0)).refresh("rt")
    assert form(http.calls[0])["grant_type"] == "refresh_token"
    assert form(http.calls[0])["refresh_token"] == "rt"
    assert (grant.access_token, grant.refresh_token) == ("at2", "rt")
    assert grant.expires_at == T0 + timedelta(hours=1)


def test_youtube_without_channel_is_permanent_error() -> None:
    http = FakeHttp(ok({"access_token": "at", "expires_in": 60}), ok({"items": []}))
    with pytest.raises(PublishError) as err:
        YouTubeOAuth(http, CREDS, FakeClock(T0)).exchange("kod", REDIRECT)
    assert err.value.transient is False


# --- Instagram ---


def instagram(http: FakeHttp) -> InstagramOAuth:
    return InstagramOAuth(http, CREDS, FakeClock(T0), config_id="cfg-9")


def test_instagram_unified_login_url_uses_configuration() -> None:
    """K-122: Meta yeni uygulamalarda yalnızca birleşik girişi (Login for Business) açar."""
    url = instagram(FakeHttp()).authorize_url("st", REDIRECT)
    assert url.startswith("https://www.facebook.com/")
    assert "/dialog/oauth?" in url
    q = query(url)
    assert q == {
        "client_id": "istemci-1",
        "config_id": "cfg-9",
        "redirect_uri": REDIRECT,
        "response_type": "code",
        "state": "st",
        # Facebook oturumu açık olsa da "Instagram ile giriş" seçeneği gösterilir (rolü olan
        # Instagram hesabı; Facebook hesabının geliştirme modunda rolü olmayabilir)
        "prompt": "login",
    }
    assert "scope" not in q  # izinler yapılandırmada; config_id ile scope gönderilmez


def test_instagram_exchange_reads_granted_instagram_account() -> None:
    http = FakeHttp(
        ok({"access_token": "suat", "token_type": "bearer"}),
        ok({"data": [{"id": "1789", "username": "palermo.kafe"}]}),
    )
    auth = instagram(http).exchange("kod", REDIRECT)
    exchange, accounts = http.calls
    assert exchange["method"] == "GET"
    assert exchange["url"].startswith("https://graph.facebook.com/")
    assert query(exchange["url"]) == {
        "client_id": "istemci-1",
        "client_secret": "gizli-1",
        "redirect_uri": REDIRECT,
        "code": "kod",
    }
    assert "/me/assigned_instagram_accounts?" in accounts["url"]
    assert query(accounts["url"])["fields"] == "id,username"
    assert (auth.platform_account_id, auth.handle) == ("1789", "@palermo.kafe")
    # Sistem kullanıcısı belirteci süresizdir: yenileme kimliği yok, süre çok uzak (K-122)
    assert auth.access_token == "suat" and auth.refresh_token is None
    assert auth.expires_at == T0 + timedelta(days=3650)


def test_instagram_exchange_honours_expiry_when_given() -> None:
    http = FakeHttp(
        ok({"access_token": "t", "expires_in": 5_184_000}),
        ok({"data": [{"id": "1", "username": "a"}]}),
    )
    assert instagram(http).exchange("kod", REDIRECT).expires_at == T0 + timedelta(days=60)


def test_instagram_without_granted_account_is_permanent_error() -> None:
    http = FakeHttp(ok({"access_token": "t"}), ok({"data": []}))
    with pytest.raises(PublishError) as err:
        instagram(http).exchange("kod", REDIRECT)
    assert (err.value.error_code, err.value.transient) == ("PLATFORM_4XX", False)


def test_instagram_has_no_refresh() -> None:
    with pytest.raises(PublishError) as err:
        instagram(FakeHttp()).refresh("x")
    assert err.value.transient is False


# --- TikTok ---


def test_tiktok_exchange_marks_private_only_for_unaudited_app() -> None:
    http = FakeHttp(
        ok(
            {
                "access_token": "act",
                "expires_in": 86400,
                "open_id": "oid-1",
                "refresh_token": "rft",
                "refresh_expires_in": 31_536_000,
                "scope": "user.info.basic,video.publish",
            }
        ),
        ok(
            {
                "data": {"user": {"open_id": "oid-1", "display_name": "Palermo"}},
                "error": {"code": "ok"},
            }
        ),
    )
    tt = TikTokOAuth(http, CREDS, FakeClock(T0), audited=False)
    q = query(tt.authorize_url("st", REDIRECT))
    assert q["client_key"] == "istemci-1" and q["scope"] == "user.info.basic,video.publish"
    auth = tt.exchange("kod", REDIRECT)
    assert form(http.calls[0])["client_key"] == "istemci-1"
    assert (auth.platform_account_id, auth.handle) == ("oid-1", "@Palermo")
    assert auth.refresh_token == "rft"
    assert auth.visibility_limit == "SELF_ONLY"  # FR-22(e)
    audited = TikTokOAuth(
        FakeHttp(
            *[
                http_resp
                for http_resp in (
                    ok(
                        {"access_token": "a", "expires_in": 1, "open_id": "o", "refresh_token": "r"}
                    ),
                    ok({"data": {"user": {"display_name": "P"}}}),
                )
            ]
        ),
        CREDS,
        FakeClock(T0),
        audited=True,
    ).exchange("kod", REDIRECT)
    assert audited.visibility_limit is None


def test_tiktok_refresh_rotates_refresh_token() -> None:
    http = FakeHttp(ok({"access_token": "act2", "expires_in": 86400, "refresh_token": "rft2"}))
    grant = TikTokOAuth(http, CREDS, FakeClock(T0)).refresh("rft")
    assert form(http.calls[0])["grant_type"] == "refresh_token"
    assert (grant.access_token, grant.refresh_token) == ("act2", "rft2")


# --- hata sınıflandırması (BR-09) ---


@pytest.mark.req("BR-09")
@pytest.mark.parametrize(
    ("status", "code", "transient"),
    [
        (400, "PLATFORM_4XX", False),
        (401, "PLATFORM_4XX", False),
        (429, "PLATFORM_429", True),
        (503, "PLATFORM_5XX", True),
    ],
)
def test_token_endpoint_errors_are_classified(status: int, code: str, transient: bool) -> None:
    http = FakeHttp(HttpResponse(status, b'{"error": "x"}'))
    with pytest.raises(PublishError) as err:
        TikTokOAuth(http, CREDS, FakeClock(T0)).refresh("rft")
    assert (err.value.error_code, err.value.transient) == (code, transient)


# --- yönlendirici yayıncı ---


def test_real_publisher_routes_by_platform_and_rejects_unconfigured() -> None:
    yt = YouTubeOAuth(FakeHttp(), CREDS, FakeClock(T0))
    publisher = RealPlatformPublisher({Platform.YOUTUBE_SHORTS: yt})
    url = publisher.authorize_url(
        platform=Platform.YOUTUBE_SHORTS, state="s", redirect_uri=REDIRECT
    )
    assert url.startswith("https://accounts.google.com/")
    assert publisher.configured == {Platform.YOUTUBE_SHORTS}
    with pytest.raises(PlatformNotConfigured):
        publisher.authorize_url(platform=Platform.TIKTOK, state="s", redirect_uri=REDIRECT)


@pytest.mark.req("FR-22")
def test_real_publisher_routes_upload_with_title_and_rejects_missing_uploader(
    tmp_path: Path,
) -> None:
    calls: list[dict[str, object]] = []

    class Uploader:
        def upload(self, **kwargs: object) -> UploadResult:
            calls.append(kwargs)
            return UploadResult("id-1", "https://youtube.com/shorts/id-1", "public")

    yt = YouTubeOAuth(FakeHttp(), CREDS, FakeClock(T0))
    publisher = RealPlatformPublisher(
        {Platform.YOUTUBE_SHORTS: yt}, {Platform.YOUTUBE_SHORTS: Uploader()}
    )
    video = tmp_path / "v.mp4"
    result = publisher.upload(
        platform=Platform.YOUTUBE_SHORTS,
        access_token="at",
        video_path=video,
        caption="c",
        title="t",
    )
    assert result.visibility == "public" and calls[0]["title"] == "t"
    with pytest.raises(PublishError) as err:
        publisher.upload(platform=Platform.TIKTOK, access_token="at", video_path=video, caption="c")
    assert not err.value.transient
