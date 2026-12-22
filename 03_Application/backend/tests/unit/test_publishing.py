"""T10.2 — otomatik yayınlama (FR-12, BR-09, Şekil 3)."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.adapters.sandbox.publisher import TOKEN_PREFIX
from app.config import PublishFault
from app.enums import AttemptResult, NotificationType, PostStatus
from app.models.job import Job
from app.models.notification import Notification
from app.models.post import PublishAttempt, ScheduledPost
from app.models.project import VideoProject
from app.security import TokenCipher
from app.services.publishing import (
    PUBLISH_JOB_KIND,
    enqueue_due_posts,
    recover_publishing,
    run_publish,
)
from tests.conftest import TEST_ENCRYPTION_KEY, make_settings
from tests.unit.test_post_scheduling import World

AT = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-12")
F = PublishFault


class Env:
    def __init__(self, db: Session, tmp_path: Path) -> None:
        self.w = World(db)
        self.db = db
        self.clock = self.w.clock
        self.clock.set(AT - timedelta(minutes=1))
        self.media = tmp_path / "media"
        (self.media / "videos").mkdir(parents=True)
        (self.media / "videos" / "x.mp4").write_bytes(b"mp4")
        self.cipher = TokenCipher.from_settings(make_settings(tmp_path))
        self.faults = FaultInjector()
        self.factory = AdapterFactory(
            settings=make_settings(tmp_path), faults=self.faults, clock=self.clock
        )
        self.account = self.w.account()
        self.account.token_encrypted = self.cipher.encrypt(TOKEN_PREFIX + "abc")
        db.flush()

    def post(self, at: datetime = AT, status: PostStatus = PostStatus.SCHEDULED) -> ScheduledPost:
        return self.w.post_at(self.account, at, status, caption="Kış menümüz #kahve")

    def tick(self) -> list[int]:
        return enqueue_due_posts(self.db, self.clock, self.clock.now())

    def run(self, post: ScheduledPost) -> None:
        run_publish(self.db, self.factory, self.cipher, self.media, post.id, post.attempt_count)
        self.db.refresh(post)

    def cycle(self, post: ScheduledPost) -> None:
        assert self.tick() == [post.id]
        self.run(post)

    def attempts(self, post: ScheduledPost) -> list[tuple[int, AttemptResult | None, str | None]]:
        rows = self.db.scalars(
            select(PublishAttempt)
            .where(PublishAttempt.post_id == post.id)
            .order_by(PublishAttempt.attempt_no)
        ).all()
        return [(a.attempt_no, a.result, a.error_code) for a in rows]

    def notes(self) -> list[tuple[NotificationType, int]]:
        return [(n.type, n.related_id) for n in self.db.scalars(select(Notification)).all()]


@pytest.fixture
def env(db: Session, tmp_path: Path) -> Env:
    assert TEST_ENCRYPTION_KEY
    return Env(db, tmp_path)


def test_not_due_yet_is_not_claimed(env: Env) -> None:
    post = env.post()
    assert env.tick() == []
    env.clock.set(AT)
    assert env.tick() == [post.id]  # tam zamanında (≤ now)


def test_success_publishes_and_notifies(env: Env) -> None:
    """FR-12a–c: PUBLISHING → PUBLISHED, platform kimliği/URL, deneme kaydı, bildirim."""
    post = env.post()
    env.clock.set(AT)
    assert env.tick() == [post.id]
    env.db.refresh(post)
    assert (post.status, post.attempt_count) == (PostStatus.PUBLISHING, 1)
    jobs = env.db.scalars(select(Job)).all()
    assert [(j.kind, j.payload) for j in jobs] == [
        (PUBLISH_JOB_KIND, {"post_id": post.id, "attempt_no": 1})
    ]
    env.run(post)
    assert post.status is PostStatus.PUBLISHED
    assert post.platform_post_id and post.platform_post_id.startswith("sbx-")
    assert post.platform_url and post.platform_post_id in post.platform_url
    assert env.attempts(post) == [(1, AttemptResult.SUCCEEDED, None)]
    assert env.db.get(PublishAttempt, 1).started_at.replace(tzinfo=UTC) == AT  # type: ignore[union-attr]
    assert env.notes() == [(NotificationType.POST_PUBLISHED, post.id)]
    upload = env.factory.platform_publisher().uploads[-1]  # type: ignore[attr-defined]
    assert (upload.caption, upload.video_name) == ("Kış menümüz #kahve", "x.mp4")
    project = env.db.get_one(VideoProject, post.project_id)
    assert upload.title == project.script_title  # FR-22d: başlık senaryo başlığından
    assert post.platform_visibility is None  # sandbox görünürlük bildirmez


@pytest.mark.req("BR-09")
def test_three_transient_then_success(env: Env) -> None:
    """G, G, G, başarı: RETRY_WAIT 1 / 5 / 15 dk; bekleme dolmadan alınmaz."""
    env.faults.queue_publish([F.SERVER_ERROR, F.RATE_LIMIT, F.TIMEOUT, F.NONE])
    post = env.post()
    env.clock.set(AT)
    for delay in (1, 5, 15):
        env.cycle(post)
        assert post.status is PostStatus.RETRY_WAIT
        assert post.next_attempt_at.replace(tzinfo=UTC) == env.clock.now() + timedelta(  # type: ignore[union-attr]
            minutes=delay
        )
        env.clock.advance(timedelta(minutes=delay) - timedelta(seconds=1))
        assert env.tick() == []
        env.clock.advance(timedelta(seconds=1))
    env.cycle(post)
    assert post.status is PostStatus.PUBLISHED
    assert env.attempts(post) == [
        (1, AttemptResult.TRANSIENT_ERROR, "PLATFORM_5XX"),
        (2, AttemptResult.TRANSIENT_ERROR, "PLATFORM_429"),
        (3, AttemptResult.TRANSIENT_ERROR, "PLATFORM_TIMEOUT"),
        (4, AttemptResult.SUCCEEDED, None),
    ]
    assert env.notes() == [(NotificationType.POST_PUBLISHED, post.id)]


@pytest.mark.req("BR-09")
def test_four_transient_failures_fail(env: Env) -> None:
    env.faults.set_publish(F.SERVER_ERROR)
    post = env.post()
    env.clock.set(AT)
    for delay in (1, 5, 15):
        env.cycle(post)
        env.clock.advance(timedelta(minutes=delay))
    env.cycle(post)
    assert (post.status, post.attempt_count, post.next_attempt_at) == (PostStatus.FAILED, 4, None)
    assert [r for _, r, _ in env.attempts(post)] == [AttemptResult.TRANSIENT_ERROR] * 4
    assert env.notes() == [(NotificationType.POST_FAILED, post.id)]
    env.clock.advance(timedelta(days=1))
    assert env.tick() == []  # 5. deneme yok


@pytest.mark.req("BR-09")
def test_permanent_error_fails_immediately(env: Env) -> None:
    env.faults.queue_publish([F.PERMANENT])
    post = env.post()
    env.clock.set(AT)
    env.cycle(post)
    assert post.status is PostStatus.FAILED
    assert env.attempts(post) == [(1, AttemptResult.PERMANENT_ERROR, "PLATFORM_4XX")]
    assert env.notes() == [(NotificationType.POST_FAILED, post.id)]


@pytest.mark.req("BR-09", "FR-04")
@pytest.mark.parametrize("case", ["expired", "removed", "bad_token", "no_video"])
def test_account_and_video_problems_are_permanent(env: Env, case: str) -> None:
    """BR-09: geçersiz/süresi dolmuş belirteç kalıcı hata (K-43)."""
    post = env.post()
    env.clock.set(AT)
    assert env.tick() == [post.id]
    if case == "expired":
        env.account.token_expires_at = AT - timedelta(seconds=1)
    elif case == "removed":
        post.social_account_id = None
    elif case == "bad_token":
        env.account.token_encrypted = env.cipher.encrypt("baska-token")
    else:
        (env.media / "videos" / "x.mp4").unlink()
    env.db.flush()
    env.run(post)
    code = {
        "expired": "ACCOUNT_NOT_AVAILABLE",
        "removed": "ACCOUNT_NOT_AVAILABLE",
        "bad_token": "PLATFORM_4XX",
        "no_video": "VIDEO_MISSING",
    }[case]
    assert post.status is PostStatus.FAILED
    assert env.attempts(post) == [(1, AttemptResult.PERMANENT_ERROR, code)]


@pytest.mark.parametrize(
    "status",
    [s for s in PostStatus if s not in (PostStatus.SCHEDULED, PostStatus.RETRY_WAIT)],
)
def test_other_statuses_are_never_claimed(env: Env, status: PostStatus) -> None:
    env.post(at=AT - timedelta(hours=1), status=status)
    env.clock.set(AT)
    assert env.tick() == []


def test_claim_is_conditional_so_second_claimer_loses(env: Env) -> None:
    """FR-12e: durum değişmişse (başka worker aldıysa) aynı yayın ikinci kez alınmaz."""
    post = env.post()
    env.clock.set(AT)
    assert env.tick() == [post.id]
    assert env.tick() == []  # PUBLISHING artık vadesi gelmiş sayılmaz
    assert len(env.attempts(post)) == 1
    assert len(env.db.scalars(select(Job)).all()) == 1


def test_stale_job_does_nothing(env: Env) -> None:
    """İş tekrar çalışırsa (ör. kurtarma) sonuçlanmış denemeye dokunmaz."""
    post = env.post()
    env.clock.set(AT)
    env.cycle(post)
    run_publish(env.db, env.factory, env.cipher, env.media, post.id, 1)
    run_publish(env.db, env.factory, env.cipher, env.media, post.id, 9)
    run_publish(env.db, env.factory, env.cipher, env.media, 9999, 1)
    assert len(env.factory.platform_publisher().uploads) == 1  # type: ignore[attr-defined]


def test_cancelled_while_queued_job_skips(env: Env) -> None:
    post = env.post()
    env.clock.set(AT)
    env.tick()
    post.status = PostStatus.CANCELLED  # yapay: iş çalışmadan durum değişmiş
    env.db.flush()
    env.run(post)
    assert env.factory.platform_publisher().uploads == []  # type: ignore[attr-defined]


@pytest.mark.req("NFR-06")
def test_recovery_fails_interrupted_publishing(env: Env) -> None:
    post = env.post()
    env.clock.set(AT)
    env.tick()
    assert recover_publishing(env.db, env.clock, env.clock.now()) == 1
    env.db.refresh(post)
    assert post.status is PostStatus.FAILED
    assert env.attempts(post) == [(1, AttemptResult.TRANSIENT_ERROR, "INTERRUPTED")]
    assert env.notes() == [(NotificationType.POST_FAILED, post.id)]
    assert recover_publishing(env.db, env.clock, env.clock.now()) == 0


@pytest.mark.req("NFR-06")
def test_recovery_keeps_existing_attempt_result(env: Env) -> None:
    """Sonucu yazılmış ama yayın durumu güncellenmeden kesilen deneme: sonuç korunur."""
    post = env.post()
    env.clock.set(AT)
    env.tick()
    attempt = env.db.scalars(select(PublishAttempt)).one()
    attempt.result = AttemptResult.PERMANENT_ERROR
    attempt.error_code = "PLATFORM_4XX"
    env.db.flush()
    recover_publishing(env.db, env.clock, env.clock.now())
    env.db.refresh(post)
    assert post.status is PostStatus.FAILED
    assert env.attempts(post) == [(1, AttemptResult.PERMANENT_ERROR, "PLATFORM_4XX")]


def test_race_lost_between_select_and_claim(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """FR-12e: seçimden sonra başka worker yayını aldıysa koşullu UPDATE 0 satır → atlanır."""
    from sqlalchemy import update

    from app.services import publishing

    post = env.post()
    env.clock.set(AT)
    real_claim = publishing._claim

    def other_worker_first(session: Session, p: ScheduledPost, now: datetime) -> bool:
        session.execute(
            update(ScheduledPost)
            .where(ScheduledPost.id == p.id)
            .values(status=PostStatus.PUBLISHING)
            .execution_options(synchronize_session=False)
        )
        return real_claim(session, p, now)

    monkeypatch.setattr(publishing, "_claim", other_worker_first)
    assert env.tick() == []
    assert env.attempts(post) == []
    assert env.db.scalars(select(Job)).all() == []
