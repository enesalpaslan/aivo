"""Sistem yöneticisi: hesap listesi (FR-14a; T15.1)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import (
    NotificationType,
    PauseReason,
    Plan,
    PostStatus,
    Role,
    SeriesStatus,
    UserStatus,
)
from app.errors import AppError
from app.models.brand_profile import BrandProfile
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.series import Series
from app.models.user import User
from app.rules.post_states import PostEvent
from app.rules.series_states import ACTIVE_LIMIT
from app.services.notifications import notify
from app.services.post_events import apply_post_event
from app.services.quota import get_quota
from app.services.series import system_pause

PAGE_SIZE = 20


@dataclass(frozen=True)
class AccountRow:
    id: int
    email: str
    role: Role
    business_name: str | None
    plan: Plan
    status: UserStatus
    quota_used: int
    quota_limit: int
    active_series: int


def _active_series(session: Session, user_id: int) -> int:
    return int(
        session.scalar(
            select(func.count())
            .select_from(Series)
            .where(Series.user_id == user_id, Series.status == SeriesStatus.ACTIVE)
        )
        or 0
    )


def get_row(session: Session, clock: Clock, user: User) -> AccountRow:
    profile = session.scalar(select(BrandProfile).where(BrandProfile.user_id == user.id))
    quota = get_quota(session, clock, user)
    return AccountRow(
        id=user.id,
        email=user.email,
        role=user.role,
        business_name=profile.business_name if profile else None,
        plan=user.plan,
        status=user.status,
        quota_used=quota.used,
        quota_limit=quota.limit,
        active_series=_active_series(session, user.id),
    )


def list_users(
    session: Session, clock: Clock, *, status: UserStatus | None, page: int
) -> tuple[list[AccountRow], int]:
    """En yeni hesap önce, 20'lik sayfa; durum filtresi isteğe bağlı (K-62)."""
    base = select(User)
    if status is not None:
        base = base.where(User.status == status)
    total = int(session.scalar(select(func.count()).select_from(base.subquery())) or 0)
    users = session.scalars(
        base.order_by(User.created_at.desc(), User.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    ).all()
    rows = [get_row(session, clock, u) for u in users]
    return rows, total


# --- Durum ve plan değişikliği (FR-14b–d; T15.2, K-63) ----------------------------------

SUSPEND_CANCELLABLE = (PostStatus.PENDING_APPROVAL, PostStatus.SCHEDULED, PostStatus.RETRY_WAIT)


def _parse(body: Mapping[str, Any]) -> tuple[UserStatus | None, Plan | None]:
    errors: dict[str, str] = {}
    status = plan = None
    raw_status, raw_plan = body.get("status"), body.get("plan")
    if raw_status is not None:
        if raw_status in set(UserStatus):
            status = UserStatus(raw_status)
        else:
            errors["status"] = "VALIDATION_ERROR"
    if raw_plan is not None:
        if raw_plan in set(Plan):
            plan = Plan(raw_plan)
        else:
            errors["plan"] = "VALIDATION_ERROR"
    if not errors and status is None and plan is None:
        errors["status"] = "VALIDATION_ERROR"  # değiştirilecek alan yok
    if errors:
        raise AppError("VALIDATION_ERROR", fields=errors)
    return status, plan


def _active_series_of(session: Session, user_id: int) -> list[Series]:
    return list(
        session.scalars(
            select(Series)
            .where(Series.user_id == user_id, Series.status == SeriesStatus.ACTIVE)
            .order_by(Series.id)
        ).all()
    )


def _suspend(session: Session, clock: Clock, user: User) -> None:
    """FR-14b: aktif yayınlar (PUBLISHING hariç, K-41) CANCELLED + bildirim; ACTIVE seriler
    sistem tarafından PAUSED. Sondan başa: kuyruğa dönen konular sıralarını korur."""
    now = clock.now()
    posts = session.scalars(
        select(ScheduledPost)
        .join(VideoProject, VideoProject.id == ScheduledPost.project_id)
        .where(VideoProject.user_id == user.id, ScheduledPost.status.in_(SUSPEND_CANCELLABLE))
        .order_by(ScheduledPost.scheduled_at.desc(), ScheduledPost.id.desc())
    ).all()
    for post in posts:
        apply_post_event(session, post, PostEvent.SYSTEM_CANCEL, now)
        notify(
            session,
            clock,
            user_id=user.id,
            type=NotificationType.POST_CANCELLED_BY_SYSTEM,
            related_id=post.id,
        )
    for series in _active_series_of(session, user.id):
        system_pause(session, clock, series, PauseReason.ACCOUNT_SUSPENDED)


def _change_plan(session: Session, clock: Clock, user: User, plan: Plan) -> None:
    """FR-14d: kota bir sonraki render'dan (plan anlık okunur); düşürmede BR-14 aşılıyorsa
    hesabın **tüm** ACTIVE serileri PAUSED + SERIES_PAUSED_BY_SYSTEM."""
    user.plan = plan
    active = _active_series_of(session, user.id)
    if len(active) > ACTIVE_LIMIT[plan]:
        for series in active:
            system_pause(session, clock, series, PauseReason.PLAN_DOWNGRADE)


def update_user(
    session: Session, clock: Clock, admin: User, user_id: int, body: Mapping[str, Any]
) -> User:
    status, plan = _parse(body)
    user = session.get(User, user_id)
    if user is None:
        raise AppError("NOT_FOUND")
    if status is UserStatus.SUSPENDED and user.id == admin.id:
        raise AppError("CANNOT_SUSPEND_SELF")
    if status is not None and status is not user.status:
        user.status = status
        if status is UserStatus.SUSPENDED:
            _suspend(session, clock, user)
    if plan is not None and plan is not user.plan:
        _change_plan(session, clock, user, plan)
    session.flush()
    return user
