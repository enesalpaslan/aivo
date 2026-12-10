"""T2.4 — Yetkilendirme altyapısı (FR-03, NFR-04).

Deneme uç noktaları yalnızca bu testte uygulamaya eklenir; gerçek uç noktaların
tamamı için 401 matrisi `test_access_matrix.py`'dedir.
"""

from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Annotated

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.clock import FakeClock
from app.db import Base, get_db
from app.deps import get_owned_or_404, require_admin, require_business
from app.enums import NotificationType, Role, UserStatus
from app.main import create_app
from app.models.notification import Notification
from app.models.user import User
from tests.conftest import make_settings
from tests.factories import T0, add_user, auth_header, set_status

probe = APIRouter(prefix="/_probe")


@probe.get("/business")
def business_only(user: Annotated[User, Depends(require_business)]) -> dict[str, int]:
    return {"id": user.id}


@probe.get("/admin")
def admin_only(user: Annotated[User, Depends(require_admin)]) -> dict[str, int]:
    return {"id": user.id}


@probe.get("/notifications/{item_id}")
def owned(
    item_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, int]:
    return {"id": get_owned_or_404(db, Notification, item_id, user).id}


@pytest.fixture
def app_client(tmp_path: Path) -> Iterator[TestClient]:
    application = create_app(make_settings(tmp_path, test_mode=True))
    application.include_router(probe, prefix="/api")
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as c:
        yield c


@pytest.fixture
def ids(app_client: TestClient) -> dict[str, int]:
    return {
        "elif": add_user(app_client, "elif@kahveci.test"),
        "ayse": add_user(app_client, "ayse@butik.test"),
        "admin": add_user(app_client, "admin@aivo.test", role=Role.ADMIN),
    }


def _error(resp, status: int, code: str) -> None:  # type: ignore[no-untyped-def]
    assert resp.status_code == status, resp.text
    assert resp.json()["error"]["code"] == code


@pytest.mark.req("FR-03", "NFR-04")
def test_business_reaches_business_endpoint(app_client: TestClient, ids: dict[str, int]) -> None:
    resp = app_client.get(
        "/api/_probe/business", headers=auth_header(app_client, "elif@kahveci.test")
    )
    assert resp.json() == {"id": ids["elif"]}


@pytest.mark.req("FR-03", "NFR-04")
def test_admin_reaches_admin_endpoint(app_client: TestClient, ids: dict[str, int]) -> None:
    resp = app_client.get("/api/_probe/admin", headers=auth_header(app_client, "admin@aivo.test"))
    assert resp.json() == {"id": ids["admin"]}


@pytest.mark.req("FR-03", "NFR-04")
@pytest.mark.parametrize(
    ("email", "path"),
    [("elif@kahveci.test", "/api/_probe/admin"), ("admin@aivo.test", "/api/_probe/business")],
)
def test_role_mismatch_is_403(
    app_client: TestClient, ids: dict[str, int], email: str, path: str
) -> None:
    _error(app_client.get(path, headers=auth_header(app_client, email)), 403, "FORBIDDEN")


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer uydurma"}, {"Authorization": "Token abc"}],
)
def test_missing_or_invalid_token_is_401(
    app_client: TestClient, ids: dict[str, int], headers: dict[str, str]
) -> None:
    _error(app_client.get("/api/_probe/business", headers=headers), 401, "UNAUTHENTICATED")


@pytest.mark.req("NFR-04", "FR-02")
def test_expired_token_is_401(app_client: TestClient, ids: dict[str, int]) -> None:
    headers = auth_header(app_client, "elif@kahveci.test")
    clock: FakeClock = app_client.app.state.clock  # type: ignore[attr-defined]
    clock.advance(timedelta(minutes=59))
    assert app_client.get("/api/_probe/business", headers=headers).status_code == 200
    clock.advance(timedelta(minutes=1))
    _error(app_client.get("/api/_probe/business", headers=headers), 401, "UNAUTHENTICATED")


@pytest.mark.req("NFR-04", "FR-02")
def test_logged_out_token_is_401(app_client: TestClient, ids: dict[str, int]) -> None:
    headers = auth_header(app_client, "elif@kahveci.test")
    assert app_client.post("/api/auth/logout", headers=headers).status_code == 204
    _error(app_client.get("/api/_probe/business", headers=headers), 401, "UNAUTHENTICATED")


@pytest.mark.req("FR-14", "NFR-04")
def test_suspended_users_existing_token_is_rejected(
    app_client: TestClient, ids: dict[str, int]
) -> None:
    headers = auth_header(app_client, "elif@kahveci.test")
    set_status(app_client, ids["elif"], UserStatus.SUSPENDED)
    _error(app_client.get("/api/_probe/business", headers=headers), 403, "ACCOUNT_SUSPENDED")
    _error(app_client.get("/api/auth/me", headers=headers), 403, "ACCOUNT_SUSPENDED")
    _error(app_client.post("/api/auth/logout", headers=headers), 403, "ACCOUNT_SUSPENDED")
    set_status(
        app_client, ids["elif"], UserStatus.ACTIVE
    )  # yeniden aktif: belirteç süresi dolmadıysa geçerli
    assert app_client.get("/api/_probe/business", headers=headers).status_code == 200


def _add_notification(app_client: TestClient, user_id: int) -> int:
    factory: sessionmaker[Session] = app_client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        n = Notification(
            user_id=user_id, type=NotificationType.RENDER_FAILED, related_id=1, created_at=T0
        )
        s.add(n)
        s.commit()
        return n.id


@pytest.mark.req("NFR-04")
def test_own_resource_is_returned(app_client: TestClient, ids: dict[str, int]) -> None:
    nid = _add_notification(app_client, ids["elif"])
    resp = app_client.get(
        f"/api/_probe/notifications/{nid}", headers=auth_header(app_client, "elif@kahveci.test")
    )
    assert resp.json() == {"id": nid}


@pytest.mark.req("NFR-04")
def test_other_accounts_resource_looks_missing(app_client: TestClient, ids: dict[str, int]) -> None:
    other = _add_notification(app_client, ids["ayse"])
    headers = auth_header(app_client, "elif@kahveci.test")
    foreign = app_client.get(f"/api/_probe/notifications/{other}", headers=headers)
    missing = app_client.get("/api/_probe/notifications/99999", headers=headers)
    _error(foreign, 404, "NOT_FOUND")
    assert foreign.json() == missing.json()  # varlık sızmaz


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("email", ["elif@kahveci.test", "admin@aivo.test"])
def test_me_returns_current_user(app_client: TestClient, ids: dict[str, int], email: str) -> None:
    resp = app_client.get("/api/auth/me", headers=auth_header(app_client, email))
    assert resp.status_code == 200
    assert resp.json()["email"] == email
    assert "password" not in resp.text
