"""NFR-04 erişim matrisi: gerçek uygulamadaki **tüm** korumalı uç noktalar.

Uç nokta listesi OpenAPI şemasından okunur; yeni bir uç nokta eklendiğinde
ROLES tablosuna yazılmadıkça `test_every_route_is_classified` kırmızı olur.
Her korumalı uç nokta için: belirteçsiz → 401, yanlış rol → 403, doğru rol → 401/403 değil.
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.enums import Role
from tests.factories import add_user, auth_header

PUBLIC = {
    ("GET", "/api/health"),
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
    # Sandbox platformunun sahte onay sayfası: platformun sayfasıdır, AIVO oturumu istemez (T4.6)
    ("GET", "/api/sandbox/oauth/authorize"),
    ("GET", "/api/sandbox/oauth/decision"),
}
BOTH = frozenset({Role.BUSINESS, Role.ADMIN})
ROLES: dict[tuple[str, str], frozenset[Role]] = {
    ("POST", "/api/auth/logout"): BOTH,
    ("GET", "/api/auth/me"): BOTH,
    ("GET", "/api/brand-profile"): frozenset({Role.BUSINESS}),
    ("PUT", "/api/brand-profile"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects"): frozenset({Role.BUSINESS}),
    ("GET", "/api/projects"): frozenset({Role.BUSINESS}),
    ("GET", "/api/me/quota"): frozenset({Role.BUSINESS}),
    ("GET", "/api/social-accounts"): frozenset({Role.BUSINESS}),
    ("POST", "/api/social-accounts/connect"): frozenset({Role.BUSINESS}),
    ("GET", "/api/social-accounts/callback"): frozenset({Role.BUSINESS}),
    ("DELETE", "/api/social-accounts/{account_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series/{series_id}"): frozenset({Role.BUSINESS}),
    ("PATCH", "/api/series/{series_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/activate"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/pause"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/stop"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series/{series_id}/runs"): frozenset({Role.BUSINESS}),
    ("GET", "/api/notifications"): frozenset({Role.BUSINESS}),
    ("GET", "/api/admin/users"): frozenset({Role.ADMIN}),
    ("PATCH", "/api/admin/users/{user_id}"): frozenset({Role.ADMIN}),
    ("POST", "/api/notifications/{notification_id}/read"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series/{series_id}/topics"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/topics"): frozenset({Role.BUSINESS}),
    ("PATCH", "/api/series/{series_id}/topics/{topic_id}"): frozenset({Role.BUSINESS}),
    ("DELETE", "/api/series/{series_id}/topics/{topic_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/topics/suggest"): frozenset({Role.BUSINESS}),
    ("GET", "/api/posts"): frozenset({Role.BUSINESS}),
    ("GET", "/api/posts/{post_id}"): frozenset({Role.BUSINESS}),
    ("PATCH", "/api/posts/{post_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts/{post_id}/cancel"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts/{post_id}/approve"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts/{post_id}/reject"): frozenset({Role.BUSINESS}),
    ("GET", "/api/projects/{project_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/script"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/script/manual"): frozenset({Role.BUSINESS}),
    ("PUT", "/api/projects/{project_id}/script"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/render"): frozenset({Role.BUSINESS}),
    ("GET", "/api/projects/{project_id}/video"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/captions/generate"): frozenset({Role.BUSINESS}),
    ("PUT", "/api/projects/{project_id}/captions/{platform}"): frozenset({Role.BUSINESS}),
}
EMAILS = {Role.BUSINESS: "elif@kahveci.test", Role.ADMIN: "admin@aivo.test"}


def _url(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "1", path)


@pytest.mark.req("NFR-04", "FR-03")
def test_every_route_is_classified(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    actual = {(m.upper(), p) for p, ops in paths.items() for m in ops}
    assert actual == PUBLIC | set(ROLES), "Yeni uç noktayı PUBLIC veya ROLES tablosuna ekleyin"


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(("method", "path"), sorted(ROLES))
def test_without_token_is_401(client: TestClient, method: str, path: str) -> None:
    resp = client.request(method, _url(path))
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.req("NFR-04", "FR-03")
@pytest.mark.parametrize(
    ("method", "path", "role"),
    [(m, p, r) for (m, p), allowed in sorted(ROLES.items()) for r in Role],
)
def test_role_matrix(client: TestClient, method: str, path: str, role: Role) -> None:
    add_user(client, EMAILS[role], role=role)
    resp = client.request(method, _url(path), headers=auth_header(client, EMAILS[role]))
    if role in ROLES[(method, path)]:
        assert resp.status_code not in (401, 403), resp.text
    else:
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "FORBIDDEN"
