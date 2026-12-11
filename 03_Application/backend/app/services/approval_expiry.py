"""Onay süresi dolumu (FR-19c; BR-17; T13.2).

Tick görevi: planlanan − 60 dk'yı **geçmiş** PENDING_APPROVAL yayınlar EXPIRED olur
(sınır anında onay hâlâ kabul edilir, K-57) + POST_EXPIRED bildirimi. Konu `link_topic`
kancasıyla kuyruğun başına döner (SRS 5.6).
"""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import NotificationType, PostStatus
from app.jobs.worker import JobSystem
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.rules.post_states import PostEvent
from app.services.notifications import notify
from app.services.post_events import apply_post_event
from app.services.posts import APPROVAL_LEAD

TICK_TASK_NAME = "expire_pending_approvals"


def expire_pending_posts(session: Session, clock: Clock, now: datetime) -> list[int]:
    """Süresi dolanların kimlikleri. Sondan başa işlenir: başa dönen konular sıralarını korur."""
    posts = session.scalars(
        select(ScheduledPost)
        .where(
            ScheduledPost.status == PostStatus.PENDING_APPROVAL,
            ScheduledPost.scheduled_at < now + APPROVAL_LEAD,
        )
        .order_by(ScheduledPost.scheduled_at.desc(), ScheduledPost.id.desc())
    ).all()
    for post in posts:
        apply_post_event(session, post, PostEvent.APPROVAL_EXPIRED, now)
        notify(
            session,
            clock,
            user_id=session.get_one(VideoProject, post.project_id).user_id,
            type=NotificationType.POST_EXPIRED,
            related_id=post.id,
        )
    session.flush()
    return [p.id for p in posts]


def register_approval_expiry(jobs: JobSystem, clock: Clock) -> None:
    def tick(session: Session, now: datetime) -> None:
        expire_pending_posts(session, clock, now)

    jobs.add_tick_task(TICK_TASK_NAME, tick)
