"""T5.4 — POST /api/projects/{id}/script/manual (FR-06e, BR-13)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.enums import ProjectStatus
from app.models.project import VideoProject
from tests.api.test_projects_create import BODY
from tests.api.test_projects_script import _login

# AC-04.6: 4 paragraf, toplam 400 karakter
_P = "Kış geldi, menümüz yenilendi. "
FOUR = "\n\n".join(_P + "a" * (n - len(_P)) for n in (98, 98, 98, 100))


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    return _login(client, "elif@kahveci.test")


@pytest.fixture
def project(client: TestClient, elif_: dict[str, str]) -> dict[str, Any]:
    return client.post("/api/projects", json=BODY, headers=elif_).json()


def url(project: dict[str, Any]) -> str:
    return f"/api/projects/{project['id']}/script/manual"


def _set_status(client: TestClient, project_id: int, status: ProjectStatus) -> None:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        s.get_one(VideoProject, project_id).status = status
        s.commit()


@pytest.mark.req("FR-06")
def test_four_paragraphs_become_four_scenes(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any]
) -> None:
    assert len(FOUR) == 400
    resp = client.post(url(project), json={"title": "Kış menüsü", "text": FOUR}, headers=elif_)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "SCRIPT_READY"
    assert body["script_title"] == "Kış menüsü"
    assert len(body["scenes"]) == 4
    assert body["scenes"][3]["visual_description"] == body["scenes"][3]["narration"]


@pytest.mark.req("FR-06")
def test_two_paragraphs_rejected_and_project_unchanged(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any]
) -> None:
    text = "\n\n".join(["a" * 40, "b" * 40])
    resp = client.post(url(project), json={"title": "Kış", "text": text}, headers=elif_)
    assert resp.status_code == 400
    assert resp.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": resp.json()["error"]["message"],
        "fields": {"text": "VALIDATION_ERROR"},
    }
    detail = client.post(f"/api/projects/{project['id']}/script", headers=elif_)  # akış sürer
    assert detail.json()["status"] == "SCRIPT_READY"


@pytest.mark.req("BR-13")
def test_banned_word_rejected(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any]
) -> None:
    text = FOUR.replace("Kış geldi", "Kahvelerimiz artık daha ucuza", 1)
    resp = client.post(url(project), json={"title": "Kış menüsü", "text": text}, headers=elif_)
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "BRAND_WORD_VIOLATION"
    assert err["fields"] == {"text": "BRAND_WORD_VIOLATION"}


@pytest.mark.req("FR-06")
def test_replaces_previous_script_in_script_ready(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any]
) -> None:
    client.post(f"/api/projects/{project['id']}/script", headers=elif_)
    text = "\n\n".join(["birinci paragraf metni"] * 3)
    resp = client.post(url(project), json={"title": "Yeni", "text": text}, headers=elif_)
    assert resp.status_code == 200
    assert resp.json()["script_title"] == "Yeni"
    assert len(resp.json()["scenes"]) == 3


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(
    "status", [ProjectStatus.RENDERING, ProjectStatus.RENDERED, ProjectStatus.RENDER_FAILED]
)
def test_wrong_state(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any], status: ProjectStatus
) -> None:
    _set_status(client, project["id"], status)
    resp = client.post(url(project), json={"title": "Kış", "text": FOUR}, headers=elif_)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "PROJECT_STATE_INVALID"


@pytest.mark.req("NFR-04")
def test_other_users_project_404(client: TestClient, project: dict[str, Any]) -> None:
    other = _login(client, "ayse@butik.test")
    resp = client.post(url(project), json={"title": "Kış", "text": FOUR}, headers=other)
    assert resp.status_code == 404
