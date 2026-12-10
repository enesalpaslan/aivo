"""T7.2 — POST /captions/generate, PUT /captions/{platform} (FR-09) — gerçek mock adaptörle."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.adapters.base import AdapterKind
from app.config import TextFault
from tests.api.test_projects_create import BODY
from tests.api.test_projects_script import _faults, _login


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    return _login(client, "elif@kahveci.test")


@pytest.fixture
def ready(client: TestClient, elif_: dict[str, str]) -> dict[str, Any]:
    project = client.post("/api/projects", json=BODY, headers=elif_).json()
    return client.post(f"/api/projects/{project['id']}/script", headers=elif_).json()


@pytest.mark.req("FR-09", "BR-07")
def test_generate_with_mock(
    client: TestClient, elif_: dict[str, str], ready: dict[str, Any]
) -> None:
    resp = client.post(f"/api/projects/{ready['id']}/captions/generate", headers=elif_)
    assert resp.status_code == 200
    caps = {c["platform"]: c for c in resp.json()["captions"]}
    assert set(caps) == set(BODY["target_platforms"])
    for c in caps.values():
        assert c["text"]
        assert all(t.startswith("#") for t in c["hashtags"])
    again = client.get(f"/api/projects/{ready['id']}", headers=elif_).json()
    assert again["captions"] == resp.json()["captions"]


@pytest.mark.req("FR-09")
def test_generate_ai_unavailable_keeps_captions(
    client: TestClient, elif_: dict[str, str], ready: dict[str, Any]
) -> None:
    pid = ready["id"]
    first = client.post(f"/api/projects/{pid}/captions/generate", headers=elif_).json()["captions"]
    _faults(client).set_text(AdapterKind.CAPTION, TextFault.TIMEOUT)
    resp = client.post(f"/api/projects/{pid}/captions/generate", headers=elif_)
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "AI_SERVICE_UNAVAILABLE"
    assert client.get(f"/api/projects/{pid}", headers=elif_).json()["captions"] == first


@pytest.mark.req("FR-09", "BR-07", "BR-13")
def test_save_flow(client: TestClient, elif_: dict[str, str], ready: dict[str, Any]) -> None:
    pid = ready["id"]
    platform = BODY["target_platforms"][0]
    url = f"/api/projects/{pid}/captions/{platform}"
    bad = client.put(url, json={"text": "Kahve", "hashtags": ["#Kahve", "#kahve"]}, headers=elif_)
    assert bad.status_code == 400
    assert bad.json()["error"] == {
        "code": "CAPTION_INVALID",
        "message": bad.json()["error"]["message"],
        "fields": {"hashtags.1": "CAPTION_INVALID"},
    }
    banned = client.put(url, json={"text": "En ucuz kahve", "hashtags": []}, headers=elif_)
    assert banned.status_code == 400
    assert banned.json()["error"]["code"] == "BRAND_WORD_VIOLATION"
    ok = client.put(url, json={"text": "Kış menümüz hazır", "hashtags": ["#kahve"]}, headers=elif_)
    assert ok.status_code == 200
    saved = client.get(f"/api/projects/{pid}", headers=elif_).json()["captions"]
    assert saved == [{"platform": platform, "text": "Kış menümüz hazır", "hashtags": ["#kahve"]}]


@pytest.mark.req("FR-09")
def test_draft_project_rejected(client: TestClient, elif_: dict[str, str]) -> None:
    project = client.post("/api/projects", json=BODY, headers=elif_).json()
    resp = client.post(f"/api/projects/{project['id']}/captions/generate", headers=elif_)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-09", "NFR-04")
def test_other_users_project_404(client: TestClient, ready: dict[str, Any]) -> None:
    other = _login(client, "ayse@butik.test")
    pid = ready["id"]
    assert client.post(f"/api/projects/{pid}/captions/generate", headers=other).status_code == 404
    put = client.put(f"/api/projects/{pid}/captions/TIKTOK", json={"text": "a"}, headers=other)
    assert put.status_code == 404
