"""İş kuyruğu: ekleme, atomik sahiplenme, sonuç yazma (FR-12e, K-04).

Sahiplenme tek bir `UPDATE ... WHERE status='QUEUED' RETURNING` ifadesidir; böylece
aynı iş iki worker tarafından asla birlikte alınmaz.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.clock import Clock
from app.db import session_scope
from app.enums import JobStatus
from app.models.job import Job

MAX_ERROR_LENGTH = 500


def enqueue(
    session: Session,
    clock: Clock,
    kind: str,
    payload: dict[str, Any] | None = None,
    *,
    run_after: datetime | None = None,
    dedupe_key: str | None = None,
) -> Job:
    """İşi çağıranın işlemi (transaction) içinde kuyruğa ekler.

    `dedupe_key` verilirse ve aynı anahtarla bekleyen/çalışan bir iş varsa, yeni iş
    eklenmez; mevcut iş döner (ör. aynı yayın veya aynı seri slotu için tek iş).
    """
    if run_after is not None and run_after.utcoffset() is None:
        raise ValueError("run_after timezone bilgisi içermeli (C-04).")
    if dedupe_key is not None:
        existing = session.scalar(
            select(Job).where(
                Job.dedupe_key == dedupe_key,
                Job.status.in_((JobStatus.QUEUED, JobStatus.RUNNING)),
            )
        )
        if existing is not None:
            return existing
    now = clock.now()
    job = Job(
        kind=kind,
        payload=dict(payload or {}),
        status=JobStatus.QUEUED,
        dedupe_key=dedupe_key,
        run_after=run_after or now,
        attempts=0,
        created_at=now,
    )
    session.add(job)
    session.flush()
    return job


def claim_next(factory: sessionmaker[Session], clock: Clock, worker_id: str) -> int | None:
    """Zamanı gelmiş ilk işi RUNNING yapıp kimliğini döner; yoksa None."""
    now = clock.now()
    candidate = (
        select(Job.id)
        .where(Job.status == JobStatus.QUEUED, Job.run_after <= now)
        .order_by(Job.run_after, Job.id)
        .limit(1)
        .scalar_subquery()
    )
    stmt = (
        update(Job)
        .where(Job.id == candidate, Job.status == JobStatus.QUEUED)
        .values(
            status=JobStatus.RUNNING,
            locked_by=worker_id,
            started_at=now,
            attempts=Job.attempts + 1,
        )
        .returning(Job.id)
        .execution_options(synchronize_session=False)
    )
    with session_scope(factory) as s:
        return s.scalar(stmt)


def finish(
    factory: sessionmaker[Session], clock: Clock, job_id: int, error: str | None = None
) -> None:
    """İşi DONE (hata yoksa) veya FAILED olarak kapatır."""
    values: dict[str, Any] = {"finished_at": clock.now(), "locked_by": None}
    if error is None:
        values["status"] = JobStatus.DONE
    else:
        values["status"] = JobStatus.FAILED
        values["last_error"] = error[:MAX_ERROR_LENGTH]
    with session_scope(factory) as s:
        s.execute(
            update(Job)
            .where(Job.id == job_id)
            .values(**values)
            .execution_options(synchronize_session=False)
        )


def fail_interrupted(session: Session, now: datetime) -> int:
    """Süreç kapanırken RUNNING kalmış işleri FAILED (INTERRUPTED) yapar (NFR-06)."""
    result = session.execute(
        update(Job)
        .where(Job.status == JobStatus.RUNNING)
        .values(status=JobStatus.FAILED, last_error="INTERRUPTED", finished_at=now, locked_by=None)
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount)  # type: ignore[attr-defined]
