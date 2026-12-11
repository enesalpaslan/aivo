"""Sistem yöneticisi: hesap listesi (FR-14a; T15.1)."""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import Plan, Role, SeriesStatus, UserStatus
from app.models.brand_profile import BrandProfile
from app.models.series import Series
from app.models.user import User
from app.services.quota import get_quota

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
    profiles = session.scalars(
        select(BrandProfile).where(BrandProfile.user_id.in_([u.id for u in users]))
    ).all()
    names = {p.user_id: p.business_name for p in profiles}
    rows = []
    for u in users:
        quota = get_quota(session, clock, u)
        rows.append(
            AccountRow(
                id=u.id,
                email=u.email,
                role=u.role,
                business_name=names.get(u.id),
                plan=u.plan,
                status=u.status,
                quota_used=quota.used,
                quota_limit=quota.limit,
                active_series=_active_series(session, u.id),
            )
        )
    return rows, total
