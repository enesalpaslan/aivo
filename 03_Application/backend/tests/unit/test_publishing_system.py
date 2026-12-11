"""T10.3 — otomatik yayınlama, iş sistemi üzerinden uçtan uca (tick → iş kuyruğu → yükleme).

Dosya tabanlı SQLite ve gerçek thread'lerle iki worker'ın aynı anda çalışması (FR-12e),
her hata sınıfının BR-09 sonucu ve bildirimler (FR-13b) burada doğrulanır.
"""

import threading
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.adapters.sandbox.publisher import TOKEN_PREFIX
from app.clock import FakeClock
from app.config import PublishFault
from app.db import Base, create_db_engine, make_session_factory
from app.enums import (
    AttemptResult,
    Language,
    NotificationType,
    Platform,
    PostStatus,
    ProjectStatus,
    Role,
    VisualStyle,
    Voice,
)
from app.jobs.worker import JobSystem
from app.models.job import Job
from app.models.notification import Notification
from app.models.post import PublishAttempt, ScheduledPost
from app.models.project import VideoProject
from app.models.social_account import SocialAccount
from app.models.user import User
from app.security import TokenCipher
from app.services.publishing import register_publishing
from tests.conftest import make_settings

T0 = datetime(2027, 3, 1, 10, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-12")
F = PublishFault


class Rig:
    """Bir veritabanı dosyası + bir veya daha fazla bağımsız worker (JobSystem)."""

    def __init__(self, tmp_path: Path) -> None:
        self.tmp = tmp_path
        self.clock = FakeClock(T0)
        self.settings = make_settings(tmp_path, database_url=f"sqlite:///{tmp_path / 'p.db'}")
        self.cipher = TokenCipher.from_settings(self.settings)
        self.engines: list[Engine] = []
        self.media = tmp_path / "media"
        (self.media / "videos").mkdir(parents=True)
        (self.media / "videos" / "v.mp4").write_bytes(b"mp4")
        self.factory = self._session_factory()
        Base.metadata.create_all(self.engines[0])

    def _session_factory(self) -> sessionmaker[Session]:
        engine = create_db_engine(self.settings.database_url)
        self.engines.append(engine)
        return make_session_factory(engine)

    def worker(self, name: str) -> tuple[JobSystem, AdapterFactory]:
        adapters = AdapterFactory(settings=self.settings, faults=FaultInjector(), clock=self.clock)
        system = JobSystem(self._session_factory(), self.clock, worker_id=name)
        register_publishing(system, adapters, self.cipher, self.media)
        return system, adapters

    def posts(self, n: int, offset: timedelta = timedelta(0)) -> list[int]:
        with self.factory() as s:
            user = User(
                email="elif@kahveci.test", password_hash="x", role=Role.BUSINESS, created_at=T0
            )
            s.add(user)
            s.flush()
            project = VideoProject(
                user_id=user.id,
                topic="Kahve",
                target_platforms=[Platform.TIKTOK],
                language=Language.TR,
                voice=Voice.TR_FEMALE,
                visual_style=VisualStyle.MINIMAL,
                target_duration=30,
                status=ProjectStatus.RENDERED,
                video_path="videos/v.mp4",
                video_duration=30.0,
                created_at=T0,
                updated_at=T0,
            )
            account = SocialAccount(
                user_id=user.id,
                platform=Platform.TIKTOK,
                platform_account_id="tt-1",
                handle="@moda",
                token_encrypted=self.cipher.encrypt(TOKEN_PREFIX + "x"),
                token_expires_at=T0 + timedelta(days=60),
                created_at=T0,
            )
            s.add_all([project, account])
            s.flush()
            ids = []
            for i in range(n):
                post = ScheduledPost(
                    project_id=project.id,
                    social_account_id=account.id,
                    platform=Platform.TIKTOK,
                    account_handle="@moda",
                    scheduled_at=T0 + offset + timedelta(hours=i),
                    caption_text=f"Yayın {i}",
                    status=PostStatus.SCHEDULED,
                    created_at=T0,
                )
                s.add(post)
                s.flush()
                ids.append(post.id)
            s.commit()
            self.user_id = user.id
            return ids

    def count(self, model: type[Base]) -> int:
        with self.factory() as s:
            return s.scalar(select(func.count()).select_from(model)) or 0

    def close(self) -> None:
        for engine in self.engines:
            engine.dispose()


@pytest.fixture
def rig(tmp_path: Path) -> Rig:
    r = Rig(tmp_path)
    yield r  # type: ignore[misc]
    r.close()


def _parallel(*targets: object) -> None:
    errors: list[BaseException] = []

    def wrap(fn: object) -> None:
        try:
            fn()  # type: ignore[operator]
        except BaseException as exc:  # pragma: no cover — yalnızca başarısızlıkta
            errors.append(exc)

    threads = [threading.Thread(target=wrap, args=(t,)) for t in targets]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


def test_two_workers_at_once_start_a_single_attempt_per_post(rig: Rig) -> None:
    """FR-12e: iki worker aynı anda tick + iş işler → her yayın için tek deneme, tek yükleme."""
    ids = rig.posts(12, offset=-timedelta(hours=12))  # hepsinin vadesi geçmiş
    (a, pa), (b, pb) = rig.worker("w-a"), rig.worker("w-b")

    def run(system: JobSystem) -> None:
        for _ in range(5):
            system.tick()
            system.drain()

    _parallel(lambda: run(a), lambda: run(b))
    assert rig.count(PublishAttempt) == len(ids)
    assert rig.count(Job) == len(ids)
    uploads = pa.platform_publisher().uploads + pb.platform_publisher().uploads  # type: ignore[attr-defined]
    assert sorted(u.caption for u in uploads) == sorted(f"Yayın {i}" for i in range(12))
    with rig.factory() as s:
        statuses = set(s.scalars(select(ScheduledPost.status)).all())
        attempt_nos = set(s.scalars(select(PublishAttempt.attempt_no)).all())
    assert (statuses, attempt_nos) == ({PostStatus.PUBLISHED}, {1})


@pytest.mark.req("BR-09", "FR-13")
@pytest.mark.parametrize(
    ("fault", "status", "result", "code", "notification"),
    [
        (
            F.NONE,
            PostStatus.PUBLISHED,
            AttemptResult.SUCCEEDED,
            None,
            NotificationType.POST_PUBLISHED,
        ),
        (F.RATE_LIMIT, PostStatus.RETRY_WAIT, AttemptResult.TRANSIENT_ERROR, "PLATFORM_429", None),
        (F.TIMEOUT, PostStatus.RETRY_WAIT, AttemptResult.TRANSIENT_ERROR, "PLATFORM_TIMEOUT", None),
        (
            F.SERVER_ERROR,
            PostStatus.RETRY_WAIT,
            AttemptResult.TRANSIENT_ERROR,
            "PLATFORM_5XX",
            None,
        ),
        (
            F.PERMANENT,
            PostStatus.FAILED,
            AttemptResult.PERMANENT_ERROR,
            "PLATFORM_4XX",
            NotificationType.POST_FAILED,
        ),
    ],
)
def test_error_classes_through_job_system(
    rig: Rig,
    fault: PublishFault,
    status: PostStatus,
    result: AttemptResult,
    code: str | None,
    notification: NotificationType | None,
) -> None:
    """BR-09 sınıflandırması: 429 ve zaman aşımı geçici, 429 dışı 4xx kalıcı."""
    [post_id] = rig.posts(1)
    system, adapters = rig.worker("w")
    adapters.faults.queue_publish([fault])
    assert system.run_pending() == 1
    with rig.factory() as s:
        post = s.get_one(ScheduledPost, post_id)
        attempt = s.scalars(select(PublishAttempt)).one()
        notes = [(n.type, n.related_id, n.user_id) for n in s.scalars(select(Notification))]
    assert (post.status, attempt.result, attempt.error_code) == (status, result, code)
    expected = [(notification, post_id, rig.user_id)] if notification else []
    assert notes == expected


@pytest.mark.req("BR-09", "FR-13")
def test_full_retry_ladder_with_clock(rig: Rig) -> None:
    """G, G, G, G → FAILED: denemeler +1, +5, +15 dk'da; tek POST_FAILED bildirimi."""
    [post_id] = rig.posts(1)
    system, adapters = rig.worker("w")
    adapters.faults.set_publish(F.SERVER_ERROR)
    system.run_pending()
    for delay in (1, 5, 15):
        rig.clock.advance(timedelta(minutes=delay) - timedelta(seconds=1))
        assert system.run_pending() == 0  # bekleme dolmadan deneme yok
        rig.clock.advance(timedelta(seconds=1))
        assert system.run_pending() == 1
    with rig.factory() as s:
        attempts = s.scalars(select(PublishAttempt).order_by(PublishAttempt.attempt_no)).all()
        starts = [a.started_at.replace(tzinfo=UTC) for a in attempts]
        post = s.get_one(ScheduledPost, post_id)
        notes = [n.type for n in s.scalars(select(Notification))]
    assert [b - a for a, b in pairwise(starts)] == [timedelta(minutes=m) for m in (1, 5, 15)]
    assert post.status is PostStatus.FAILED
    assert notes == [NotificationType.POST_FAILED]
