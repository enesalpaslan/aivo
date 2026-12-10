"""T5.3 — POST /api/projects/{id}/script (FR-06a–d, BR-13, NFR-04b) — gerçek mock adaptörle."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.adapters.base import AdapterKind
from app.adapters.factory import AdapterFactory
from app.config import TextFault
from tests.api.test_brand_profile import MODA
from tests.api.test_projects_create import BODY
from tests.factories import add_user, auth_header


def _login(client: TestClient, email: str) -> dict[str, str]:
    add_user(client, email)
    headers = auth_header(client, email)
    assert client.put("/api/brand-profile", json=MODA, headers=headers).status_code == 200
    return headers


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    return _login(client, "elif@kahveci.test")


@pytest.fixture
def project(client: TestClient, elif_: dict[str, str]) -> dict[str, Any]:
    resp = client.post("/api/projects", json=BODY, headers=elif_)
    assert resp.status_code == 201
    return resp.json()


def _faults(client: TestClient) -> Any:
    factory: AdapterFactory = client.app.state.adapters  # type: ignore[attr-defined]
    return factory.faults


@pytest.mark.req("FR-06")
def test_generate_script(
    client: TestClient, elif_: dict[str, str], project: dict[str, Any]
) -> None:
    resp = client.post(f"/api/projects/{project['id']}/script", headers=elif_)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "SCRIPT_READY"
    assert body["script_title"] == "Kış için sıcak çikolata tarifimiz"
    assert 3 <= len(body["scenes"]) <= 8
    assert [s["position"] for s in body["scenes"]] == list(range(1, len(body["scenes"]) + 1))


@pytest.mark.req("FR-06", "NFR-05")
@pytest.mark.parametrize(
    ("fault", "status", "code"),
    [
        (TextFault.TIMEOUT, 503, "AI_SERVICE_UNAVAILABLE"),  # AC-04.4
        (TextFault.SERVER_ERROR, 503, "AI_SERVICE_UNAVAILABLE"),
        (TextFault.INVALID_OUTPUT, 502, "AI_INVALID_OUTPUT"),  # AC-04.5
        (TextFault.BANNED_WORD, 502, "AI_INVALID_OUTPUT"),  # AC-12.6
    ],
)
def test_faults_leave_project_draft(
    client: TestClient,
    elif_: dict[str, str],
    project: dict[str, Any],
    fault: TextFault,
    status: int,
    code: str,
) -> None:
    _faults(client).set_text(AdapterKind.SCRIPT, fault)
    resp = client.post(f"/api/projects/{project['id']}/script", headers=elif_)
    assert resp.status_code == status
    assert resp.json()["error"]["code"] == code
    _faults(client).reset()
    after = client.post(f"/api/projects/{project['id']}/script", headers=elif_).json()
    assert after["status"] == "SCRIPT_READY"  # önceki deneme projeyi değiştirmedi, akış sürer


@pytest.mark.req("NFR-04")
def test_other_users_project_is_404(client: TestClient, project: dict[str, Any]) -> None:
    other = _login(client, "ayse@butik.test")
    resp = client.post(f"/api/projects/{project['id']}/script", headers=other)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.req("NFR-04")
def test_missing_project_is_404(client: TestClient, elif_: dict[str, str]) -> None:
    assert client.post("/api/projects/999/script", headers=elif_).status_code == 404
