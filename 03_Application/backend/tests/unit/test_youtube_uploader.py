"""YouTube Shorts yükleyicisi (FR-22c/d, BR-09, K-106): resumable `videos.insert`, sahte HTTP."""

import json
from pathlib import Path

import pytest

from app.adapters.base import PublishError
from app.adapters.real.http import HttpResponse
from app.adapters.real.youtube import YouTubeUploader, shorts_caption
from tests.unit.test_real_adapters import FakeHttp

SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?upload_id=abc"
pytestmark = pytest.mark.req("FR-22")


def ok(data: object, status: int = 200, headers: dict[str, str] | None = None) -> HttpResponse:
    return HttpResponse(status, json.dumps(data).encode(), headers or {})


def started() -> HttpResponse:
    return HttpResponse(200, b"", {"location": SESSION})


@pytest.fixture
def video(tmp_path: Path) -> Path:
    path = tmp_path / "v.mp4"
    path.write_bytes(b"MP4-VERISI")
    return path


def test_resumable_upload_sends_metadata_then_bytes(video: Path) -> None:
    http = FakeHttp(
        started(), ok({"id": "vid123", "status": {"privacyStatus": "private"}}, status=201)
    )
    result = YouTubeUploader(http, caption_max_length=100).upload(
        access_token="at",
        video_path=video,
        caption="Yeni menümüz hazır! #kahve #istanbul",
        title="Kış menüsü",
    )
    assert (result.platform_post_id, result.url) == ("vid123", "https://youtube.com/shorts/vid123")
    assert result.visibility == "private"  # K-106: platformun verdiği görünürlük okunur
    init, put = http.calls
    assert init["method"] == "POST" and "uploadType=resumable" in init["url"]
    assert "part=snippet%2Cstatus" in init["url"] or "part=snippet,status" in init["url"]
    assert init["headers"]["Authorization"] == "Bearer at"
    assert init["headers"]["X-Upload-Content-Type"] == "video/mp4"
    assert init["headers"]["X-Upload-Content-Length"] == str(len(b"MP4-VERISI"))
    meta = json.loads(init["body"])
    assert meta["snippet"]["title"] == "Kış menüsü"
    assert meta["snippet"]["description"] == "Yeni menümüz hazır! #kahve #istanbul #Shorts"
    assert meta["snippet"]["tags"] == ["kahve", "istanbul", "Shorts"]
    assert meta["status"]["privacyStatus"] == "public"
    assert meta["status"]["selfDeclaredMadeForKids"] is False
    assert meta["status"]["containsSyntheticMedia"] is True  # yapay zekâ ile üretildi
    assert (put["method"], put["url"], put["body"]) == ("PUT", SESSION, b"MP4-VERISI")
    assert put["headers"]["Content-Type"] == "video/mp4"


def test_title_falls_back_to_caption_and_is_cleaned(video: Path) -> None:
    http = FakeHttp(started(), ok({"id": "v", "status": {"privacyStatus": "public"}}))
    YouTubeUploader(http, caption_max_length=100).upload(
        access_token="at", video_path=video, caption="<Tatlı> " + "ş" * 120, title=None
    )
    title = json.loads(http.calls[0]["body"])["snippet"]["title"]
    assert "<" not in title and ">" not in title  # YouTube başlıkta < > kabul etmez
    assert len(title) == 100


@pytest.mark.parametrize(
    ("caption", "limit", "expected"),
    [
        ("Merhaba", 100, "Merhaba #Shorts"),
        ("Merhaba #shorts", 100, "Merhaba #shorts"),  # zaten var (büyük/küçük harf duyarsız)
        ("", 100, "#Shorts"),
        ("a" * 92, 100, "a" * 92 + " #Shorts"),  # tam sınır: 100
        # D-014: sığmazsa kullanıcının yazısı/etiketi kesilmez, #Shorts eklenmez (isteğe bağlı)
        ("kelime " * 15, 100, ("kelime " * 15).rstrip()),
        ("Sıcak salep ve taze kurabiyeler! " + "#etiket " * 8 + "#Salep", 100, None),
    ],
)
def test_shorts_tag_is_added_within_br07_limit(
    caption: str, limit: int, expected: str | None
) -> None:
    result = shorts_caption(caption, limit)
    assert result == (expected if expected is not None else caption.strip())
    assert len(result) <= max(limit, len(caption.strip()))


@pytest.mark.parametrize(
    ("status", "code", "transient"),
    [
        (403, "PLATFORM_4XX", False),  # kota dolu / yetki yok: kalıcı (BR-09)
        (401, "PLATFORM_4XX", False),
        (429, "PLATFORM_429", True),
        (500, "PLATFORM_5XX", True),
    ],
)
@pytest.mark.parametrize("step", ["init", "put"])
def test_errors_are_classified(
    video: Path, step: str, status: int, code: str, transient: bool
) -> None:
    failure = HttpResponse(status, b'{"error": {"errors": [{"reason": "quotaExceeded"}]}}')
    http = FakeHttp(failure) if step == "init" else FakeHttp(started(), failure)
    with pytest.raises(PublishError) as err:
        YouTubeUploader(http, caption_max_length=100).upload(
            access_token="at", video_path=video, caption="x", title="t"
        )
    assert (err.value.error_code, err.value.transient) == (code, transient)


def test_missing_upload_session_is_permanent(video: Path) -> None:
    http = FakeHttp(HttpResponse(200, b"", {}))
    with pytest.raises(PublishError) as err:
        YouTubeUploader(http, caption_max_length=100).upload(
            access_token="at", video_path=video, caption="x", title="t"
        )
    assert err.value.error_code == "PLATFORM_4XX" and not err.value.transient
