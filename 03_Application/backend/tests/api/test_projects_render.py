"""T6.2 — POST /api/projects/{id}/render + arka plan işi, gerçek mock TTS/görsel ve FFmpeg."""

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.adapters.base import AdapterKind
from app.config import TextFault
from app.enums import NotificationType
from app.models import Notification
from tests.api.test_projects_create import BODY
from tests.api.test_projects_script import _faults, _login


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    return _login(client, "elif@kahveci.test")


@pytest.fixture
def ready(client: TestClient, elif_: dict[str, str]) -> dict[str, Any]:
    project = client.post("/api/projects", json=BODY, headers=elif_).json()
    resp = client.post(f"/api/projects/{project['id']}/script", headers=elif_)
    assert resp.status_code == 200
    return resp.json()


def _drain(client: TestClient) -> None:
    client.app.state.jobs.drain()  # type: ignore[attr-defined]


@pytest.mark.req("FR-08", "FR-13", "BR-03")
def test_render_end_to_end(
    client: TestClient, elif_: dict[str, str], ready: dict[str, Any]
) -> None:
    pid = ready["id"]
    resp = client.post(f"/api/projects/{pid}/render", headers=elif_)
    assert resp.status_code == 202
    assert resp.json()["status"] == "RENDERING"
    assert client.get("/api/me/quota", headers=elif_).json()["used"] == 1

    _drain(client)
    body = client.get(f"/api/projects/{pid}", headers=elif_).json()
    assert body["status"] == "RENDERED"
    assert body["render_error"] is None
    # 0,4 sn/kelime mock TTS → sahne süreleri toplamı; gerçek süre ffprobe ile (FR-08e)
    assert body["video_duration"] == pytest.approx(round(body["video_duration"], 1))
    assert body["video_duration"] > 0

    settings = client.app.state.settings  # type: ignore[attr-defined]
    videos = list(Path(settings.media_dir, "videos").rglob("*.mp4"))
    assert len(videos) == 1
    probe = json.loads(
        subprocess.run(  # noqa: S603
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(videos[0])],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    streams = {s["codec_type"]: s for s in probe["streams"]}
    assert streams["video"]["codec_name"] == "h264"
    assert (streams["video"]["width"], streams["video"]["height"]) == (1080, 1920)
    assert streams["video"]["r_frame_rate"] == "30/1"
    assert streams["audio"]["codec_name"] == "aac"

    with client.app.state.session_factory() as s:  # type: ignore[attr-defined]
        notes = [(n.type, n.related_id) for n in s.scalars(select(Notification))]
    assert notes == [(NotificationType.RENDER_SUCCEEDED, pid)]


@pytest.mark.req("FR-08", "BR-03")
def test_render_tts_fault_fails_project(
    client: TestClient, elif_: dict[str, str], ready: dict[str, Any]
) -> None:
    _faults(client).set_text(AdapterKind.SPEECH, TextFault.INVALID_OUTPUT)
    pid = ready["id"]
    client.post(f"/api/projects/{pid}/render", headers=elif_)
    _drain(client)
    body = client.get(f"/api/projects/{pid}", headers=elif_).json()
    assert (body["status"], body["render_error"]) == ("RENDER_FAILED", "TTS_FAILED")
    assert client.get("/api/me/quota", headers=elif_).json()["used"] == 0


@pytest.mark.req("FR-08")
def test_render_draft_project_rejected(client: TestClient, elif_: dict[str, str]) -> None:
    project = client.post("/api/projects", json=BODY, headers=elif_).json()
    resp = client.post(f"/api/projects/{project['id']}/render", headers=elif_)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-08", "NFR-04")
def test_render_other_users_project_404(client: TestClient, ready: dict[str, Any]) -> None:
    other = _login(client, "ayse@butik.test")
    assert client.post(f"/api/projects/{ready['id']}/render", headers=other).status_code == 404
