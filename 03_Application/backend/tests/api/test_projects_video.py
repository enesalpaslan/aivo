"""T6.3 — GET /api/projects/{id}/video (FR-08, NFR-04)."""
# ruff: noqa: F811  (fikstürler test_projects_render'dan içe aktarılıyor)

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.api.test_projects_render import _drain, elif_, ready  # noqa: F401  (fikstürler)
from tests.api.test_projects_script import _login


@pytest.fixture
def rendered(client: TestClient, elif_: dict[str, str], ready: dict[str, Any]) -> dict[str, Any]:
    assert client.post(f"/api/projects/{ready['id']}/render", headers=elif_).status_code == 202
    _drain(client)
    return client.get(f"/api/projects/{ready['id']}", headers=elif_).json()


def _media(client: TestClient) -> Path:
    return Path(client.app.state.settings.media_dir)  # type: ignore[attr-defined]


@pytest.mark.req("FR-08")
def test_full_video(client: TestClient, elif_: dict[str, str], rendered: dict[str, Any]) -> None:
    resp = client.get(f"/api/projects/{rendered['id']}/video", headers=elif_)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "video/mp4"
    assert resp.headers["accept-ranges"] == "bytes"
    assert resp.content[4:8] == b"ftyp"  # MP4 imzası
    assert f"aivo_proje_{rendered['id']}.mp4" in resp.headers["content-disposition"]
    # D-011: yeniden oluşturulan video aynı adreste; tarayıcı eskisini önbellekten vermesin
    assert resp.headers["cache-control"] == "private, no-cache"


@pytest.mark.req("FR-08")
def test_range_request(client: TestClient, elif_: dict[str, str], rendered: dict[str, Any]) -> None:
    url = f"/api/projects/{rendered['id']}/video"
    total = len(client.get(url, headers=elif_).content)
    resp = client.get(url, headers={**elif_, "Range": "bytes=0-99"})
    assert resp.status_code == 206
    assert len(resp.content) == 100
    assert resp.headers["content-range"] == f"bytes 0-99/{total}"


@pytest.mark.req("FR-08")
def test_not_rendered_is_409(
    client: TestClient, elif_: dict[str, str], ready: dict[str, Any]
) -> None:
    resp = client.get(f"/api/projects/{ready['id']}/video", headers=elif_)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "VIDEO_NOT_RENDERED"


@pytest.mark.req("FR-08")
def test_missing_file_is_404(
    client: TestClient, elif_: dict[str, str], rendered: dict[str, Any]
) -> None:
    for f in (_media(client) / "videos").rglob("*.mp4"):
        f.unlink()
    resp = client.get(f"/api/projects/{rendered['id']}/video", headers=elif_)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.req("FR-08", "NFR-04")
def test_path_outside_media_is_404(
    client: TestClient, elif_: dict[str, str], rendered: dict[str, Any], tmp_path: Path
) -> None:
    secret = tmp_path / "gizli.mp4"
    secret.write_bytes(b"x")
    from app.models import VideoProject

    with client.app.state.session_factory() as s:  # type: ignore[attr-defined]
        s.get_one(VideoProject, rendered["id"]).video_path = "../gizli.mp4"
        s.commit()
    assert client.get(f"/api/projects/{rendered['id']}/video", headers=elif_).status_code == 404


@pytest.mark.req("FR-08", "NFR-04")
def test_other_users_video_is_404(client: TestClient, rendered: dict[str, Any]) -> None:
    other = _login(client, "ayse@butik.test")
    assert client.get(f"/api/projects/{rendered['id']}/video", headers=other).status_code == 404


# --- Instagram için imzalı, oturumsuz video bağlantısı (FR-22c, K-109) -------------


def _signer(client: TestClient) -> Any:
    from app.media_links import MediaLinkSigner

    app = client.app
    return MediaLinkSigner.from_settings(app.state.settings, app.state.clock)  # type: ignore[attr-defined]


@pytest.mark.req("FR-22")
def test_public_signed_video_link(
    client: TestClient, elif_: dict[str, str], rendered: dict[str, Any]
) -> None:
    from app.models.project import VideoProject

    with client.app.state.session_factory() as s:  # type: ignore[attr-defined]
        video_path = s.get_one(VideoProject, rendered["id"]).video_path
    resp = client.get(f"/api/public/media/{_signer(client).sign(video_path)}")
    assert resp.status_code == 200 and resp.headers["content-type"] == "video/mp4"
    assert resp.content[4:8] == b"ftyp"
    assert resp.headers["cache-control"] == "no-store"


@pytest.mark.req("FR-22")
@pytest.mark.parametrize("path", ["../.env", "yok.mp4", "/etc/hosts"])
def test_public_signed_link_cannot_leave_media_dir(client: TestClient, path: str) -> None:
    assert client.get(f"/api/public/media/{_signer(client).sign(path)}").status_code == 404


@pytest.mark.req("FR-22")
def test_public_link_with_bad_signature_is_404(client: TestClient) -> None:
    assert client.get("/api/public/media/sahte.1.imza").status_code == 404
