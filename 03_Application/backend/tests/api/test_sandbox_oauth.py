"""T4.6 — Sandbox platformunun sahte onay sayfası (FR-04a)."""

from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from app.adapters.sandbox.publisher import parse_code
from app.enums import Platform

AUTH = "/api/sandbox/oauth/authorize"
DECISION = "/api/sandbox/oauth/decision"
BASE = {"platform": "TIKTOK", "state": "abc123", "redirect_uri": "/api/social-accounts/callback"}


@pytest.mark.req("FR-04")
def test_consent_page_shows_platform_and_buttons(client: TestClient) -> None:
    resp = client.get(AUTH, params=BASE)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")
    assert "TikTok" in resp.text
    assert "İzin ver" in resp.text
    assert "Reddet" in resp.text
    assert 'value="abc123"' in resp.text


@pytest.mark.req("FR-04")
def test_consent_page_suggests_distinct_handle_per_request(client: TestClient) -> None:
    """D-008: herkese aynı örnek ad önerilince ikinci AIVO hesabı bağlanamıyordu."""

    def suggested(state: str) -> str:
        page = client.get(AUTH, params={**BASE, "state": state}).text
        return page.split('id="handle" name="handle" value="', 1)[1].split('"', 1)[0]

    first, second = suggested("state-a"), suggested("state-b")
    assert first != second
    assert first == suggested("state-a")  # aynı istek → aynı öneri (deterministik)
    assert all(h.startswith("deneme_") and len(h) == 11 for h in (first, second))


@pytest.mark.req("FR-04", "NFR-04")
def test_consent_page_escapes_input(client: TestClient) -> None:
    resp = client.get(AUTH, params={**BASE, "state": '"><script>alert(1)</script>'})
    assert "<script>alert(1)" not in resp.text
    assert "&lt;script&gt;" in resp.text


@pytest.mark.req("FR-04")
def test_allow_redirects_with_code_and_state(client: TestClient) -> None:
    resp = client.get(
        DECISION,
        params={**BASE, "decision": "allow", "handle": "elif_kahve"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    target = urlsplit(resp.headers["location"])
    assert target.path == "/api/social-accounts/callback"
    query = parse_qs(target.query)
    assert query["state"] == ["abc123"]
    assert parse_code(query["code"][0]) == (Platform.TIKTOK, "elif_kahve")


@pytest.mark.req("FR-04")
def test_deny_redirects_with_error(client: TestClient) -> None:
    resp = client.get(DECISION, params={**BASE, "decision": "deny"}, follow_redirects=False)
    query = parse_qs(urlsplit(resp.headers["location"]).query)
    assert query == {"error": ["access_denied"], "state": ["abc123"]}


@pytest.mark.req("FR-04")
def test_redirect_keeps_existing_query(client: TestClient) -> None:
    resp = client.get(
        DECISION,
        params={**BASE, "redirect_uri": "/cb?x=1", "decision": "deny"},
        follow_redirects=False,
    )
    assert resp.headers["location"].startswith("/cb?x=1&error=access_denied")


@pytest.mark.req("FR-04", "NFR-04")
@pytest.mark.parametrize(
    "uri", ["https://evil.test/cb", "//evil.test/cb", "/\\evil.test", "cb", ""]
)
@pytest.mark.parametrize("path", [AUTH, DECISION])
def test_open_redirect_rejected(client: TestClient, uri: str, path: str) -> None:
    resp = client.get(
        path, params={**BASE, "redirect_uri": uri, "decision": "allow"}, follow_redirects=False
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {"redirect_uri": "VALIDATION_ERROR"}


@pytest.mark.req("FR-04")
@pytest.mark.parametrize("handle", ["Büyük", "a b", ""])
def test_invalid_handle_rejected(client: TestClient, handle: str) -> None:
    resp = client.get(
        DECISION, params={**BASE, "decision": "allow", "handle": handle}, follow_redirects=False
    )
    assert resp.status_code == 400


@pytest.mark.req("FR-04")
@pytest.mark.parametrize(
    "change", [{"platform": "FACEBOOK"}, {"decision": "maybe"}, {"state": "s" * 201}]
)
def test_bad_parameters(client: TestClient, change: dict[str, str]) -> None:
    resp = client.get(DECISION, params={**BASE, "decision": "allow", **change})
    assert resp.status_code == 400
