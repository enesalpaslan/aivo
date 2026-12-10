"""T2.2 — POST /api/auth/register (FR-01, BR-11)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.enums import Plan, Role, UserStatus
from app.models.user import User

URL = "/api/auth/register"
GOOD = "GucluParola1"


def _user_count(client: TestClient) -> int:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        return s.scalar(select(func.count()).select_from(User)) or 0


def _register(
    client: TestClient, email: str = "elif@kahveci.test", password: str = GOOD, **extra: Any
) -> Any:
    return client.post(URL, json={"email": email, "password": password, **extra})


@pytest.mark.req("FR-01")
def test_register_creates_business_free_active(client: TestClient) -> None:
    resp = _register(client, email="Elif@Kahveci.TEST")
    assert resp.status_code == 201
    body = resp.json()
    assert body == {
        "id": body["id"],
        "email": "elif@kahveci.test",
        "role": Role.BUSINESS,
        "plan": Plan.FREE,
        "status": UserStatus.ACTIVE,
    }
    assert "password" not in resp.text and "hash" not in resp.text
    assert _user_count(client) == 1


@pytest.mark.req("FR-01")
def test_register_cannot_choose_role_or_plan(client: TestClient) -> None:
    resp = _register(client, role="ADMIN", plan="PRO", status="SUSPENDED")
    assert resp.status_code == 201
    assert (resp.json()["role"], resp.json()["plan"], resp.json()["status"]) == (
        "BUSINESS",
        "FREE",
        "ACTIVE",
    )


@pytest.mark.req("FR-01")
@pytest.mark.parametrize(
    "second", ["elif@kahveci.test", "ELIF@KAHVECI.TEST", " Elif@kahveci.test "]
)
def test_duplicate_email_case_insensitive(client: TestClient, second: str) -> None:
    assert _register(client).status_code == 201
    resp = _register(client, email=second)
    assert resp.status_code == 409
    err = resp.json()["error"]
    assert err["code"] == "EMAIL_ALREADY_EXISTS"
    assert err["fields"] == {"email": "EMAIL_ALREADY_EXISTS"}
    assert _user_count(client) == 1


@pytest.mark.req("FR-01")
@pytest.mark.parametrize(
    ("email", "status"),
    [
        ("a" * 64 + "@" + "b" * 184 + ".test", 201),  # 254
        ("a" * 64 + "@" + "b" * 185 + ".test", 400),  # 255
        ("elifkahveci.test", 400),
        ("", 400),
    ],
)
def test_email_format_and_length(client: TestClient, email: str, status: int) -> None:
    resp = _register(client, email=email)
    assert resp.status_code == status
    if status == 400:
        assert resp.json()["error"]["fields"] == {"email": "VALIDATION_ERROR"}
        assert _user_count(client) == 0


@pytest.mark.req("BR-11")
@pytest.mark.parametrize(
    ("password", "status"),
    [
        ("Abcdef1", 400),  # 7
        ("Abcdefg1", 201),  # 8
        ("A1" + "b" * 62, 201),  # 64
        ("A1" + "b" * 63, 400),  # 65
        ("abcdefg1", 400),  # büyük harf yok
        ("ABCDEFG1", 400),  # küçük harf yok
        ("Abcdefgh", 400),  # rakam yok
    ],
)
def test_password_rule(client: TestClient, password: str, status: int) -> None:
    resp = _register(client, password=password)
    assert resp.status_code == status
    if status == 400:
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        assert err["fields"] == {"password": "VALIDATION_ERROR"}
        assert _user_count(client) == 0


@pytest.mark.req("FR-01")
def test_all_invalid_fields_reported_together(client: TestClient) -> None:
    resp = _register(client, email="gecersiz", password="zayif")
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {
        "email": "VALIDATION_ERROR",
        "password": "VALIDATION_ERROR",
    }


@pytest.mark.req("FR-01")
@pytest.mark.parametrize(
    ("payload", "fields"),
    [
        ({}, {"email": "VALIDATION_ERROR", "password": "VALIDATION_ERROR"}),
        ({"email": "elif@kahveci.test"}, {"password": "VALIDATION_ERROR"}),
        ({"email": 5, "password": GOOD}, {"email": "VALIDATION_ERROR"}),
    ],
)
def test_missing_or_wrong_type_fields(
    client: TestClient, payload: dict[str, Any], fields: dict[str, str]
) -> None:
    resp = client.post(URL, json=payload)
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == fields
    assert _user_count(client) == 0


@pytest.mark.req("NFR-03")
def test_password_not_logged_or_echoed(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    resp = _register(client, password="zayif")
    assert "zayif" not in resp.text
    assert "zayif" not in caplog.text
