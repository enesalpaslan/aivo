"""T2.3 — POST /api/auth/login ve /api/auth/logout (FR-02, BR-10)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

EMAIL = "elif@kahveci.test"
PASSWORD = "GucluParola1"


@pytest.fixture
def registered(client: TestClient) -> TestClient:
    assert (
        client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD}).status_code
        == 201
    )
    return client


def _login(client: TestClient, password: str = PASSWORD, email: str = EMAIL) -> Any:
    return client.post("/api/auth/login", json={"email": email, "password": password})


@pytest.mark.req("FR-02")
def test_login_returns_token_and_user(registered: TestClient) -> None:
    resp = _login(registered)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["token"]) >= 32
    assert body["expires_at"].endswith("Z") or body["expires_at"].endswith("+00:00")
    assert body["user"]["email"] == EMAIL
    assert body["user"]["role"] == "BUSINESS"
    assert "password" not in resp.text


@pytest.mark.req("FR-02")
def test_wrong_password_and_unknown_email_same_response(registered: TestClient) -> None:
    a = _login(registered, password="YanlisParola1")
    b = _login(registered, email="yok@kahveci.test")
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()
    assert a.json()["error"]["code"] == "INVALID_CREDENTIALS"


@pytest.mark.req("BR-10")
def test_lock_after_five_failures(registered: TestClient) -> None:
    codes = [_login(registered, password="YanlisParola1").status_code for _ in range(5)]
    assert codes == [401, 401, 401, 401, 423]
    resp = _login(registered)
    assert resp.status_code == 423
    assert resp.json()["error"]["code"] == "ACCOUNT_LOCKED"


@pytest.mark.req("FR-02")
def test_missing_fields(registered: TestClient) -> None:
    resp = registered.post("/api/auth/login", json={"email": EMAIL})
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {"password": "VALIDATION_ERROR"}


@pytest.mark.req("FR-02")
def test_logout_invalidates_token(registered: TestClient) -> None:
    token = _login(registered).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert registered.post("/api/auth/logout", headers=headers).status_code == 204
    again = registered.post("/api/auth/logout", headers=headers)
    assert again.status_code == 401
    assert again.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.req("FR-02", "NFR-04")
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer "},
        {"Authorization": "Bearer yok"},
        {"Authorization": "Basic x"},
    ],
)
def test_logout_requires_valid_token(registered: TestClient, headers: dict[str, str]) -> None:
    resp = registered.post("/api/auth/logout", headers=headers)
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHENTICATED"
