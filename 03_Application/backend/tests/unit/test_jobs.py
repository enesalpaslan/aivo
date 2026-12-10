"""T1.7 — DB tabanlı iş kuyruğu, worker, zamanlayıcı tick'i, kurtarma (FR-12a/e, NFR-06)."""

import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.clock import FakeClock
from app.db import Base, create_db_engine, make_session_factory
from app.enums import JobStatus
from app.jobs.queue import claim_next, enqueue
from app.jobs.scheduler import TICK_INTERVAL_SECONDS
from app.jobs.worker import BackgroundLoop, JobSystem
from app.models.job import Job

T0 = datetime(2026, 5, 1, 9, 0, tzinfo=UTC)
SECRET = "gizliBelirtec987"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.fixture
def factory(db_engine: Engine) -> sessionmaker[Session]:
    return make_session_factory(db_engine)


@pytest.fixture
def system(factory: sessionmaker[Session], clock: FakeClock) -> JobSystem:
    return JobSystem(factory, clock)


def _add(factory: sessionmaker[Session], clock: FakeClock, kind: str = "k", **kw: Any) -> int:
    with factory.begin() as s:
        return enqueue(s, clock, kind, kw.pop("payload", {}), **kw).id


def _job(factory: sessionmaker[Session], job_id: int) -> Job:
    with factory() as s:
        job = s.get(Job, job_id)
        assert job is not None
        return job


# --- Kuyruğa ekleme --------------------------------------------------------


@pytest.mark.req("FR-12")
def test_enqueue_defaults(factory: sessionmaker[Session], clock: FakeClock) -> None:
    job = _job(factory, _add(factory, clock, "render", payload={"project_id": 7}))
    assert job.status == JobStatus.QUEUED
    assert job.run_after == T0
    assert job.created_at == T0
    assert job.payload == {"project_id": 7}
    assert job.attempts == 0


@pytest.mark.req("FR-12", "FR-18")
def test_enqueue_with_dedupe_key_returns_active_job(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    system.register("k", lambda s, p: None)
    first = _add(factory, clock, dedupe_key="post:1")
    assert _add(factory, clock, dedupe_key="post:1") == first
    system.drain()
    assert _add(factory, clock, dedupe_key="post:1") != first  # bitmiş iş tekrar eklenebilir


@pytest.mark.req("C-04")
def test_enqueue_rejects_naive_run_after(factory: sessionmaker[Session], clock: FakeClock) -> None:
    with pytest.raises(ValueError, match="timezone"):
        _add(factory, clock, run_after=datetime(2026, 1, 1))  # noqa: DTZ001


# --- Atomik sahiplenme (FR-12e) -------------------------------------------


@pytest.mark.req("FR-12")
def test_future_job_is_not_claimed_until_due(
    factory: sessionmaker[Session], clock: FakeClock
) -> None:
    job_id = _add(factory, clock, run_after=T0 + timedelta(minutes=5))
    assert claim_next(factory, clock, "w") is None
    clock.advance(timedelta(minutes=4, seconds=59))
    assert claim_next(factory, clock, "w") is None
    clock.advance(timedelta(seconds=1))
    assert claim_next(factory, clock, "w") == job_id


@pytest.mark.req("FR-12")
def test_claim_order_is_run_after_then_id(factory: sessionmaker[Session], clock: FakeClock) -> None:
    late = _add(factory, clock, run_after=T0)
    early = _add(factory, clock, run_after=T0 - timedelta(minutes=1))
    same = _add(factory, clock, run_after=T0)
    assert [claim_next(factory, clock, "w") for _ in range(4)] == [early, late, same, None]


@pytest.mark.req("FR-12")
def test_claim_marks_running(factory: sessionmaker[Session], clock: FakeClock) -> None:
    job_id = _add(factory, clock)
    assert claim_next(factory, clock, "w-1") == job_id
    job = _job(factory, job_id)
    assert (job.status, job.locked_by, job.started_at, job.attempts) == (
        JobStatus.RUNNING,
        "w-1",
        T0,
        1,
    )
    assert claim_next(factory, clock, "w-2") is None


@pytest.mark.req("FR-12")
def test_concurrent_claims_take_each_job_exactly_once(tmp_path: Path, clock: FakeClock) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'jobs.db'}")
    Base.metadata.create_all(engine)
    factory = make_session_factory(engine)
    ids = {_add(factory, clock) for _ in range(40)}
    claimed: list[int] = []
    lock = threading.Lock()

    def worker(name: str) -> None:
        while (job_id := claim_next(factory, clock, name)) is not None:
            with lock:
                claimed.append(job_id)

    threads = [threading.Thread(target=worker, args=(f"w{i}",)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    engine.dispose()
    assert sorted(claimed) == sorted(ids)


# --- Worker ---------------------------------------------------------------


@pytest.mark.req("FR-12")
def test_successful_job_is_done(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    seen: list[dict[str, Any]] = []
    system.register("render", lambda s, p: seen.append(p))
    job_id = _add(factory, clock, "render", payload={"project_id": 3})
    clock.advance(timedelta(seconds=10))
    assert system.run_next() is True
    job = _job(factory, job_id)
    assert seen == [{"project_id": 3}]
    assert job.status == JobStatus.DONE
    assert job.finished_at == T0 + timedelta(seconds=10)
    assert job.last_error is None
    assert system.run_next() is False


@pytest.mark.req("FR-12", "NFR-03")
def test_failing_job_is_failed_and_its_changes_are_rolled_back(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    def handler(s: Session, p: dict[str, Any]) -> None:
        enqueue(s, clock, "yan-etki", {})
        raise RuntimeError(f"platform reddetti access_token={SECRET}")

    system.register("publish", handler)
    job_id = _add(factory, clock, "publish")
    assert system.run_next() is True
    job = _job(factory, job_id)
    assert job.status == JobStatus.FAILED
    assert job.last_error is not None
    assert "RuntimeError" in job.last_error
    assert SECRET not in job.last_error
    with factory() as s:
        assert s.scalar(select(func.count()).select_from(Job).where(Job.kind == "yan-etki")) == 0


@pytest.mark.req("FR-12")
def test_unknown_kind_fails(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    job_id = _add(factory, clock, "bilinmeyen")
    system.run_next()
    job = _job(factory, job_id)
    assert job.status == JobStatus.FAILED
    assert job.last_error == "UNKNOWN_JOB_KIND: bilinmeyen"


@pytest.mark.req("FR-12")
def test_drain_processes_follow_up_jobs(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    order: list[str] = []

    def first(s: Session, p: dict[str, Any]) -> None:
        order.append("first")
        enqueue(s, clock, "second", {})

    system.register("first", first)
    system.register("second", lambda s, p: order.append("second"))
    _add(factory, clock, "first")
    assert system.drain() == 2
    assert order == ["first", "second"]


@pytest.mark.req("FR-12")
def test_drain_respects_limit(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    system.register("k", lambda s, p: None)
    for _ in range(3):
        _add(factory, clock)
    assert system.drain(max_jobs=2) == 2
    assert system.drain() == 1


@pytest.mark.req("FR-12")
def test_register_twice_is_an_error(system: JobSystem) -> None:
    system.register("k", lambda s, p: None)
    with pytest.raises(ValueError, match="zaten"):
        system.register("k", lambda s, p: None)


# --- Zamanlayıcı tick'i (FR-12a) -----------------------------------------


@pytest.mark.req("FR-12")
def test_tick_interval_is_at_most_60_seconds() -> None:
    assert 0 < TICK_INTERVAL_SECONDS <= 60


@pytest.mark.req("FR-12")
def test_tick_runs_every_task_with_now_and_isolates_failures(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    calls: list[tuple[str, datetime]] = []

    def broken(s: Session, now: datetime) -> None:
        enqueue(s, clock, "geri-alinmali", {})
        raise RuntimeError("bozuk görev")

    system.add_tick_task("a", lambda s, now: calls.append(("a", now)))
    system.add_tick_task("broken", broken)
    system.add_tick_task("b", lambda s, now: enqueue(s, clock, "from-tick", {}) and None)
    assert system.tick() == {"a": True, "broken": False, "b": True}
    assert calls == [("a", T0)]
    with factory() as s:
        kinds = s.scalars(select(Job.kind)).all()
    assert kinds == ["from-tick"]


@pytest.mark.req("FR-12")
def test_run_pending_ticks_then_drains(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    done: list[int] = []
    system.register("x", lambda s, p: done.append(p["n"]))
    system.add_tick_task("producer", lambda s, now: enqueue(s, clock, "x", {"n": 1}) and None)
    assert system.run_pending() == 1
    assert done == [1]


# --- Kurtarma (NFR-06) ---------------------------------------------------


@pytest.mark.req("NFR-06")
def test_recovery_fails_interrupted_jobs_and_runs_hooks(
    factory: sessionmaker[Session], clock: FakeClock, system: JobSystem
) -> None:
    running = _add(factory, clock)
    claim_next(factory, clock, "eski-surec")
    queued = _add(factory, clock)
    hook_calls: list[datetime] = []
    system.add_recovery_hook("projeler", lambda s, now: hook_calls.append(now))
    assert system.recover() == 1
    assert _job(factory, running).status == JobStatus.FAILED
    assert _job(factory, running).last_error == "INTERRUPTED"
    assert _job(factory, queued).status == JobStatus.QUEUED
    assert hook_calls == [T0]


# --- Arka plan thread'i ---------------------------------------------------


@pytest.mark.req("FR-12", "NFR-08")
def test_background_loop_processes_jobs_and_stops(tmp_path: Path, clock: FakeClock) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'bg.db'}")
    Base.metadata.create_all(engine)
    factory = make_session_factory(engine)
    system = JobSystem(factory, clock)
    processed = threading.Event()
    ticked = threading.Event()
    system.register("k", lambda s, p: processed.set())
    system.add_tick_task("t", lambda s, now: ticked.set())
    loop = BackgroundLoop(system, poll_seconds=0.01)
    loop.start()
    try:
        assert ticked.wait(2), "ilk tick başlangıçta hemen çalışmalı"
        _add(factory, clock)
        assert processed.wait(2)
        assert loop.is_alive()
    finally:
        loop.stop()
    assert not loop.is_alive()
    engine.dispose()


@pytest.mark.req("FR-12")
def test_background_loop_survives_unexpected_errors(clock: FakeClock) -> None:
    class Exploding(JobSystem):
        calls = 0

        def drain(self, max_jobs: int = 100) -> int:
            Exploding.calls += 1
            raise RuntimeError("veritabanı geçici olarak kilitli")

    loop = BackgroundLoop(Exploding(None, clock), poll_seconds=0.01)  # type: ignore[arg-type]
    loop.start()
    try:
        deadline = threading.Event()
        deadline.wait(0.2)
        assert loop.is_alive()
        assert Exploding.calls >= 2
    finally:
        loop.stop()


@pytest.mark.req("FR-12")
def test_tick_task_name_must_be_unique(system: JobSystem) -> None:
    system.add_tick_task("t", lambda s, now: None)
    with pytest.raises(ValueError, match="zaten"):
        system.add_tick_task("t", lambda s, now: None)
