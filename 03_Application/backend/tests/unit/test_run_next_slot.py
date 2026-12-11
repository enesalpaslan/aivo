"""Test modu: sonraki slotu hemen çalıştır (C-07a; T12.5)."""

from datetime import timedelta

import pytest
from sqlalchemy.orm import Session

from app.enums import PauseReason, SeriesRunStatus, SeriesStatus, TopicStatus
from app.errors import AppError
from app.services import series_runs
from app.services.series_runs import run_next_slot
from tests.unit.test_series_runs import ACTIVATED, NEXT_SLOT, PRODUCTION, SLOT, Env

pytestmark = pytest.mark.req("C-07")


@pytest.fixture
def env(db: Session) -> Env:
    return Env(db)


def test_starts_next_slot_immediately(env: Env) -> None:
    """Pazar 12:00: sonraki slot Salı 18:00 — üretim zamanı (Pzt) beklenmeden çalıştırma."""
    run = run_next_slot(env.db, env.clock, env.series)
    assert (run.slot_at, run.status, run.reason) == (SLOT, SeriesRunStatus.RUNNING, None)
    assert env.jobs() == [{"run_id": run.id}]
    assert env.statuses()[0] == ("V60 ile filtre kahve", TopicStatus.IN_PROGRESS)


def test_tick_does_not_duplicate_after_run_next(env: Env) -> None:
    run_next_slot(env.db, env.clock, env.series)
    assert env.at(PRODUCTION) == []
    assert [r[0] for r in env.runs()] == [SLOT]


def test_second_call_takes_following_slot(env: Env) -> None:
    run_next_slot(env.db, env.clock, env.series)
    run = run_next_slot(env.db, env.clock, env.series)
    assert run.slot_at == NEXT_SLOT
    assert env.statuses()[1] == ("Soğuk demleme nasıl yapılır", TopicStatus.IN_PROGRESS)


def test_past_last_run_uses_now(env: Env) -> None:
    run_next_slot(env.db, env.clock, env.series)
    env.clock.set(SLOT + timedelta(days=1))
    assert run_next_slot(env.db, env.clock, env.series).slot_at == NEXT_SLOT


@pytest.mark.req("FR-18")
def test_decision_table_applies(env: Env) -> None:
    """Kuyruk boş → S2: SKIPPED + seri sistem tarafından duraklatılır."""
    for topic in env.db.scalars(series_runs.select(series_runs.SeriesTopic)).all():
        topic.status = TopicStatus.REMOVED
    run = run_next_slot(env.db, env.clock, env.series)
    assert run.status is SeriesRunStatus.SKIPPED
    assert env.series.status is SeriesStatus.PAUSED
    assert env.series.pause_reason is PauseReason.QUEUE_EMPTY


@pytest.mark.parametrize("status", [SeriesStatus.PAUSED, SeriesStatus.STOPPED])
def test_only_active_series(env: Env, status: SeriesStatus) -> None:
    env.series.status = status
    with pytest.raises(AppError) as err:
        run_next_slot(env.db, env.clock, env.series)
    assert err.value.code == "SERIES_STATE_INVALID"
    assert env.runs() == []


def test_lost_race_is_state_invalid(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(series_runs, "start_run", lambda *a: None)
    with pytest.raises(AppError) as err:
        run_next_slot(env.db, env.clock, env.series)
    assert err.value.code == "SERIES_STATE_INVALID"
    assert env.clock.now() == ACTIVATED
