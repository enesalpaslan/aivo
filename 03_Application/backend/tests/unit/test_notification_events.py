"""FR-13b: dokuz bildirim tipinin her biri, ilgili olaydan sonra en geç 1 dk içinde (olayın
kendi işleminde, olay anındaki saatle) ve doğru kayda bağlı olarak oluşur (T14.1)."""

from datetime import datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import PublishError
from app.clock import FakeClock
from app.config import PublishFault
from app.enums import ApprovalMode, NotificationType, PostStatus, SeriesStatus
from app.models.notification import Notification
from app.models.user import User
from app.services.approval_expiry import expire_pending_posts
from app.services.render import run_render
from app.services.social_accounts import remove_account
from app.services.token_refresh import refresh_due_accounts
from tests.unit import test_publishing as pub
from tests.unit import test_render_service as rs
from tests.unit.test_render_service import FAILURES, adapters, started
from tests.unit.test_series_runs import NEXT_SLOT, PRODUCTION, SLOT
from tests.unit.test_topic_lifecycle import Life

pytestmark = pytest.mark.req("FR-13")
LIMIT = timedelta(minutes=1)

clock = rs.clock
user = rs.user


def created(db: Session, kind: NotificationType) -> list[tuple[int, datetime]]:
    rows = db.scalars(select(Notification).where(Notification.type == kind)).all()
    return [(n.related_id, n.created_at.replace(tzinfo=None)) for n in rows]


def within(at: datetime, event: datetime) -> bool:
    return timedelta(0) <= at - event.replace(tzinfo=None) <= LIMIT


@pytest.fixture
def life(db: Session, tmp_path: Path) -> Life:
    return Life(db, tmp_path)


def test_render_succeeded(db: Session, clock: FakeClock, user: User, tmp_path: Path) -> None:
    project, job = started(db, clock, user)
    run_render(db, clock, adapters(), tmp_path, job.id)
    [(related, at)] = created(db, NotificationType.RENDER_SUCCEEDED)
    assert related == project.id and within(at, clock.now())


def test_render_failed(db: Session, clock: FakeClock, user: User, tmp_path: Path) -> None:
    project, job = started(db, clock, user)
    run_render(db, clock, FAILURES[0][0], tmp_path, job.id)
    [(related, at)] = created(db, NotificationType.RENDER_FAILED)
    assert related == project.id and within(at, clock.now())


def test_post_published(db: Session, tmp_path: Path) -> None:
    env = pub.Env(db, tmp_path)
    post = env.post()
    env.clock.set(pub.AT)
    env.cycle(post)
    [(related, at)] = created(db, NotificationType.POST_PUBLISHED)
    assert related == post.id and within(at, env.clock.now())


def test_post_failed(db: Session, tmp_path: Path) -> None:
    env = pub.Env(db, tmp_path)
    env.faults.set_publish(PublishFault.PERMANENT)
    post = env.post()
    env.clock.set(pub.AT)
    env.cycle(post)
    assert post.status is PostStatus.FAILED
    [(related, at)] = created(db, NotificationType.POST_FAILED)
    assert related == post.id and within(at, env.clock.now())


def test_post_cancelled_by_system(life: Life) -> None:
    post = life.series_post(ApprovalMode.AUTO_PUBLISH)
    remove_account(life.db, life.clock, life.ig)
    [(related, at)] = created(life.db, NotificationType.POST_CANCELLED_BY_SYSTEM)
    assert related == post.id and within(at, life.clock.now())


def test_approval_required(life: Life) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    [(related, at)] = created(life.db, NotificationType.APPROVAL_REQUIRED)
    assert related == post.id and within(at, life.clock.now())


def test_post_expired(life: Life) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    now = SLOT - timedelta(minutes=59)
    life.clock.set(now)
    expire_pending_posts(life.db, life.clock, now)  # tick ≤ 60 sn'de bir (K-58)
    [(related, at)] = created(life.db, NotificationType.POST_EXPIRED)
    assert related == post.id and within(at, now)


def test_series_run_skipped(life: Life) -> None:
    life.series_post(ApprovalMode.MANUAL_APPROVAL)  # SLOT dolu; aynı hesapta 30 dk sonrası çakışır
    life.post_at(life.ig, NEXT_SLOT + timedelta(minutes=30), PostStatus.SCHEDULED)
    life.at(NEXT_SLOT - (SLOT - PRODUCTION))
    [(related, at)] = created(life.db, NotificationType.SERIES_RUN_SKIPPED)
    assert related == life.series.id and within(at, life.clock.now())


def test_series_paused_by_system(life: Life) -> None:
    life.series.social_account_id = None
    life.at(PRODUCTION)
    assert life.series.status is SeriesStatus.PAUSED
    [(related, at)] = created(life.db, NotificationType.SERIES_PAUSED_BY_SYSTEM)
    assert related == life.series.id and within(at, life.clock.now())


@pytest.mark.req("FR-22", "BR-23")
def test_account_reconnect_required(db: Session) -> None:
    """Yenileme kalıcı hatayla başarısız → bildirim, hemen (FR-13b'deki 1 dk sınırı içinde)."""
    from tests.unit.test_token_refresh import CIPHER, T0, FakePublisher, _account

    account = _account(db, expires_in=timedelta(minutes=5))
    clock = FakeClock(T0)
    publisher = FakePublisher(PublishError("PLATFORM_4XX", transient=False))
    refresh_due_accounts(db, clock, CIPHER, publisher)
    [(related, at)] = created(db, NotificationType.ACCOUNT_RECONNECT_REQUIRED)
    assert related == account.id and within(at, clock.now())


@pytest.mark.req("FR-23")
def test_trend_completed(db: Session) -> None:
    from tests.unit.test_trend_service import FakeWriter, idea, run

    report = run(db, FakeWriter([idea(1)]))
    [(related, _)] = created(db, NotificationType.TREND_COMPLETED)
    assert related == report.id


@pytest.mark.req("FR-23")
def test_trend_failed(db: Session) -> None:
    from tests.unit.test_trend_service import FakeWriter, run

    report = run(db, FakeWriter(queries=[]))
    [(related, _)] = created(db, NotificationType.TREND_FAILED)
    assert related == report.id


def test_every_type_is_covered() -> None:
    tested = {
        name.removeprefix("test_").upper()
        for name in globals()
        if name.startswith("test_") and name != "test_every_type_is_covered"
    }
    assert tested == {t.value for t in NotificationType}
