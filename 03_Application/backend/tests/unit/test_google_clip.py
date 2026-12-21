"""T22.3 — Açılış klibi adaptörü, Gemini Omni (FR-20(b), K-96). Sahte HTTP; ağa çıkılmaz."""

import base64
import json
from pathlib import Path
from typing import Any

import pytest

from app.adapters.base import AdapterInvalidOutput, AdapterTimeout, AdapterUnavailable
from app.adapters.real.google_clip import (
    API_REVISION,
    FILES_URL,
    INTERACTIONS_URL,
    MAX_POLLS,
    GoogleClipProvider,
    build_clip_prompt,
)
from app.adapters.real.http import HttpResponse
from app.enums import VisualStyle
from tests.unit.test_real_adapters import FakeHttp

KEY = "test-google-key"
MODEL = "gemini-omni-1.2-flash"
DESCRIPTION = "Fincana dökülen sıcak çikolata, yavaş çekim, buhar yükseliyor"
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64


def _ok(payload: Any) -> HttpResponse:
    return HttpResponse(200, json.dumps(payload).encode())


def _created(*content: dict[str, Any]) -> HttpResponse:
    return _ok(
        {
            "id": "v1_abc",
            "status": "completed",
            "steps": [{"type": "model_output", "content": list(content)}],
        }
    )


URI_ITEM = {
    "type": "video",
    "mime_type": "video/mp4",
    "uri": f"{FILES_URL}/clip123:download?alt=media",
}
INLINE_ITEM = {"type": "video", "mime_type": "video/mp4", "data": base64.b64encode(MP4).decode()}


class Sleeps:
    def __init__(self) -> None:
        self.calls: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.calls.append(seconds)


def _provider(http: FakeHttp, sleep: Sleeps | None = None) -> GoogleClipProvider:
    return GoogleClipProvider(http, api_key=KEY, model=MODEL, sleep=sleep or Sleeps())


def _clip(provider: GoogleClipProvider, tmp_path: Path, duration: int = 6) -> Path:
    return provider.generate_clip(
        description=DESCRIPTION,
        style=VisualStyle.REALISTIC,
        duration_s=duration,
        output_path=tmp_path / "clip.mp4",
    )


@pytest.mark.req("FR-20", "C-09")
def test_uri_delivery_polls_until_active_then_downloads(tmp_path: Path) -> None:
    sleeps = Sleeps()
    http = FakeHttp(
        _created(URI_ITEM),
        _ok({"name": "files/clip123", "state": "PROCESSING"}),
        _ok({"name": "files/clip123", "state": "ACTIVE"}),
        HttpResponse(200, MP4),
    )
    out = _clip(_provider(http, sleeps), tmp_path)
    assert out.read_bytes() == MP4
    create, poll1, poll2, download = http.calls
    assert (create["method"], create["url"]) == ("POST", INTERACTIONS_URL)
    assert create["headers"]["Api-Revision"] == API_REVISION
    body = json.loads(create["body"])
    assert body["model"] == MODEL
    assert body["response_format"] == {
        "type": "video",
        "aspect_ratio": "9:16",
        "resolution": "720p",
        "duration": "6s",
        "delivery": "uri",
    }
    assert body["store"] is True
    assert DESCRIPTION in body["input"]
    assert poll1["url"] == poll2["url"] == f"{FILES_URL}/clip123"
    assert download["url"] == f"{FILES_URL}/clip123:download?alt=media"
    assert all(c["headers"]["x-goog-api-key"] == KEY for c in http.calls)
    assert all(KEY not in c["url"] for c in http.calls)  # anahtar adreste gitmez (loglanmasın)
    assert len(sleeps.calls) == 1


@pytest.mark.req("FR-20")
def test_inline_video_is_written_without_polling(tmp_path: Path) -> None:
    http = FakeHttp(_created(INLINE_ITEM))
    assert _clip(_provider(http), tmp_path).read_bytes() == MP4
    assert len(http.calls) == 1


@pytest.mark.req("FR-20")
@pytest.mark.parametrize("duration", [4, 6, 8])
def test_duration_is_sent_as_whole_seconds(tmp_path: Path, duration: int) -> None:
    http = FakeHttp(_created(INLINE_ITEM))
    _clip(_provider(http), tmp_path, duration)
    assert json.loads(http.calls[0]["body"])["response_format"]["duration"] == f"{duration}s"


@pytest.mark.req("FR-20")
@pytest.mark.parametrize("duration", [3, 9, 0])
def test_duration_outside_4_to_8_seconds_is_rejected(tmp_path: Path, duration: int) -> None:
    http = FakeHttp()
    with pytest.raises(ValueError):
        _clip(_provider(http), tmp_path, duration)
    assert http.calls == []


@pytest.mark.req("FR-20")
def test_prompt_is_silent_vertical_and_text_free() -> None:
    prompt = build_clip_prompt(DESCRIPTION, VisualStyle.MINIMAL)
    assert DESCRIPTION in prompt
    lowered = prompt.lower()
    assert "no text" in lowered
    assert "no music" in lowered and "no speech" in lowered
    assert build_clip_prompt(DESCRIPTION, VisualStyle.REALISTIC) != prompt


@pytest.mark.req("FR-20")
def test_failed_file_is_invalid_output(tmp_path: Path) -> None:
    http = FakeHttp(_created(URI_ITEM), _ok({"state": "FAILED"}))
    with pytest.raises(AdapterInvalidOutput):
        _clip(_provider(http), tmp_path)
    assert not (tmp_path / "clip.mp4").exists()


@pytest.mark.req("FR-20", "FR-08")
def test_file_never_active_times_out(tmp_path: Path) -> None:
    sleeps = Sleeps()
    processing = [_ok({"state": "PROCESSING"}) for _ in range(MAX_POLLS)]
    http = FakeHttp(_created(URI_ITEM), *processing)
    with pytest.raises(AdapterTimeout):
        _clip(_provider(http, sleeps), tmp_path)
    assert len(sleeps.calls) == MAX_POLLS - 1


@pytest.mark.req("FR-20")
@pytest.mark.parametrize(
    "response",
    [
        _created({"type": "text", "text": "Üzgünüm"}),
        _ok({"steps": []}),
        HttpResponse(200, b"not json"),
        _created({"type": "video", "data": "@@@"}),
        _created({"type": "video", "data": base64.b64encode(b"not a video").decode()}),
        _created({"type": "video", "uri": "https://example.com/elsewhere.mp4"}),
    ],
)
def test_missing_or_broken_video_is_invalid_output(tmp_path: Path, response: HttpResponse) -> None:
    with pytest.raises(AdapterInvalidOutput):
        _clip(_provider(FakeHttp(response)), tmp_path)


@pytest.mark.req("FR-20", "NFR-03")
@pytest.mark.parametrize("stage", ["create", "poll", "download"])
def test_http_errors_are_unavailable_without_leaking_key(tmp_path: Path, stage: str) -> None:
    error = HttpResponse(503, b'{"error": {"message": "overloaded"}}')
    responses = {
        "create": [error],
        "poll": [_created(URI_ITEM), error],
        "download": [_created(URI_ITEM), _ok({"state": "ACTIVE"}), error],
    }[stage]
    with pytest.raises(AdapterUnavailable) as exc:
        _clip(_provider(FakeHttp(*responses)), tmp_path)
    assert KEY not in str(exc.value)


@pytest.mark.req("FR-20")
def test_downloaded_bytes_must_look_like_mp4(tmp_path: Path) -> None:
    http = FakeHttp(_created(URI_ITEM), _ok({"state": "ACTIVE"}), HttpResponse(200, b"<html>"))
    with pytest.raises(AdapterInvalidOutput):
        _clip(_provider(http), tmp_path)


@pytest.mark.req("FR-20")
def test_clip_prompt_follows_shot_details() -> None:
    assert "camera angle, lighting and colours" in build_clip_prompt("x — y", VisualStyle.MINIMAL)
