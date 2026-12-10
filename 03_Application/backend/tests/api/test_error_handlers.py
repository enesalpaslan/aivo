"""T1.4 — Global hata işleyicileri (SRS 6.5, NFR-05a, NFR-05c)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.errors import ERROR_CATALOG, AppError
from app.main import create_app
from tests.conftest import make_settings


class _Body(BaseModel):
    title: str = Field(min_length=3, max_length=10)
    count: int = Field(ge=1)


def _app(tmp_path: Path) -> FastAPI:
    app = create_app(make_settings(tmp_path))

    @app.post("/api/_t/validate")
    def _validate(body: _Body) -> dict[str, bool]:
        return {"ok": True}

    @app.get("/api/_t/app-error")
    def _app_error() -> None:
        raise AppError("SCHEDULE_CONFLICT", fields={"scheduled_at": "SCHEDULE_CONFLICT"})

    @app.get("/api/_t/boom")
    def _boom() -> None:
        raise RuntimeError("/Users/gizli/yol/app.py içinde beklenmeyen durum")

    @app.get("/api/_t/sql")
    def _sql() -> None:
        with Session(app.state.engine) as s:
            s.execute(text("SELECT * FROM olmayan_tablo WHERE parola = 'x'"))

    @app.get("/api/_t/items/{item_id}")
    def _item(item_id: int) -> dict[str, int]:
        return {"id": item_id}

    return app


@pytest.fixture
def api(tmp_path: Path) -> Iterator[TestClient]:
    with TestClient(_app(tmp_path), raise_server_exceptions=False) as c:
        yield c


def _assert_shape(body: dict[str, object], code: str) -> None:
    assert set(body) == {"error"}
    err = body["error"]
    assert isinstance(err, dict)
    assert set(err) == {"code", "message", "fields"}
    assert err["code"] == code
    assert err["message"] == ERROR_CATALOG[code].message


@pytest.mark.req("NFR-05")
def test_app_error_is_rendered_with_catalog_status(api: TestClient) -> None:
    r = api.get("/api/_t/app-error")
    assert r.status_code == 409
    _assert_shape(r.json(), "SCHEDULE_CONFLICT")
    assert r.json()["error"]["fields"] == {"scheduled_at": "SCHEDULE_CONFLICT"}


@pytest.mark.req("NFR-05")
def test_validation_error_becomes_400_with_fields(api: TestClient) -> None:
    r = api.post("/api/_t/validate", json={"title": "ab", "count": 0})
    assert r.status_code == 400
    _assert_shape(r.json(), "VALIDATION_ERROR")
    assert r.json()["error"]["fields"] == {
        "title": "VALIDATION_ERROR",
        "count": "VALIDATION_ERROR",
    }


@pytest.mark.req("NFR-05")
def test_missing_field_and_wrong_type_are_reported(api: TestClient) -> None:
    r = api.post("/api/_t/validate", json={"count": "çok"})
    assert r.status_code == 400
    assert set(r.json()["error"]["fields"]) == {"title", "count"}


@pytest.mark.req("NFR-05")
def test_malformed_json_is_validation_error(api: TestClient) -> None:
    r = api.post(
        "/api/_t/validate", content=b"{bozuk", headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 400
    _assert_shape(r.json(), "VALIDATION_ERROR")


@pytest.mark.req("NFR-05")
def test_path_parameter_type_error_is_validation_error(api: TestClient) -> None:
    r = api.get("/api/_t/items/abc")
    assert r.status_code == 400
    assert r.json()["error"]["fields"] == {"item_id": "VALIDATION_ERROR"}


@pytest.mark.req("NFR-04", "NFR-05")
def test_unknown_route_is_not_found_in_srs_shape(api: TestClient) -> None:
    r = api.get("/api/olmayan")
    assert r.status_code == 404
    _assert_shape(r.json(), "NOT_FOUND")


@pytest.mark.req("NFR-05")
def test_wrong_method_is_not_found(api: TestClient) -> None:
    r = api.delete("/api/_t/app-error")
    assert r.status_code == 404
    _assert_shape(r.json(), "NOT_FOUND")


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("path", ["/api/_t/boom", "/api/_t/sql"])
def test_unexpected_error_hides_internals(api: TestClient, path: str) -> None:
    r = api.get(path)
    assert r.status_code == 500
    _assert_shape(r.json(), "INTERNAL_ERROR")
    raw = r.text
    for leak in ("Traceback", "/Users/", ".py", "SELECT", "olmayan_tablo", "RuntimeError"):
        assert leak not in raw


@pytest.mark.req("NFR-05")
def test_service_keeps_answering_after_unexpected_error(api: TestClient) -> None:
    assert api.get("/api/_t/boom").status_code == 500
    assert api.get("/api/health").json() == {"status": "ok"}
