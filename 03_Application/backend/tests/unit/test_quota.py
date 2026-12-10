"""T6.1 — Aylık render kotası (BR-03)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.enums import (
    Language,
    Plan,
    Platform,
    ProjectStatus,
    RenderJobStatus,
    Role,
    VisualStyle,
    Voice,
)
from app.errors import AppError
from app.models import RenderJob, User, VideoProject
from app.services.quota import QUOTA_BY_PLAN, ensure_quota, get_quota

# 15 Ocak 2027 12:00 İstanbul
NOW = datetime(2027, 1, 15, 9, 0, tzinfo=UTC)


def _user(db: Session, email: str, plan: Plan = Plan.FREE) -> User:
    u = User(email=email, password_hash="-", role=Role.BUSINESS, plan=plan, created_at=NOW)
    db.add(u)
    db.flush()
    return u


def _project(db: Session, user: User) -> VideoProject:
    p = VideoProject(
        user_id=user.id,
        topic="Kış menümüz hazır",
        target_platforms=[Platform.TIKTOK],
        language=Language.TR,
        voice=Voice.TR_FEMALE,
        visual_style=VisualStyle.MINIMAL,
        target_duration=30,
        status=ProjectStatus.SCRIPT_READY,
        created_at=NOW,
        updated_at=NOW,
    )
    db.add(p)
    db.flush()
    return p


def _jobs(
    db: Session,
    project: VideoProject,
    n: int,
    at: datetime = NOW,
    status: RenderJobStatus = RenderJobStatus.SUCCEEDED,
) -> None:
    db.add_all(RenderJob(project_id=project.id, status=status, started_at=at) for _ in range(n))
    db.flush()


@pytest.fixture
def user(db: Session) -> User:
    return _user(db, "elif@kahveci.test")


@pytest.mark.req("BR-03")
def test_plan_limits() -> None:
    assert QUOTA_BY_PLAN == {Plan.FREE: 10, Plan.PRO: 100}


@pytest.mark.req("BR-03")
@pytest.mark.parametrize(("existing", "allowed"), [(8, True), (9, True), (10, False), (11, False)])
def test_free_boundary(db: Session, user: User, existing: int, allowed: bool) -> None:
    """9 iş varken 10. başlar; 10 iş varken 11. başlayamaz."""
    _jobs(db, _project(db, user), existing)
    clock = FakeClock(NOW)
    if allowed:
        assert ensure_quota(db, clock, user).used == existing
    else:
        with pytest.raises(AppError) as err:
            ensure_quota(db, clock, user)
        assert err.value.code == "QUOTA_EXCEEDED"


@pytest.mark.req("BR-03")
@pytest.mark.parametrize(("existing", "allowed"), [(99, True), (100, False)])
def test_pro_boundary(db: Session, existing: int, allowed: bool) -> None:
    pro = _user(db, "pro@butik.test", Plan.PRO)
    _jobs(db, _project(db, pro), existing)
    assert get_quota(db, FakeClock(NOW), pro).available is allowed


@pytest.mark.req("BR-03")
def test_failed_jobs_not_counted_others_are(db: Session, user: User) -> None:
    project = _project(db, user)
    _jobs(db, project, 5, status=RenderJobStatus.FAILED)
    _jobs(db, project, 1, status=RenderJobStatus.QUEUED)
    _jobs(db, project, 1, status=RenderJobStatus.RUNNING)
    _jobs(db, project, 1, status=RenderJobStatus.SUCCEEDED)
    q = get_quota(db, FakeClock(NOW), user)
    assert (q.used, q.limit, q.plan) == (3, 10, Plan.FREE)


@pytest.mark.req("BR-03")
def test_counts_all_projects_of_user_only(db: Session, user: User) -> None:
    _jobs(db, _project(db, user), 2)
    _jobs(db, _project(db, user), 3)  # seri projeleri de kullanıcının projesidir
    other = _user(db, "ayse@butik.test")
    _jobs(db, _project(db, other), 7)
    assert get_quota(db, FakeClock(NOW), user).used == 5
    assert get_quota(db, FakeClock(NOW), other).used == 7


@pytest.mark.req("BR-03", "C-04")
def test_month_rollover_uses_istanbul_time(db: Session, user: User) -> None:
    """31 Ocak 23:59 İstanbul = 20:59 UTC; 1 Şubat 00:00 İstanbul = 31 Ocak 21:00 UTC."""
    project = _project(db, user)
    jan_last_minute = datetime(2027, 1, 31, 20, 59, tzinfo=UTC)
    feb_first = datetime(2027, 1, 31, 21, 0, tzinfo=UTC)
    _jobs(db, project, 10, at=jan_last_minute)
    with pytest.raises(AppError):
        ensure_quota(db, FakeClock(jan_last_minute + timedelta(seconds=30)), user)
    q = ensure_quota(db, FakeClock(feb_first), user)
    assert q.used == 0
    assert q.period_start == feb_first
    _jobs(db, project, 1, at=feb_first)  # Şubat'ın ilk anı Şubat'a sayılır
    assert get_quota(db, FakeClock(feb_first + timedelta(days=27)), user).used == 1


@pytest.mark.req("BR-03")
def test_previous_months_not_counted(db: Session, user: User) -> None:
    _jobs(db, _project(db, user), 10, at=NOW - timedelta(days=40))
    assert get_quota(db, FakeClock(NOW), user).used == 0
