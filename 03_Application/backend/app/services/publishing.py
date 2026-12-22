"""Otomatik yayınlama (FR-12, BR-09; T10.2).

Akış:
1. Zamanlayıcı tick'i (`enqueue_due_posts`) vadesi gelmiş SCHEDULED ve bekleme süresi
   dolmuş RETRY_WAIT yayınları **koşullu UPDATE** ile PUBLISHING yapar (yalnızca hâlâ eski
   durumdaysa — FR-12e: aynı yayın iki kez alınamaz), deneme kaydını açar ve aynı işlemde
   bir yükleme işi kuyruğa ekler.
2. Yükleme işi (`run_publish`) platform adaptörünü çağırır (`call_platform`, 60 sn) ve
   sonucu Şekil 3 / BR-09'a göre işler: başarı → PUBLISHED; geçici hata ve deneme < 4 →
   RETRY_WAIT (+1 / +5 / +15 dk); kalıcı hata veya 4. başarısız deneme → FAILED.
3. Başlangıç kurtarması: yarım kalmış PUBLISHING → FAILED (`INTERRUPTED`).
Karar: K-43.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from sqlalchemy import or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from app.adapters.base import PublishError, UploadResult
from app.adapters.factory import AdapterFactory
from app.adapters.guard import call_platform
from app.clock import Clock
from app.enums import AttemptResult, NotificationType, PostStatus
from app.jobs.queue import enqueue
from app.jobs.worker import JobSystem
from app.models.post import PublishAttempt, ScheduledPost
from app.models.project import VideoProject
from app.models.social_account import SocialAccount
from app.rules.post_states import PostEvent, failure_outcome, next_status
from app.security import TokenCipher
from app.services.notifications import notify
from app.services.post_events import apply_post_event
from app.services.token_refresh import ACCOUNT_UNAVAILABLE, access_token_for

PUBLISH_JOB_KIND = "publish_post"
TICK_TASK_NAME = "publish_due_posts"
VIDEO_MISSING = "VIDEO_MISSING"
INTERRUPTED = "INTERRUPTED"

log = logging.getLogger("aivo.publishing")


def _claim(session: Session, post: ScheduledPost, now: datetime) -> bool:
    """FR-12e: yalnızca durum hâlâ aynıysa PUBLISHING yap (tek kazanan)."""
    result = session.execute(
        update(ScheduledPost)
        .where(ScheduledPost.id == post.id, ScheduledPost.status == post.status)
        .values(
            status=next_status(post.status, PostEvent.PUBLISH_STARTED),
            attempt_count=ScheduledPost.attempt_count + 1,
            next_attempt_at=None,
        )
        .execution_options(synchronize_session=False)
    )
    return cast("CursorResult[Any]", result).rowcount == 1


def enqueue_due_posts(session: Session, clock: Clock, now: datetime) -> list[int]:
    """Tick görevi (FR-12a): vadesi gelenleri sahiplenir, deneme açar, iş kuyruğa ekler."""
    due = session.scalars(
        select(ScheduledPost)
        .where(
            or_(
                (ScheduledPost.status == PostStatus.SCHEDULED)
                & (ScheduledPost.scheduled_at <= now),
                (ScheduledPost.status == PostStatus.RETRY_WAIT)
                & (ScheduledPost.next_attempt_at <= now),
            )
        )
        .order_by(ScheduledPost.scheduled_at, ScheduledPost.id)
    ).all()
    claimed: list[int] = []
    for post in due:
        if not _claim(session, post, now):
            continue  # başka bir worker aldı
        session.refresh(post)
        attempt = PublishAttempt(post_id=post.id, attempt_no=post.attempt_count, started_at=now)
        session.add(attempt)
        session.flush()
        enqueue(
            session,
            clock,
            PUBLISH_JOB_KIND,
            {"post_id": post.id, "attempt_no": attempt.attempt_no},
            dedupe_key=f"publish:{post.id}:{attempt.attempt_no}",
        )
        claimed.append(post.id)
    return claimed


def _attempt(session: Session, post_id: int, attempt_no: int) -> PublishAttempt | None:
    return session.scalar(
        select(PublishAttempt).where(
            PublishAttempt.post_id == post_id, PublishAttempt.attempt_no == attempt_no
        )
    )


def _upload(
    session: Session,
    factory: AdapterFactory,
    cipher: TokenCipher,
    media_dir: Path,
    post: ScheduledPost,
    now: datetime,
) -> UploadResult:
    """Yüklemeyi yapar; `PublishError` dışında istisna fırlatmaz."""
    account = session.get(SocialAccount, post.social_account_id) if post.social_account_id else None
    if account is None:
        raise PublishError(ACCOUNT_UNAVAILABLE, transient=False)  # BR-09: kalıcı
    publisher = factory.platform_publisher()
    # BR-23: belirteç dolmuşsa önce yenileme; olmazsa kalıcı ACCOUNT_NOT_AVAILABLE
    access_token = access_token_for(session, factory.clock, cipher, publisher, account)
    project = session.get_one(VideoProject, post.project_id)
    video = (media_dir / project.video_path) if project.video_path else None
    if video is None or not video.is_file():
        raise PublishError(VIDEO_MISSING, transient=False)
    result = call_platform(
        publisher.upload,
        platform=post.platform,
        access_token=access_token,
        video_path=video,
        caption=post.caption_text,
        title=project.script_title,  # FR-22d: YouTube başlığı
    )
    return result


def _owner_id(session: Session, post: ScheduledPost) -> int:
    return session.get_one(VideoProject, post.project_id).user_id


def _fail(session: Session, clock: Clock, post: ScheduledPost, now: datetime) -> None:
    apply_post_event(session, post, PostEvent.PUBLISH_FAILED, now)
    post.next_attempt_at = None
    notify(
        session,
        clock,
        user_id=_owner_id(session, post),
        type=NotificationType.POST_FAILED,
        related_id=post.id,
    )


def run_publish(
    session: Session,
    factory: AdapterFactory,
    cipher: TokenCipher,
    media_dir: Path,
    post_id: int,
    attempt_no: int,
) -> None:
    """Yükleme işi. Yayın PUBLISHING değilse veya deneme sonuçlanmışsa hiçbir şey yapmaz."""
    clock = factory.clock
    post = session.get(ScheduledPost, post_id)
    attempt = _attempt(session, post_id, attempt_no)
    if post is None or attempt is None or attempt.result is not None:
        return
    if post.status is not PostStatus.PUBLISHING:
        return
    try:
        result = _upload(session, factory, cipher, media_dir, post, clock.now())
    except PublishError as err:
        now = clock.now()
        attempt.result = (
            AttemptResult.TRANSIENT_ERROR if err.transient else AttemptResult.PERMANENT_ERROR
        )
        attempt.error_code = err.error_code[:40]
        outcome = failure_outcome(attempt_no, transient=err.transient)
        if outcome.status is PostStatus.RETRY_WAIT:
            apply_post_event(session, post, PostEvent.TRANSIENT_FAILURE, now)
            post.next_attempt_at = now + outcome.retry_after  # type: ignore[operator]
        else:
            _fail(session, clock, post, now)
        log.warning(
            "Yayın #%d deneme %d başarısız: %s → %s",
            post.id,
            attempt_no,
            err.error_code,
            post.status.value,
        )
        session.flush()
        return
    attempt.result = AttemptResult.SUCCEEDED
    apply_post_event(session, post, PostEvent.UPLOAD_SUCCEEDED, clock.now())
    post.platform_post_id = result.platform_post_id
    post.platform_url = result.url
    post.platform_visibility = result.visibility
    notify(
        session,
        clock,
        user_id=_owner_id(session, post),
        type=NotificationType.POST_PUBLISHED,
        related_id=post.id,
    )
    session.flush()


def recover_publishing(session: Session, clock: Clock, now: datetime) -> int:
    """NFR-06c: yeniden başlatmada yarım kalan PUBLISHING → FAILED (`INTERRUPTED`)."""
    posts = session.scalars(
        select(ScheduledPost).where(ScheduledPost.status == PostStatus.PUBLISHING)
    ).all()
    for post in posts:
        attempt = _attempt(session, post.id, post.attempt_count)
        if attempt is not None and attempt.result is None:
            attempt.result = AttemptResult.TRANSIENT_ERROR
            attempt.error_code = INTERRUPTED
        _fail(session, clock, post, now)
    session.flush()
    return len(posts)


def register_publishing(
    jobs: JobSystem, factory: AdapterFactory, cipher: TokenCipher, media_dir: Path
) -> None:
    clock = factory.clock

    def handle(session: Session, payload: dict[str, Any]) -> None:
        run_publish(
            session, factory, cipher, media_dir, int(payload["post_id"]), int(payload["attempt_no"])
        )

    def tick(session: Session, now: datetime) -> None:
        enqueue_due_posts(session, clock, now)

    def recover(session: Session, now: datetime) -> None:
        recover_publishing(session, clock, now)

    jobs.register(PUBLISH_JOB_KIND, handle)
    jobs.add_tick_task(TICK_TASK_NAME, tick)
    jobs.add_recovery_hook("publishing_interrupted", recover)
