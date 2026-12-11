"""`GET /api/admin/users` (FR-14a; T15.1)."""

import pytest
from fastapi.testclient import TestClient

from app.enums import Role, UserStatus
from tests.factories import PASSWORD, add_user, auth_header

pytestmark = pytest.mark.req("FR-14")


def test_admin_lists_accounts_with_filter(client: TestClient) -> None:
    add_user(client, "admin@aivo.test", role=Role.ADMIN)
    add_user(client, "elif@kahveci.test")
    add_user(client, "kapali@isletme.test", status=UserStatus.SUSPENDED)
    h = auth_header(client, "admin@aivo.test")
    body = client.get("/api/admin/users", headers=h).json()
    assert (body["total"], body["page"], body["page_size"]) == (3, 1, 20)
    elif_ = next(i for i in body["items"] if i["email"] == "elif@kahveci.test")
    assert elif_ == {
        "id": elif_["id"],
        "email": "elif@kahveci.test",
        "role": "BUSINESS",
        "business_name": None,
        "plan": "FREE",
        "status": "ACTIVE",
        "quota_used": 0,
        "quota_limit": 10,
        "active_series": 0,
    }
    suspended = client.get("/api/admin/users?status=SUSPENDED", headers=h).json()
    assert [i["email"] for i in suspended["items"]] == ["kapali@isletme.test"]


def test_bad_filter_and_page(client: TestClient) -> None:
    add_user(client, "admin@aivo.test", role=Role.ADMIN)
    h = auth_header(client, "admin@aivo.test")
    for query in ("status=DELETED", "page=0"):
        resp = client.get(f"/api/admin/users?{query}", headers=h)
        assert (resp.status_code, resp.json()["error"]["code"]) == (400, "VALIDATION_ERROR")


def test_suspend_blocks_existing_token_and_login(client: TestClient) -> None:
    add_user(client, "admin@aivo.test", role=Role.ADMIN)
    uid = add_user(client, "elif@kahveci.test")
    h_admin = auth_header(client, "admin@aivo.test")
    h_user = auth_header(client, "elif@kahveci.test")
    resp = client.patch(f"/api/admin/users/{uid}", json={"status": "SUSPENDED"}, headers=h_admin)
    assert (resp.status_code, resp.json()["status"]) == (200, "SUSPENDED")
    resp = client.get("/api/projects", headers=h_user)
    assert (resp.status_code, resp.json()["error"]["code"]) == (403, "ACCOUNT_SUSPENDED")
    resp = client.post("/api/auth/login", json={"email": "elif@kahveci.test", "password": PASSWORD})
    assert (resp.status_code, resp.json()["error"]["code"]) == (403, "ACCOUNT_SUSPENDED")
    resp = client.patch(f"/api/admin/users/{uid}", json={"status": "ACTIVE"}, headers=h_admin)
    assert resp.json()["status"] == "ACTIVE"
    assert client.get("/api/projects", headers=h_user).status_code == 200


def test_plan_change_and_errors(client: TestClient) -> None:
    admin = add_user(client, "admin@aivo.test", role=Role.ADMIN)
    uid = add_user(client, "elif@kahveci.test")
    h = auth_header(client, "admin@aivo.test")
    body = client.patch(f"/api/admin/users/{uid}", json={"plan": "PRO"}, headers=h).json()
    assert (body["plan"], body["quota_limit"]) == ("PRO", 100)
    cases = [
        (admin, {"status": "SUSPENDED"}, 409, "CANNOT_SUSPEND_SELF"),
        (uid, {}, 400, "VALIDATION_ERROR"),
        (uid, {"plan": "GOLD"}, 400, "VALIDATION_ERROR"),
        (9999, {"plan": "PRO"}, 404, "NOT_FOUND"),
    ]
    for target, payload, code, error in cases:
        resp = client.patch(f"/api/admin/users/{target}", json=payload, headers=h)
        assert (resp.status_code, resp.json()["error"]["code"]) == (code, error)
