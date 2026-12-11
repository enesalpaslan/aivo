"""NFR-06c: yeniden başlatmada RENDERING projeler RENDER_FAILED (kotadan düşülmez) +
RENDER_FAILED bildirimi (T16.1)."""

from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.enums import NotificationType, ProjectStatus, RenderJobStatus
from app.models import User
from app.services.quota import get_quota
from app.services.render import INTERRUPTED, recover_rendering, register_render, run_render
from tests.unit import test_render_service as rs
from tests.unit.test_render_service import adapters, make_project, notifications, started

pytestmark = pytest.mark.req("NFR-06")

clock = rs.clock
user = rs.user


@pytest.mark.parametrize("job_status", [RenderJobStatus.QUEUED, RenderJobStatus.RUNNING])
def test_rendering_becomes_failed_with_notification(
    db: Session, clock: FakeClock, user: User, job_status: RenderJobStatus
) -> None:
    project, job = started(db, clock, user)
    job.status = job_status
    other = make_project(db, user)  # RENDERING olmayan proje etkilenmez
    assert get_quota(db, clock, user).used == 1
    assert recover_rendering(db, clock, clock.now()) == [project.id]
    assert project.status is ProjectStatus.RENDER_FAILED
    assert (job.status, job.error, job.finished_at) == (
        RenderJobStatus.FAILED,
        INTERRUPTED,
        clock.now(),
    )
    assert notifications(db) == [(NotificationType.RENDER_FAILED, project.id)]
    assert get_quota(db, clock, user).used == 0  # kotadan düşülmez
    assert other.status is not ProjectStatus.RENDER_FAILED


def test_queued_job_after_recovery_does_nothing(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    project, job = started(db, clock, user)
    recover_rendering(db, clock, clock.now())
    run_render(db, clock, adapters(), tmp_path, job.id)  # kuyruktaki iş sonradan alınırsa
    assert (project.status, job.status) == (ProjectStatus.RENDER_FAILED, RenderJobStatus.FAILED)


def test_project_without_open_job(db: Session, clock: FakeClock, user: User) -> None:
    project, job = started(db, clock, user)
    job.status = RenderJobStatus.SUCCEEDED  # tutarsız kayıt: proje yine de kurtarılır
    recover_rendering(db, clock, clock.now())
    assert project.status is ProjectStatus.RENDER_FAILED
    assert job.status is RenderJobStatus.SUCCEEDED
    assert notifications(db) == [(NotificationType.RENDER_FAILED, project.id)]


def test_registered_as_recovery_hook_and_calls_render_hooks(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    class FakeJobs:
        def __init__(self) -> None:
            self.hooks: dict[str, Any] = {}

        def register(self, kind: str, handler: Any) -> None:
            pass

        def add_recovery_hook(self, name: str, hook: Any) -> None:
            self.hooks[name] = hook

    class Factory:
        def __init__(self) -> None:
            self.clock = clock

    seen: list[tuple[int, str | None]] = []
    jobs = FakeJobs()
    register_render(
        jobs,  # type: ignore[arg-type]
        Factory(),  # type: ignore[arg-type]
        tmp_path,
        hooks=[lambda s, c, p, reason: seen.append((p.id, reason))],
    )
    project, _ = started(db, clock, user)
    jobs.hooks["render_interrupted"](db, clock.now())
    assert project.status is ProjectStatus.RENDER_FAILED
    assert seen == [(project.id, INTERRUPTED)]
