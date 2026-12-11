"""Seri çalıştırması tetikleme (FR-18a, b; SRS 5.5; BR-16; T12.2)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import (
    ApprovalMode,
    Language,
    NotificationType,
    PauseReason,
    Platform,
    PostStatus,
    RenderJobStatus,
    SeriesRunStatus,
    SeriesStatus,
    TopicStatus,
    VisualStyle,
    Voice,
)
from app.models.job import Job
from app.models.notification import Notification
from app.models.render_job import RenderJob
from app.models.series import Series, SeriesRun, SeriesTopic
from app.models.social_account import SocialAccount
from app.services import series_runs
from app.services.series_runs import (
    PRODUCTION_JOB_KIND,
    TICK_TASK_NAME,
    pending_slots,
    register_series_runs,
    start_run,
    trigger_due_runs,
)
from tests.unit.test_post_scheduling import World

pytestmark = pytest.mark.req("FR-18")

# 10.01.2027 Pazar 12:00 İstanbul. Salı 12.01 18:00 İst = 15:00 UTC; üretim Pzt 11.01 15:00 UTC
ACTIVATED = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
SLOT = datetime(2027, 1, 12, 15, 0, tzinfo=UTC)
PRODUCTION = SLOT - timedelta(hours=24)
NEXT_SLOT = SLOT + timedelta(days=7)


class Env(World):
    def __init__(self, db: Session) -> None:
        super().__init__(db)
        self.clock.set(ACTIVATED)
        self.ig = self.account(Platform.INSTAGRAM_REELS)
        self.series = self.add_series(self.ig)
        self.topic("V60 ile filtre kahve")
        self.topic("Soğuk demleme nasıl yapılır")

    def add_series(self, account: SocialAccount | None, days: list[str] | None = None) -> Series:
        s = Series(
            user_id=self.user.id,
            name="Demleme ipuçları",
            pillar="Kahve demleme ipuçları",
            social_account_id=account.id if account else None,
            days=days or ["TUE"],
            time="18:00",
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            approval_mode=ApprovalMode.MANUAL_APPROVAL,
            status=SeriesStatus.ACTIVE,
            activated_at=ACTIVATED,
            created_at=ACTIVATED,
            updated_at=ACTIVATED,
        )
        self.db.add(s)
        self.db.flush()
        return s

    def topic(self, text: str) -> SeriesTopic:
        n = len(self.db.scalars(select(SeriesTopic)).all())
        t = SeriesTopic(
            series_id=self.series.id,
            text=text,
            position=n,
            status=TopicStatus.QUEUED,
            created_at=ACTIVATED,
        )
        self.db.add(t)
        self.db.flush()
        return t

    def at(self, now: datetime) -> list[int]:
        self.clock.set(now)
        return trigger_due_runs(self.db, self.clock, now)

    def runs(self) -> list[tuple[datetime, SeriesRunStatus, str | None]]:
        rows = self.db.scalars(select(SeriesRun).order_by(SeriesRun.slot_at)).all()
        return [(r.slot_at, r.status, r.reason) for r in rows]

    def notes(self) -> list[tuple[NotificationType, int | None]]:
        rows = self.db.scalars(select(Notification).order_by(Notification.id)).all()
        return [(n.type, n.related_id) for n in rows]

    def jobs(self) -> list[dict[str, object]]:
        rows = self.db.scalars(select(Job).where(Job.kind == PRODUCTION_JOB_KIND)).all()
        return [dict(j.payload) for j in rows]

    def statuses(self) -> list[tuple[str, TopicStatus]]:
        rows = self.db.scalars(select(SeriesTopic).order_by(SeriesTopic.id)).all()
        return [(t.text, t.status) for t in rows]


@pytest.fixture
def env(db: Session) -> Env:
    return Env(db)


@pytest.mark.req("BR-16")
def test_nothing_before_production_time(env: Env) -> None:
    assert env.at(PRODUCTION - timedelta(seconds=1)) == []
    assert env.runs() == []


@pytest.mark.req("BR-16")
def test_s5_production_starts_at_production_time(env: Env) -> None:
    """S5: kuyruk başı IN_PROGRESS, çalıştırma RUNNING, üretim işi kuyrukta (FR-18c → T12.3)."""
    [run_id] = env.at(PRODUCTION)
    run = env.db.get_one(SeriesRun, run_id)
    assert (run.slot_at, run.status, run.reason, run.finished_at) == (
        SLOT,
        SeriesRunStatus.RUNNING,
        None,
        None,
    )
    assert env.statuses() == [
        ("V60 ile filtre kahve", TopicStatus.IN_PROGRESS),
        ("Soğuk demleme nasıl yapılır", TopicStatus.QUEUED),
    ]
    assert run.topic_id == env.db.scalars(select(SeriesTopic.id)).first()
    assert env.jobs() == [{"run_id": run_id}]
    assert env.series.status is SeriesStatus.ACTIVE
    assert env.notes() == []


def test_one_run_per_slot(env: Env) -> None:
    """FR-18a: aynı seri ve slot için tek çalıştırma (tekrarlanan tick + yarış)."""
    env.at(PRODUCTION)
    assert env.at(PRODUCTION + timedelta(minutes=1)) == []
    assert env.at(PRODUCTION + timedelta(hours=5)) == []
    # Başka bir worker'ın aynı slotu eklediği yarış: benzersiz kısıt → None, yan etki yok
    assert start_run(env.db, env.clock, env.series, SLOT) is None
    assert len(env.runs()) == 1
    assert len(env.jobs()) == 1
    assert env.statuses()[1][1] is TopicStatus.QUEUED


@pytest.mark.req("BR-16")
def test_activated_after_production_time_skips_slot(env: Env) -> None:
    env.series.activated_at = PRODUCTION + timedelta(seconds=1)
    assert env.at(PRODUCTION + timedelta(hours=1)) == []
    assert env.at(NEXT_SLOT - timedelta(hours=24)) != []
    assert [r[0] for r in env.runs()] == [NEXT_SLOT]


@pytest.mark.req("BR-16")
def test_activated_exactly_at_production_time_runs(env: Env) -> None:
    env.series.activated_at = PRODUCTION
    assert len(env.at(PRODUCTION)) == 1


def test_next_week_slot_after_previous_run(env: Env) -> None:
    env.at(PRODUCTION)
    assert pending_slots(env.db, env.series, NEXT_SLOT - timedelta(hours=25)) == []
    assert env.at(NEXT_SLOT - timedelta(hours=24)) != []
    assert [r[0] for r in env.runs()] == [SLOT, NEXT_SLOT]


@pytest.mark.req("FR-16")
def test_s1_account_not_available_pauses_series(env: Env) -> None:
    env.ig.token_expires_at = PRODUCTION - timedelta(minutes=1)
    env.at(PRODUCTION)
    assert env.runs() == [(SLOT, SeriesRunStatus.SKIPPED, "ACCOUNT_NOT_AVAILABLE")]
    assert (env.series.status, env.series.pause_reason) == (
        SeriesStatus.PAUSED,
        PauseReason.ACCOUNT_NOT_AVAILABLE,
    )
    assert env.notes() == [(NotificationType.SERIES_PAUSED_BY_SYSTEM, env.series.id)]
    assert all(s is TopicStatus.QUEUED for _, s in env.statuses())
    assert env.jobs() == []


def test_s1_removed_account(env: Env) -> None:
    env.series.social_account_id = None
    env.at(PRODUCTION)
    assert env.runs() == [(SLOT, SeriesRunStatus.SKIPPED, "ACCOUNT_NOT_AVAILABLE")]


def test_s2_queue_empty_pauses_series(env: Env) -> None:
    for t in env.db.scalars(select(SeriesTopic)).all():
        t.status = TopicStatus.REMOVED
    env.at(PRODUCTION)
    assert env.runs() == [(SLOT, SeriesRunStatus.SKIPPED, "QUEUE_EMPTY")]
    assert env.series.pause_reason is PauseReason.QUEUE_EMPTY
    assert env.notes() == [(NotificationType.SERIES_PAUSED_BY_SYSTEM, env.series.id)]


@pytest.mark.req("BR-03")
def test_s3_quota_exceeded_pauses_series(env: Env) -> None:
    project = env.project()
    env.db.add_all(
        RenderJob(project_id=project.id, status=RenderJobStatus.SUCCEEDED, started_at=ACTIVATED)
        for _ in range(10)
    )
    env.at(PRODUCTION)
    assert env.runs() == [(SLOT, SeriesRunStatus.SKIPPED, "QUOTA_EXCEEDED")]
    assert env.series.pause_reason is PauseReason.QUOTA_EXCEEDED
    assert all(s is TopicStatus.QUEUED for _, s in env.statuses())


@pytest.mark.req("BR-06")
@pytest.mark.parametrize(
    ("offset", "conflict"),
    [(timedelta(minutes=59), True), (timedelta(minutes=-59), True), (timedelta(minutes=60), False)],
)
def test_s4_schedule_conflict_keeps_series_active(
    env: Env, offset: timedelta, conflict: bool
) -> None:
    env.post_at(env.ig, SLOT + offset, PostStatus.SCHEDULED)
    env.at(PRODUCTION)
    if conflict:
        assert env.runs() == [(SLOT, SeriesRunStatus.SKIPPED, "SCHEDULE_CONFLICT")]
        assert env.series.status is SeriesStatus.ACTIVE
        assert env.notes() == [(NotificationType.SERIES_RUN_SKIPPED, env.series.id)]
        assert all(s is TopicStatus.QUEUED for _, s in env.statuses())
        assert env.jobs() == []
    else:
        assert env.runs()[0][1] is SeriesRunStatus.RUNNING


def test_s4_ignores_inactive_posts_on_account(env: Env) -> None:
    env.post_at(env.ig, SLOT, PostStatus.CANCELLED)
    env.at(PRODUCTION)
    assert env.runs()[0][1] is SeriesRunStatus.RUNNING


def test_missed_slots_after_downtime(env: Env) -> None:
    """K-52: sunucu kapalı kaldı; slot zamanı geçmiş/15 dk'dan yakın → SKIPPED (pencere), seri
    ACTIVE; üretim zamanı gelmiş sonraki slot normal üretilir."""
    env.series.days = ["MON", "TUE"]  # Pzt 11.01 ve Salı 12.01, 18:00 İst (15:00 UTC)
    now = SLOT - timedelta(minutes=10)  # Salı 17:50: Pzt slotu geçti, Salı slotu 10 dk sonra
    created = env.at(now)
    mon = SLOT - timedelta(days=1)
    assert env.runs() == [
        (mon, SeriesRunStatus.SKIPPED, "SCHEDULE_OUT_OF_WINDOW"),
        (SLOT, SeriesRunStatus.SKIPPED, "SCHEDULE_OUT_OF_WINDOW"),
    ]
    assert len(created) == 2
    assert env.series.status is SeriesStatus.ACTIVE
    # Pzt 18.01 slotunun üretim zamanı 17.01 15:00 UTC
    env.at(datetime(2027, 1, 17, 15, 0, tzinfo=UTC))
    assert env.runs()[-1] == (mon + timedelta(days=7), SeriesRunStatus.RUNNING, None)


def test_pause_stops_remaining_slots_in_same_tick(env: Env) -> None:
    env.series.days = ["MON", "TUE"]
    env.ig.token_expires_at = ACTIVATED + timedelta(minutes=1)
    env.at(SLOT - timedelta(hours=1))
    assert len(env.runs()) == 1  # S1 → seri PAUSED, Salı slotu denenmez


def test_paused_and_stopped_series_ignored(env: Env) -> None:
    env.series.status = SeriesStatus.PAUSED
    assert env.at(PRODUCTION) == []
    env.series.status = SeriesStatus.STOPPED
    assert env.at(PRODUCTION) == []


def test_reactivation_starts_from_new_activation(env: Env) -> None:
    """Duraklatılan sürede üretim zamanı geçen slotlar yeniden aktifleştirmede üretilmez."""
    env.series.activated_at = None  # eski kayıt / hiç aktifleştirilmemiş
    assert env.at(PRODUCTION) == []
    env.series.activated_at = NEXT_SLOT - timedelta(hours=30)
    env.at(NEXT_SLOT - timedelta(hours=24))
    assert [r[0] for r in env.runs()] == [NEXT_SLOT]


def test_several_series_processed(env: Env) -> None:
    yt = env.account(Platform.YOUTUBE_SHORTS)
    other = env.add_series(yt, days=["TUE"])
    env.db.add(
        SeriesTopic(
            series_id=other.id,
            text="Kış menüsü",
            position=0,
            status=TopicStatus.QUEUED,
            created_at=ACTIVATED,
        )
    )
    assert len(env.at(PRODUCTION)) == 2


def test_register_adds_tick_task(env: Env) -> None:
    class FakeJobs:
        def __init__(self) -> None:
            self.tasks: dict[str, object] = {}

        def add_tick_task(self, name: str, task: object) -> None:
            self.tasks[name] = task

    jobs = FakeJobs()
    register_series_runs(jobs, env.clock)  # type: ignore[arg-type]
    task = jobs.tasks[TICK_TASK_NAME]
    env.clock.set(PRODUCTION)
    task(env.db, PRODUCTION)  # type: ignore[operator]
    assert len(env.runs()) == 1
    assert series_runs.PRODUCTION_JOB_KIND == "series_production"


def test_tick_skips_slot_taken_by_other_worker(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(series_runs, "start_run", lambda *a: None)
    assert env.at(PRODUCTION) == []


# --- Seri durdurma (FR-16d, SRS 5.6) ---------------------------------------------------


def _produced(env: Env, slot: datetime, status: PostStatus, topic: SeriesTopic | None) -> int:
    """Serinin bir çalıştırmasının ürettiği proje + yayın (hat T12.3'te; burada elle)."""
    post = env.post_at(env.ig, slot, status)
    if topic is not None:
        topic.status = TopicStatus.IN_PROGRESS
    env.db.add(
        SeriesRun(
            series_id=env.series.id,
            slot_at=slot,
            topic_id=topic.id if topic else None,
            status=SeriesRunStatus.COMPLETED,
            project_id=post.project_id,
            post_id=post.id,
            created_at=ACTIVATED,
        )
    )
    env.db.flush()
    return post.id


@pytest.mark.req("FR-16")
def test_stop_cancels_pending_and_scheduled_posts_and_requeues_topics(env: Env) -> None:
    from app.models.post import ScheduledPost
    from app.services.series import stop_series

    t1, t2 = env.db.scalars(select(SeriesTopic).order_by(SeriesTopic.id)).all()
    t3 = env.topic("Latte art")
    t4 = env.topic("Espresso")
    pending = _produced(env, SLOT, PostStatus.PENDING_APPROVAL, t1)
    scheduled = _produced(env, NEXT_SLOT, PostStatus.SCHEDULED, t2)
    published = _produced(env, SLOT - timedelta(days=7), PostStatus.PUBLISHED, None)
    retry = _produced(env, SLOT - timedelta(days=14), PostStatus.RETRY_WAIT, t3)
    manual = env.post_at(env.ig, SLOT + timedelta(days=1), PostStatus.SCHEDULED).id

    stop_series(env.db, env.clock, env.user, env.series.id)

    def status(pid: int) -> PostStatus:
        return env.db.get_one(ScheduledPost, pid).status

    assert status(pending) is PostStatus.CANCELLED
    assert status(scheduled) is PostStatus.CANCELLED
    assert status(published) is PostStatus.PUBLISHED
    assert status(retry) is PostStatus.RETRY_WAIT  # FR-16d yalnızca PENDING_APPROVAL/SCHEDULED
    assert status(manual) is PostStatus.SCHEDULED  # seriye ait değil
    assert env.series.status is SeriesStatus.STOPPED
    # konular kuyruğun başına, aralarındaki eski sırayla (önce slotu erken olan)
    queued = env.db.scalars(
        select(SeriesTopic.text)
        .where(SeriesTopic.status == TopicStatus.QUEUED)
        .order_by(SeriesTopic.position)
    ).all()
    assert queued == ["V60 ile filtre kahve", "Soğuk demleme nasıl yapılır", "Espresso"]
    assert t3.status is TopicStatus.IN_PROGRESS
    assert t4.status is TopicStatus.QUEUED
    assert env.notes() == []


def test_stop_leaves_non_in_progress_topic(env: Env) -> None:
    from app.services.series import stop_series

    t1 = env.db.scalars(select(SeriesTopic)).first()
    assert t1 is not None
    _produced(env, SLOT, PostStatus.SCHEDULED, t1)
    t1.status = TopicStatus.REMOVED  # beklenmedik durum: dokunulmaz
    stop_series(env.db, env.clock, env.user, env.series.id)
    assert t1.status is TopicStatus.REMOVED
