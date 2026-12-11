"""`GET /api/notifications`, `POST /api/notifications/{id}/read` (FR-13b, c; T14.1)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.enums import NotificationType
from app.models.notification import Notification
from tests.factories import add_user, auth_header

pytestmark = pytest.mark.req("FR-13")
T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)


def _add(c: TestClient, user_id: int, kind: NotificationType, related: int, minute: int) -> int:
    with c.app.state.session_factory() as s:  # type: ignore[attr-defined]
        n = Notification(
            user_id=user_id,
            type=kind,
            related_id=related,
            created_at=T0 + timedelta(minutes=minute),
            read_at=None,
        )
        s.add(n)
        s.commit()
        return n.id


def test_empty(client: TestClient) -> None:
    add_user(client, "elif@kahveci.test")
    resp = client.get("/api/notifications", headers=auth_header(client, "elif@kahveci.test"))
    assert resp.json() == {"items": [], "unread_count": 0, "page": 1, "page_size": 20, "total": 0}


def test_list_newest_first_with_kind_and_unread(client: TestClient) -> None:
    uid = add_user(client, "elif@kahveci.test")
    other = add_user(client, "baska@isletme.test")
    a = _add(client, uid, NotificationType.RENDER_SUCCEEDED, 7, 0)
    b = _add(client, uid, NotificationType.APPROVAL_REQUIRED, 11, 5)
    c = _add(client, uid, NotificationType.SERIES_PAUSED_BY_SYSTEM, 3, 9)
    _add(client, other, NotificationType.POST_FAILED, 99, 10)  # başkasınınki görünmez
    body = client.get("/api/notifications", headers=auth_header(client, "elif@kahveci.test")).json()
    assert [(i["id"], i["related_kind"], i["related_id"]) for i in body["items"]] == [
        (c, "series", 3),
        (b, "post", 11),
        (a, "project", 7),
    ]
    assert (body["unread_count"], body["total"]) == (3, 3)
    assert body["items"][0]["read_at"] is None


def test_pagination_20(client: TestClient) -> None:
    uid = add_user(client, "elif@kahveci.test")
    for i in range(21):
        _add(client, uid, NotificationType.POST_PUBLISHED, i, i)
    h = auth_header(client, "elif@kahveci.test")
    first = client.get("/api/notifications", headers=h).json()
    second = client.get("/api/notifications?page=2", headers=h).json()
    assert (len(first["items"]), len(second["items"]), first["total"]) == (20, 1, 21)
    assert second["items"][0]["related_id"] == 0
    assert client.get("/api/notifications?page=0", headers=h).status_code == 400


def test_mark_read(client: TestClient) -> None:
    uid = add_user(client, "elif@kahveci.test")
    nid = _add(client, uid, NotificationType.POST_EXPIRED, 11, 0)
    keep = _add(client, uid, NotificationType.POST_EXPIRED, 12, 1)
    h = auth_header(client, "elif@kahveci.test")
    before = client.app.state.clock.now()  # type: ignore[attr-defined]
    resp = client.post(f"/api/notifications/{nid}/read", headers=h)
    assert resp.status_code == 200
    first_read = resp.json()["read_at"]
    assert datetime.fromisoformat(first_read).replace(tzinfo=UTC) >= before
    again = client.post(f"/api/notifications/{nid}/read", headers=h).json()
    assert again["read_at"] == first_read  # okunmuşun zamanı değişmez
    body = client.get("/api/notifications", headers=h).json()
    assert body["unread_count"] == 1
    assert [i["id"] for i in body["items"] if i["read_at"] is None] == [keep]


@pytest.mark.req("NFR-04")
def test_mark_read_other_or_missing_is_404(client: TestClient) -> None:
    add_user(client, "elif@kahveci.test")
    other = add_user(client, "baska@isletme.test")
    nid = _add(client, other, NotificationType.POST_FAILED, 1, 0)
    h = auth_header(client, "elif@kahveci.test")
    for path in (f"/api/notifications/{nid}/read", "/api/notifications/9999/read"):
        resp = client.post(path, headers=h)
        assert (resp.status_code, resp.json()["error"]["code"]) == (404, "NOT_FOUND")
    with client.app.state.session_factory() as s:  # type: ignore[attr-defined]
        assert s.get(Notification, nid).read_at is None  # type: ignore[union-attr]


def test_every_type_has_related_kind() -> None:
    from app.services.notifications import RELATED_KIND

    assert set(RELATED_KIND) == set(NotificationType)
