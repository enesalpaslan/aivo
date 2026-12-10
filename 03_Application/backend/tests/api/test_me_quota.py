"""T6.1 — GET /api/me/quota (BR-03)."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.clock import FakeClock, get_clock
from tests.factories import add_user, auth_header


@pytest.mark.req("BR-03", "FR-08")
def test_quota_for_new_free_account(client: TestClient) -> None:
    clock = FakeClock(datetime(2027, 1, 15, 9, 0, tzinfo=UTC))
    client.app.dependency_overrides[get_clock] = lambda: clock  # type: ignore[attr-defined]
    add_user(client, "elif@kahveci.test")
    resp = client.get("/api/me/quota", headers=auth_header(client, "elif@kahveci.test"))
    assert resp.status_code == 200
    assert resp.json() == {
        "plan": "FREE",
        "used": 0,
        "limit": 10,
        "period_start": "2026-12-31T21:00:00Z",
    }
