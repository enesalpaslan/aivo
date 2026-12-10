"""T1.7 — Uygulama başlangıcında kurtarma + arka plan thread'i (FR-12a, NFR-06)."""

import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import Base
from app.jobs.worker import JobSystem
from app.main import create_app
from tests.conftest import make_settings


def _threads() -> set[str]:
    return {t.name for t in threading.enumerate() if t.name.startswith("aivo-")}


@pytest.mark.req("FR-12")
def test_app_exposes_job_system_without_thread_when_disabled(client: TestClient) -> None:
    assert isinstance(client.app.state.jobs, JobSystem)  # type: ignore[attr-defined]
    assert "aivo-jobs" not in _threads()


@pytest.mark.req("FR-12", "NFR-06")
def test_background_thread_starts_and_stops_with_app(tmp_path: Path) -> None:
    db = tmp_path / "app.db"
    app = create_app(
        make_settings(tmp_path, background_worker=True, database_url=f"sqlite:///{db}")
    )
    Base.metadata.create_all(app.state.engine)
    recovered: list[bool] = []
    app.state.jobs.add_recovery_hook("probe", lambda s, now: recovered.append(True))
    with TestClient(app) as c:
        assert c.get("/api/health").status_code == 200
        assert "aivo-jobs" in _threads()
        assert recovered == [True]  # kurtarma, worker başlamadan önce çalışır
    assert "aivo-jobs" not in _threads()
