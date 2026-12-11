"""Seri çalıştırması tetikleme (FR-18a, b; SRS 5.5; T12.2).

Tick görevi her ACTIVE seri için üretim zamanı gelmiş slotları bulur ve her slot için
**tek** `SeriesRun` oluşturur (benzersiz kısıt: seri + slot). Karar tablosu:
S1–S3 → SKIPPED + seri sistem tarafından PAUSED (+ SERIES_PAUSED_BY_SYSTEM);
S4 → SKIPPED + SERIES_RUN_SKIPPED, seri ACTIVE; S5 → kuyruk başı konu IN_PROGRESS,
çalıştırma RUNNING ve üretim işi kuyruğa eklenir (hat T12.3'te).
"""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import NotificationType, PostStatus, SeriesRunStatus, SeriesStatus, TopicStatus
from app.errors import AppError
from app.jobs.queue import enqueue
from app.jobs.worker import JobSystem
from app.models.post import ScheduledPost
from app.models.series import Series, SeriesRun, SeriesTopic
from app.models.user import User
from app.rules.post_states import PostEvent
from app.rules.series_runs import RunDecision, decide_run
from app.rules.slots import due_slots, next_slot, production_time
from app.schemas.series_runs import SeriesRunOut
from app.services import topics
from app.services.notifications import notify
from app.services.post_events import STATUS_HOOKS, apply_post_event
from app.services.posts import ensure_slot
from app.services.quota import get_quota
from app.services.series import STOP_HOOKS, account_usable, system_pause
from app.services.series_production import PRODUCTION_JOB_KIND

TICK_TASK_NAME = "series_runs"


def pending_slots(session: Session, series: Series, now: datetime) -> list[datetime]:
    """Üretim zamanı gelmiş ve henüz çalıştırması olmayan slotlar (BR-16, K-52)."""
    if series.activated_at is None:
        return []
    since = series.activated_at
    last = session.scalar(
        select(func.max(SeriesRun.slot_at)).where(SeriesRun.series_id == series.id)
    )
    if last is not None:
        since = max(since, production_time(last) + timedelta(microseconds=1))
    return due_slots(series.days, series.time, active_since=since, now=now)


def _slot_error(session: Session, account_id: int, slot: datetime, now: datetime) -> str | None:
    try:
        ensure_slot(session, account_id, slot, now)
    except AppError as err:
        return err.code
    return None


def evaluate(session: Session, clock: Clock, series: Series, slot: datetime) -> RunDecision:
    """D1→D4 sırasıyla; önceki koşul sağlanmazsa sonrakiler hesaplanmaz."""
    now = clock.now()
    account_ok = account_usable(session, series, clock)
    has_topic = account_ok and bool(topics.queued(session, series.id))
    quota_ok = (
        has_topic and get_quota(session, clock, session.get_one(User, series.user_id)).available
    )
    account_id = series.social_account_id
    slot_error = (
        _slot_error(session, account_id, slot, now) if quota_ok and account_id is not None else None
    )
    return decide_run(
        account_active=account_ok, has_topic=has_topic, quota_ok=quota_ok, slot_error=slot_error
    )


def _insert_run(session: Session, run: SeriesRun) -> bool:
    """Aynı (seri, slot) için başka bir tick önce davrandıysa False (FR-18a)."""
    try:
        with session.begin_nested():
            session.add(run)
            session.flush()
    except IntegrityError:
        return False
    return True


def start_run(session: Session, clock: Clock, series: Series, slot: datetime) -> SeriesRun | None:
    decision = evaluate(session, clock, series, slot)
    now = clock.now()
    run = SeriesRun(
        series_id=series.id,
        slot_at=slot,
        status=SeriesRunStatus.RUNNING if decision.produce else SeriesRunStatus.SKIPPED,
        reason=decision.reason,
        created_at=now,
        finished_at=None if decision.produce else now,
    )
    if not _insert_run(session, run):
        return None
    if decision.produce:  # S5
        topic = topics.take_head(session, series.id)
        run.topic_id = topic.id if topic else None
        session.flush()
        enqueue(
            session,
            clock,
            PRODUCTION_JOB_KIND,
            {"run_id": run.id},
            dedupe_key=f"series_run:{run.id}",
        )
    elif decision.pause_reason is not None:  # S1–S3
        system_pause(session, clock, series, decision.pause_reason)
    else:  # S4
        notify(
            session,
            clock,
            user_id=series.user_id,
            type=NotificationType.SERIES_RUN_SKIPPED,
            related_id=series.id,
        )
    return run


def trigger_due_runs(session: Session, clock: Clock, now: datetime) -> list[int]:
    """Tick görevi (FR-18a): oluşturulan çalıştırmaların kimlikleri, slot sırasıyla."""
    created: list[int] = []
    active = session.scalars(
        select(Series).where(Series.status == SeriesStatus.ACTIVE).order_by(Series.id)
    ).all()
    for series in active:
        for slot in pending_slots(session, series, now):
            run = start_run(session, clock, series, slot)
            if run is not None:
                created.append(run.id)
            if series.status is not SeriesStatus.ACTIVE:
                break  # S1–S3 seriyi duraklattı
    return created


def run_next_slot(session: Session, clock: Clock, series: Series) -> SeriesRun:
    """C-07a (test modu): şu andan ve son çalıştırmanın slotundan sonraki ilk slot için
    çalıştırmayı **hemen** başlatır; karar tablosu (5.5) aynen uygulanır (K-55)."""
    if series.status is not SeriesStatus.ACTIVE:
        raise AppError("SERIES_STATE_INVALID")
    after = clock.now()
    last = session.scalar(
        select(func.max(SeriesRun.slot_at)).where(SeriesRun.series_id == series.id)
    )
    if last is not None:
        after = max(after, last)
    run = start_run(session, clock, series, next_slot(series.days, series.time, after))
    if run is None:  # aynı anda başka bir istek aynı slotu aldı
        raise AppError("SERIES_STATE_INVALID")
    return run


def list_runs(session: Session, series: Series) -> list[SeriesRunOut]:
    """FR-18e: serinin tüm çalıştırmaları, en yeni slot önce (konu metni ve yayın durumuyla)."""
    rows = session.execute(
        select(SeriesRun, SeriesTopic.text, ScheduledPost.status)
        .outerjoin(SeriesTopic, SeriesTopic.id == SeriesRun.topic_id)
        .outerjoin(ScheduledPost, ScheduledPost.id == SeriesRun.post_id)
        .where(SeriesRun.series_id == series.id)
        .order_by(SeriesRun.slot_at.desc(), SeriesRun.id.desc())
    ).all()
    return [
        SeriesRunOut(
            id=run.id,
            slot_at=run.slot_at,
            topic_id=run.topic_id,
            topic_text=text,
            status=run.status,
            reason=run.reason,
            project_id=run.project_id,
            post_id=run.post_id,
            post_status=post_status,
            created_at=run.created_at,
            finished_at=run.finished_at,
        )
        for run, text, post_status in rows
    ]


def register_series_runs(jobs: JobSystem, clock: Clock) -> None:
    def tick(session: Session, now: datetime) -> None:
        trigger_due_runs(session, clock, now)

    jobs.add_tick_task(TICK_TASK_NAME, tick)


# --- Seri durdurma (FR-16d, SRS 5.6; K-52) ---------------------------------------------

CANCELLABLE = (PostStatus.PENDING_APPROVAL, PostStatus.SCHEDULED)


def series_project_ids(series_id: int) -> Select[Any]:
    """Serinin çalıştırmalarının oluşturduğu projeler (alt sorgu)."""
    return select(SeriesRun.project_id).where(
        SeriesRun.series_id == series_id, SeriesRun.project_id.is_not(None)
    )


def cancel_posts_of_series(session: Session, clock: Clock, series: Series) -> None:
    """FR-16d: serinin PENDING_APPROVAL/SCHEDULED yayınları CANCELLED; konuları 5.6'ya göre
    kuyruğun başına döner. Kullanıcının kendi işlemi olduğu için bildirim yok."""
    posts = session.scalars(
        select(ScheduledPost)
        .where(
            ScheduledPost.project_id.in_(series_project_ids(series.id)),
            ScheduledPost.status.in_(CANCELLABLE),
        )
        .order_by(ScheduledPost.scheduled_at.desc(), ScheduledPost.id.desc())
    ).all()
    for post in posts:  # sondan başa: kuyruğun başına dönenler eski sıralarını korur
        apply_post_event(session, post, PostEvent.SYSTEM_CANCEL, clock.now())  # konu: link_topic
    session.flush()


def _topic_of(session: Session, post: ScheduledPost) -> SeriesTopic | None:
    return session.scalar(
        select(SeriesTopic)
        .join(SeriesRun, SeriesRun.topic_id == SeriesTopic.id)
        .where(SeriesRun.project_id == post.project_id)
    )


REQUEUE_STATUSES = frozenset({PostStatus.EXPIRED, PostStatus.FAILED, PostStatus.CANCELLED})


def link_topic(session: Session, post: ScheduledPost, old: PostStatus, now: datetime) -> None:
    """SRS 5.6: seri yayını PUBLISHED → konu PUBLISHED (+ zaman); EXPIRED/FAILED/CANCELLED →
    kuyruğun başına; REJECTED → REMOVED. Yalnızca IN_PROGRESS konu etkilenir."""
    if post.status not in REQUEUE_STATUSES | {PostStatus.PUBLISHED, PostStatus.REJECTED}:
        return
    topic = _topic_of(session, post)
    if topic is None or topic.status is not TopicStatus.IN_PROGRESS:
        return
    if post.status is PostStatus.PUBLISHED:
        topics.mark_published(session, topic, now)
    elif post.status is PostStatus.REJECTED:
        topics.mark_rejected(session, topic)
    else:
        topics.requeue_front(session, topic)


STOP_HOOKS.append(cancel_posts_of_series)  # modül bir kez yüklenir
STATUS_HOOKS.append(link_topic)
