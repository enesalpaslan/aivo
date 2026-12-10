"""T5.5 — PUT /api/projects/{id}/script (FR-07a–c, BR-13)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.enums import ProjectStatus
from app.models.project import VideoProject
from tests.api.test_projects_create import BODY
from tests.api.test_projects_script import _login


def scene(i: int) -> dict[str, str]:
    return {"narration": f"Sahne {i} anlatımı", "visual_description": f"Görsel {i}"}


EDIT: dict[str, Any] = {"title": "Düzenlenmiş başlık", "scenes": [scene(i) for i in (1, 2, 3, 4)]}


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    return _login(client, "elif@kahveci.test")


@pytest.fixture
def project(client: TestClient, elif_: dict[str, str]) -> dict[str, Any]:
    p = client.post("/api/projects", json=BODY, headers=elif_).json()
    resp = client.post(f"/api/projects/{p['id']}/script", headers=elif_)
    assert resp.json()["status"] == "SCRIPT_READY"
    return resp.json()


def url(project: dict[str, Any]) -> str:
    return f"/api/projects/{project['id']}/script"


def _update(client: TestClient, project_id: int, **values: Any) -> None:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        p = s.get_one(VideoProject, project_id)
        for k, v in values.items():
            setattr(p, k, v)
        s.commit()


def _get(client: TestClient, project_id: int) -> VideoProject:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        p = s.get_one(VideoProject, project_id)
        _ = p.scenes
        s.expunge_all()
        return p


@pytest.mark.req("FR-07")
def test_edit_add_remove_reorder(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any]
) -> None:
    body = {"title": "Yeni başlık", "scenes": [scene(3), scene(1), scene(9)]}
    resp = client.put(url(project), json=body, headers=elif_)
    assert resp.status_code == 200, resp.text
    out = resp.json()
    assert out["status"] == "SCRIPT_READY"
    assert out["script_title"] == "Yeni başlık"
    assert [s["narration"] for s in out["scenes"]] == [
        "Sahne 3 anlatımı",
        "Sahne 1 anlatımı",
        "Sahne 9 anlatımı",
    ]
    assert [s["position"] for s in out["scenes"]] == [1, 2, 3]


@pytest.mark.req("FR-07")
@pytest.mark.parametrize("status", [ProjectStatus.RENDERED, ProjectStatus.RENDER_FAILED])
def test_rendered_or_failed_returns_to_script_ready(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any], status: ProjectStatus
) -> None:
    _update(client, project["id"], status=status, video_path="media/v.mp4", video_duration=44.8)
    resp = client.put(url(project), json=EDIT, headers=elif_)
    assert resp.status_code == 200
    assert resp.json()["status"] == "SCRIPT_READY"
    assert resp.json()["video_duration"] is None
    assert _get(client, project["id"]).video_path is None  # FR-07c: eski video geçersiz


@pytest.mark.req("FR-07")
@pytest.mark.parametrize("status", [ProjectStatus.DRAFT, ProjectStatus.RENDERING])
def test_draft_and_rendering_rejected(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any], status: ProjectStatus
) -> None:
    _update(client, project["id"], status=status)
    resp = client.put(url(project), json=EDIT, headers=elif_)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-07", "BR-13")
@pytest.mark.parametrize(
    ("body", "code", "fields"),
    [
        ({**EDIT, "scenes": EDIT["scenes"][:2]}, "VALIDATION_ERROR", {"scenes"}),
        ({**EDIT, "title": ""}, "VALIDATION_ERROR", {"title"}),
        ({**EDIT, "title": "Ucuz kahve"}, "BRAND_WORD_VIOLATION", {"title"}),
        (
            {**EDIT, "scenes": [*EDIT["scenes"][:3], {**scene(4), "narration": "en ucuzu"}]},
            "BRAND_WORD_VIOLATION",
            {"scenes.4.narration"},
        ),
    ],
)
def test_invalid_edit_leaves_script_unchanged(
    client: TestClient,
    elif_: dict[str, str],
    project: dict[str, Any],
    body: dict[str, Any],
    code: str,
    fields: set[str],
) -> None:
    _update(client, project["id"], status=ProjectStatus.RENDERED, video_path="media/v.mp4")
    resp = client.put(url(project), json=body, headers=elif_)
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == code
    assert set(resp.json()["error"]["fields"]) == fields
    after = _get(client, project["id"])
    assert after.status is ProjectStatus.RENDERED
    assert after.video_path == "media/v.mp4"
    assert after.script_title == project["script_title"]
    assert [s.narration for s in after.scenes] == [s["narration"] for s in project["scenes"]]


@pytest.mark.req("NFR-04")
def test_other_users_project_404(client: TestClient, project: dict[str, Any]) -> None:
    other = _login(client, "ayse@butik.test")
    assert client.put(url(project), json=EDIT, headers=other).status_code == 404
