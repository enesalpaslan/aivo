"""T4.6 — Sandbox platform yayıncısı (FR-04, FR-12, BR-09, X4)."""

from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from app.adapters.base import PublishError
from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.adapters.sandbox.publisher import (
    CONSENT_PATH,
    InvalidAuthorizationCode,
    SandboxPlatformPublisher,
    make_code,
    parse_code,
)
from app.clock import FakeClock
from app.config import PublishFault, Settings
from app.enums import Platform
from tests.factories import T0


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.fixture
def publisher(faults: FaultInjector, clock: FakeClock) -> SandboxPlatformPublisher:
    return SandboxPlatformPublisher(faults, clock)


@pytest.fixture
def video(tmp_path: Path) -> Path:
    path = tmp_path / "video.mp4"
    path.write_bytes(b"mp4")
    return path


@pytest.mark.req("FR-04")
def test_authorize_url_points_to_consent_page(publisher: SandboxPlatformPublisher) -> None:
    url = publisher.authorize_url(
        platform=Platform.TIKTOK, state="s t&x", redirect_uri="/api/social-accounts/callback"
    )
    parts = urlsplit(url)
    assert parts.path == CONSENT_PATH
    assert parse_qs(parts.query) == {
        "platform": ["TIKTOK"],
        "state": ["s t&x"],
        "redirect_uri": ["/api/social-accounts/callback"],
    }


@pytest.mark.req("FR-04")
@pytest.mark.parametrize("platform", list(Platform))
def test_exchange_code_returns_account(
    publisher: SandboxPlatformPublisher, clock: FakeClock, platform: Platform
) -> None:
    account = publisher.exchange_code(
        platform=platform, code=make_code(platform, "elifin_kahvecisi"), redirect_uri="/cb"
    )
    assert account.platform_account_id == f"{platform.value.lower()}-elifin_kahvecisi"
    assert account.handle == "@elifin_kahvecisi"
    assert account.access_token.startswith("sbx-tok.")
    assert account.expires_at == clock.now() + timedelta(days=60)


@pytest.mark.req("FR-04")
def test_same_handle_same_account_new_token(publisher: SandboxPlatformPublisher) -> None:
    code = make_code(Platform.TIKTOK, "kafe")
    a = publisher.exchange_code(platform=Platform.TIKTOK, code=code, redirect_uri="/cb")
    b = publisher.exchange_code(platform=Platform.TIKTOK, code=code, redirect_uri="/cb")
    assert a.platform_account_id == b.platform_account_id
    assert a.access_token != b.access_token


@pytest.mark.req("FR-04")
@pytest.mark.parametrize(
    "code",
    [
        "",
        "abc",
        "sbx.!!!",
        "sbx.e30",  # {}
        "sbx.eyJwIjoiWCIsImgiOiJhIn0",  # bilinmeyen platform
        make_code(Platform.TIKTOK, "Büyük Harf"),
        make_code(Platform.YOUTUBE_SHORTS, "kafe"),  # başka platformun kodu
    ],
)
def test_invalid_codes_rejected(publisher: SandboxPlatformPublisher, code: str) -> None:
    with pytest.raises(InvalidAuthorizationCode) as exc:
        publisher.exchange_code(platform=Platform.TIKTOK, code=code, redirect_uri="/cb")
    assert (exc.value.error_code, exc.value.transient) == ("PLATFORM_4XX", False)


@pytest.mark.req("FR-04")
def test_code_round_trip() -> None:
    assert parse_code(make_code(Platform.INSTAGRAM_REELS, "a.b_1")) == (
        Platform.INSTAGRAM_REELS,
        "a.b_1",
    )


def _token(publisher: SandboxPlatformPublisher) -> str:
    code = make_code(Platform.TIKTOK, "kafe")
    return publisher.exchange_code(
        platform=Platform.TIKTOK, code=code, redirect_uri="/"
    ).access_token


@pytest.mark.req("FR-12")
def test_upload_success(publisher: SandboxPlatformPublisher, video: Path) -> None:
    token = _token(publisher)
    first = publisher.upload(
        platform=Platform.TIKTOK, access_token=token, video_path=video, caption="Merhaba #kahve"
    )
    second = publisher.upload(
        platform=Platform.TIKTOK, access_token=token, video_path=video, caption="İkinci"
    )
    assert first.platform_post_id == "sbx-000001"
    assert first.url == "https://sandbox.aivo.test/tiktok/sbx-000001"
    assert second.platform_post_id == "sbx-000002"
    assert [u.caption for u in publisher.uploads] == ["Merhaba #kahve", "İkinci"]


@pytest.mark.req("FR-12", "BR-09")
def test_invalid_token_is_permanent(publisher: SandboxPlatformPublisher, video: Path) -> None:
    with pytest.raises(PublishError) as exc:
        publisher.upload(platform=Platform.TIKTOK, access_token="x", video_path=video, caption="a")
    assert (exc.value.error_code, exc.value.transient) == ("PLATFORM_4XX", False)


@pytest.mark.req("FR-12", "BR-09")
def test_missing_video_is_permanent(publisher: SandboxPlatformPublisher, tmp_path: Path) -> None:
    with pytest.raises(PublishError) as exc:
        publisher.upload(
            platform=Platform.TIKTOK,
            access_token=_token(publisher),
            video_path=tmp_path / "yok.mp4",
            caption="a",
        )
    assert exc.value.transient is False


@pytest.mark.req("FR-12", "BR-09", "C-01")
def test_queued_faults_then_success(
    publisher: SandboxPlatformPublisher, faults: FaultInjector, video: Path
) -> None:
    token = _token(publisher)
    faults.queue_publish([PublishFault.TIMEOUT, PublishFault.SERVER_ERROR, PublishFault.RATE_LIMIT])
    codes = []
    for _ in range(3):
        with pytest.raises(PublishError) as exc:
            publisher.upload(
                platform=Platform.TIKTOK, access_token=token, video_path=video, caption="a"
            )
        assert exc.value.transient
        codes.append(exc.value.error_code)
    assert codes == ["PLATFORM_TIMEOUT", "PLATFORM_5XX", "PLATFORM_429"]
    result = publisher.upload(
        platform=Platform.TIKTOK, access_token=token, video_path=video, caption="a"
    )
    assert result.platform_post_id == "sbx-000001"  # başarısızlar sayılmaz


@pytest.mark.req("C-01")
def test_factory_returns_sandbox_publisher_with_app_clock(settings: Settings) -> None:
    clock = FakeClock(T0)
    publisher = AdapterFactory.from_settings(settings, clock).platform_publisher()
    assert isinstance(publisher, SandboxPlatformPublisher)
    account = publisher.exchange_code(
        platform=Platform.TIKTOK, code=make_code(Platform.TIKTOK, "kafe"), redirect_uri="/"
    )
    assert account.expires_at == T0 + timedelta(days=60)
