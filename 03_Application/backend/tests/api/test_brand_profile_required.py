"""T3.3 — Marka profili zorunluluğu (FR-15b, AC-12.2).

Proje/seri uç noktaları sonraki fazlarda gelir; bağımlılık burada deneme uç noktasıyla
sınanır. Gerçek uç noktalar eklendiğinde kendi testlerinde 409 durumu tekrar denenir.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient

from app.db import Base
from app.deps import require_brand_profile
from app.enums import Role
from app.main import create_app
from app.models.brand_profile import BrandProfile
from tests.conftest import make_settings
from tests.factories import add_user, auth_header

probe = APIRouter(prefix="/_probe")


@probe.post("/projects")
def create_project(
    profile: Annotated[BrandProfile, Depends(require_brand_profile)],
) -> dict[str, str]:
    return {"business_name": profile.business_name}


MODA = {
    "business_name": "Moda Kahve",
    "sector": "FOOD_BEVERAGE",
    "audience": "Kadıköy'de yaşayan ve çalışan 20–40 yaş kahve severler",
    "tone": "FRIENDLY",
}


@pytest.fixture
def app_client(tmp_path: Path) -> Iterator[TestClient]:
    application = create_app(make_settings(tmp_path))
    application.include_router(probe, prefix="/api")
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as c:
        yield c


@pytest.mark.req("FR-15")
def test_without_profile_is_409(app_client: TestClient) -> None:
    add_user(app_client, "elif@kahveci.test")
    resp = app_client.post(
        "/api/_probe/projects", headers=auth_header(app_client, "elif@kahveci.test")
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "BRAND_PROFILE_REQUIRED"


@pytest.mark.req("FR-15")
def test_with_profile_returns_it(app_client: TestClient) -> None:
    add_user(app_client, "elif@kahveci.test")
    headers = auth_header(app_client, "elif@kahveci.test")
    assert app_client.put("/api/brand-profile", json=MODA, headers=headers).status_code == 200
    resp = app_client.post("/api/_probe/projects", headers=headers)
    assert resp.json() == {"business_name": "Moda Kahve"}


@pytest.mark.req("FR-15", "NFR-04")
def test_another_accounts_profile_does_not_count(app_client: TestClient) -> None:
    add_user(app_client, "elif@kahveci.test")
    add_user(app_client, "ayse@butik.test")
    app_client.put(
        "/api/brand-profile", json=MODA, headers=auth_header(app_client, "elif@kahveci.test")
    )
    resp = app_client.post(
        "/api/_probe/projects", headers=auth_header(app_client, "ayse@butik.test")
    )
    assert resp.json()["error"]["code"] == "BRAND_PROFILE_REQUIRED"


@pytest.mark.req("FR-03", "NFR-04")
@pytest.mark.parametrize(
    ("role", "status", "code"),
    [(Role.ADMIN, 403, "FORBIDDEN"), (None, 401, "UNAUTHENTICATED")],
)
def test_auth_checks_come_first(
    app_client: TestClient, role: Role | None, status: int, code: str
) -> None:
    headers = {}
    if role is not None:
        add_user(app_client, "admin@aivo.test", role=role)
        headers = auth_header(app_client, "admin@aivo.test")
    resp = app_client.post("/api/_probe/projects", headers=headers)
    assert (resp.status_code, resp.json()["error"]["code"]) == (status, code)
