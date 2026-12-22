"""TikTok yükleyicisi (FR-22c/e, BR-09, K-106, K-110): creator info → init → yükleme → durum."""

import json
from pathlib import Path

import pytest

from app.adapters.base import PublishError
from app.adapters.real.http import HttpResponse
from app.adapters.real.tiktok import TikTokUploader
from tests.unit.test_real_adapters import FakeHttp

UPLOAD_URL = "https://open-upload.tiktokapis.com/video/?upload_id=u1"
pytestmark = pytest.mark.req("FR-22")


def ok(data: object, status: int = 200) -> HttpResponse:
    return HttpResponse(status, json.dumps({"data": data, "error": {"code": "ok"}}).encode())


CREATOR = ok(
    {
        "creator_username": "palermokafe",
        "privacy_level_options": ["PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "SELF_ONLY"],
    }
)
INIT = ok({"publish_id": "p1", "upload_url": UPLOAD_URL})


@pytest.fixture
def video(tmp_path: Path) -> Path:
    path = tmp_path / "v.mp4"
    path.write_bytes(b"0123456789")
    return path


def make(http: FakeHttp, *, audited: bool = False) -> TikTokUploader:
    return TikTokUploader(http, audited=audited, sleep=lambda _s: None)


def test_unaudited_app_posts_privately_and_returns_post(video: Path) -> None:
    http = FakeHttp(
        CREATOR,
        INIT,
        HttpResponse(201, b""),
        ok({"status": "PROCESSING_UPLOAD"}),
        ok({"status": "PUBLISH_COMPLETE", "publicaly_available_post_id": [7451]}),
    )
    result = make(http).upload(
        access_token="at", video_path=video, caption="Kış menüsü #kahve", title="t"
    )
    assert result.platform_post_id == "7451"
    assert result.url == "https://www.tiktok.com/@palermokafe/video/7451"
    assert result.visibility == "SELF_ONLY"  # denetlenmemiş uygulama (K-106)
    creator, init, put, *_ = http.calls
    assert creator["url"].endswith("/v2/post/publish/creator_info/query/")
    assert creator["headers"]["Authorization"] == "Bearer at"
    body = json.loads(init["body"])
    assert body["post_info"]["title"] == "Kış menüsü #kahve"
    assert body["post_info"]["privacy_level"] == "SELF_ONLY"
    assert body["post_info"]["is_aigc"] is True  # yapay zekâ ile üretildi beyanı
    assert body["source_info"] == {
        "source": "FILE_UPLOAD",
        "video_size": 10,
        "chunk_size": 10,
        "total_chunk_count": 1,
    }
    assert (put["method"], put["url"], put["body"]) == ("PUT", UPLOAD_URL, b"0123456789")
    assert put["headers"]["Content-Range"] == "bytes 0-9/10"
    assert put["headers"]["Content-Type"] == "video/mp4"
    assert json.loads(http.calls[3]["body"]) == {"publish_id": "p1"}


def test_audited_app_posts_publicly(video: Path) -> None:
    http = FakeHttp(CREATOR, INIT, HttpResponse(201, b""), ok({"status": "PUBLISH_COMPLETE"}))
    result = make(http, audited=True).upload(
        access_token="at", video_path=video, caption="x", title=None
    )
    assert json.loads(http.calls[1]["body"])["post_info"]["privacy_level"] == "PUBLIC_TO_EVERYONE"
    assert result.visibility == "PUBLIC_TO_EVERYONE"
    # gönderi kimliği henüz yoksa yayın kimliği ve profil adresi kaydedilir
    assert (result.platform_post_id, result.url) == ("p1", "https://www.tiktok.com/@palermokafe")


def test_still_processing_after_upload_is_not_retried(video: Path) -> None:
    """Video gönderildi; TikTok kendisi yayımlar. Yeniden deneme çift paylaşım yapardı."""
    http = FakeHttp(
        CREATOR, INIT, HttpResponse(201, b""), *[ok({"status": "PROCESSING_UPLOAD"})] * 60
    )
    result = make(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert result.platform_post_id == "p1"


def test_failed_processing_is_permanent(video: Path) -> None:
    http = FakeHttp(
        CREATOR,
        INIT,
        HttpResponse(201, b""),
        ok({"status": "FAILED", "fail_reason": "duration_check"}),
    )
    with pytest.raises(PublishError) as err:
        make(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert (err.value.error_code, err.value.transient) == ("PLATFORM_4XX", False)


def test_api_error_code_in_ok_response_is_permanent(video: Path) -> None:
    body = {"data": {}, "error": {"code": "spam_risk_too_many_posts"}}
    http = FakeHttp(HttpResponse(200, json.dumps(body).encode()))
    with pytest.raises(PublishError) as err:
        make(http).upload(access_token="at", video_path=video, caption="x", title=None)
    assert not err.value.transient


@pytest.mark.parametrize(
    ("status", "code", "transient"),
    [(401, "PLATFORM_4XX", False), (429, "PLATFORM_429", True), (503, "PLATFORM_5XX", True)],
)
@pytest.mark.parametrize("step", [0, 1, 2])
def test_http_errors_are_classified(
    video: Path, step: int, status: int, code: str, transient: bool
) -> None:
    responses = [*[CREATOR, INIT][:step], HttpResponse(status, b"{}")]
    with pytest.raises(PublishError) as err:
        make(FakeHttp(*responses)).upload(
            access_token="at", video_path=video, caption="x", title=None
        )
    assert (err.value.error_code, err.value.transient) == (code, transient)
