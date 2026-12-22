"""Instagram Reels yükleyicisi ve imzalı video bağlantısı (FR-22c, BR-09, K-106, K-109)."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from app.adapters.base import PublishError
from app.adapters.real.http import HttpResponse
from app.adapters.real.instagram import InstagramUploader
from app.clock import FakeClock
from app.media_links import MediaLinkSigner
from tests.unit.test_real_adapters import FakeHttp

T0 = datetime(2026, 12, 22, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-22")


def ok(data: object, status: int = 200) -> HttpResponse:
    return HttpResponse(status, json.dumps(data).encode())


def form(call: dict[str, object]) -> dict[str, str]:
    body = call["body"]
    assert isinstance(body, bytes)
    return {k: v[0] for k, v in parse_qs(body.decode()).items()}


@pytest.fixture
def video(tmp_path: Path) -> Path:
    path = tmp_path / "v.mp4"
    path.write_bytes(b"MP4")
    return path


def uploader(http: FakeHttp, sleeps: list[float] | None = None) -> InstagramUploader:
    record = sleeps if sleeps is not None else []
    return InstagramUploader(
        http,
        video_url=lambda p: f"https://ornek.ngrok-free.app/api/public/media/imza-{p.name}",
        sleep=record.append,
    )


def test_container_then_poll_then_publish(video: Path) -> None:
    sleeps: list[float] = []
    http = FakeHttp(
        ok({"data": [{"id": "ig7"}]}),
        ok({"id": "c1"}),
        ok({"status_code": "IN_PROGRESS"}),
        ok({"status_code": "FINISHED"}),
        ok({"id": "m1"}),
        ok({"permalink": "https://www.instagram.com/reel/ABC/"}),
    )
    result = uploader(http, sleeps).upload(
        access_token="at", video_path=video, caption="Yeni menü #kahve", title="yok sayılır"
    )
    assert (result.platform_post_id, result.url) == ("m1", "https://www.instagram.com/reel/ABC/")
    account, create, poll1, _, publish, link = http.calls
    # K-122: birleşik giriş belirteci graph.facebook.com'da, hesap kimliği yolda kullanılır
    assert account["method"] == "GET" and "/me/assigned_instagram_accounts?" in account["url"]
    assert all(c["url"].startswith("https://graph.facebook.com/") for c in http.calls)
    assert create["method"] == "POST" and create["url"].endswith("/ig7/media")
    assert form(create) == {
        "media_type": "REELS",
        "video_url": "https://ornek.ngrok-free.app/api/public/media/imza-v.mp4",
        "caption": "Yeni menü #kahve",
        "share_to_feed": "true",
        "access_token": "at",
    }
    assert poll1["method"] == "GET" and "/c1?" in poll1["url"] and "status_code" in poll1["url"]
    assert sleeps and all(s > 0 for s in sleeps)
    assert publish["url"].endswith("/ig7/media_publish")
    assert form(publish) == {"creation_id": "c1", "access_token": "at"}
    assert "/m1?" in link["url"] and "permalink" in link["url"]


def test_published_post_survives_failed_permalink_lookup(video: Path) -> None:
    """Yayımlandıktan sonra hata verilirse yeniden deneme çift paylaşım yapar."""
    http = FakeHttp(
        ok({"data": [{"id": "ig7"}]}),
        ok({"id": "c1"}),
        ok({"status_code": "FINISHED"}),
        ok({"id": "m1"}),
        HttpResponse(500, b"{}"),
    )
    result = uploader(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert (result.platform_post_id, result.url) == ("m1", "https://www.instagram.com/")


def test_processing_error_is_permanent(video: Path) -> None:
    http = FakeHttp(ok({"data": [{"id": "ig7"}]}), ok({"id": "c1"}), ok({"status_code": "ERROR"}))
    with pytest.raises(PublishError) as err:
        uploader(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert (err.value.error_code, err.value.transient) == ("PLATFORM_4XX", False)


def test_processing_that_never_finishes_is_transient(video: Path) -> None:
    http = FakeHttp(
        ok({"data": [{"id": "ig7"}]}), ok({"id": "c1"}), *[ok({"status_code": "IN_PROGRESS"})] * 60
    )
    with pytest.raises(PublishError) as err:
        uploader(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert (err.value.error_code, err.value.transient) == ("PLATFORM_TIMEOUT", True)


@pytest.mark.parametrize(
    ("status", "code", "transient"),
    [(400, "PLATFORM_4XX", False), (429, "PLATFORM_429", True), (502, "PLATFORM_5XX", True)],
)
def test_http_errors_are_classified(video: Path, status: int, code: str, transient: bool) -> None:
    http = FakeHttp(HttpResponse(status, b"{}"))
    with pytest.raises(PublishError) as err:
        uploader(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert (err.value.error_code, err.value.transient) == (code, transient)


def test_missing_instagram_account_is_permanent(video: Path) -> None:
    http = FakeHttp(ok({"data": []}))
    with pytest.raises(PublishError) as err:
        uploader(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert (err.value.error_code, err.value.transient) == ("PLATFORM_4XX", False)


# --- İmzalı, kısa ömürlü video bağlantısı (K-109) ----------------------------------


def test_signed_link_round_trip_and_expiry() -> None:
    clock = FakeClock(T0)
    signer = MediaLinkSigner(b"g" * 32, clock, ttl=timedelta(hours=1))
    token = signer.sign("videos/render_7.mp4")
    assert "/" not in token  # adres yoluna güvenle konur
    assert signer.verify(token) == "videos/render_7.mp4"
    clock.set(T0 + timedelta(hours=1, seconds=1))
    assert signer.verify(token) is None


@pytest.mark.parametrize("bad", ["", "abc", "a.b.c", "x.1.y.z"])
def test_signed_link_rejects_garbage(bad: str) -> None:
    assert MediaLinkSigner(b"g" * 32, FakeClock(T0)).verify(bad) is None


def test_signed_link_rejects_tampering_and_other_keys() -> None:
    clock = FakeClock(T0)
    token = MediaLinkSigner(b"g" * 32, clock).sign("a.mp4")
    path, expires, sig = token.split(".")
    other_path = MediaLinkSigner(b"g" * 32, clock).sign("b.mp4").split(".")[0]
    assert MediaLinkSigner(b"g" * 32, clock).verify(f"{other_path}.{expires}.{sig}") is None
    assert MediaLinkSigner(b"h" * 32, clock).verify(token) is None
    later = str(int(expires) + 3600)
    assert MediaLinkSigner(b"g" * 32, clock).verify(f"{path}.{later}.{sig}") is None
    assert urlsplit(f"https://x/{token}").path == f"/{token}"
