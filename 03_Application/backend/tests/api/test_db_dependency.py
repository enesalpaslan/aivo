"""T1.2 — İstek başına veritabanı oturumu (NFR-06)."""

from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_db


@pytest.mark.req("NFR-06")
def test_get_db_gives_a_working_session_per_request(client: TestClient) -> None:
    seen: list[int] = []

    @client.app.get("/api/_t/db")  # type: ignore[attr-defined]
    def _probe(db: Annotated[Session, Depends(get_db)]) -> dict[str, int]:
        seen.append(id(db))
        return {"one": db.execute(text("SELECT 1")).scalar_one()}

    assert client.get("/api/_t/db").json() == {"one": 1}
    assert client.get("/api/_t/db").json() == {"one": 1}
    assert len(set(seen)) == 2


@pytest.mark.req("NFR-06")
def test_app_engine_uses_configured_database(client: TestClient) -> None:
    assert client.app.state.engine.url.database == ":memory:"  # type: ignore[attr-defined]


@pytest.mark.req("NFR-06")
def test_db_fixture_gives_clean_session(db: Session) -> None:
    assert db.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
