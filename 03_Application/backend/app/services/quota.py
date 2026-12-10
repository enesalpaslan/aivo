"""Aylık render kotası (BR-03).

Kullanım = içinde bulunulan İstanbul takvim ayında (ayın 1'i 00:00'dan itibaren)
başlatılmış ve başarısız olmamış (kuyrukta, çalışıyor, başarılı) render işi sayısı;
elle ve seri tarafından başlatılanlar birlikte sayılır. Kullanım ≥ kota → QUOTA_EXCEEDED.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import Clock, month_start_utc
from app.enums import Plan, RenderJobStatus
from app.errors import AppError
from app.models.project import VideoProject
from app.models.render_job import RenderJob
from app.models.user import User

QUOTA_BY_PLAN: dict[Plan, int] = {Plan.FREE: 10, Plan.PRO: 100}


@dataclass(frozen=True)
class Quota:
    plan: Plan
    used: int
    limit: int
    period_start: datetime  # UTC; İstanbul ayının başı

    @property
    def available(self) -> bool:
        return self.used < self.limit


def monthly_usage(session: Session, user_id: int, since: datetime) -> int:
    stmt = (
        select(func.count())
        .select_from(RenderJob)
        .join(VideoProject, VideoProject.id == RenderJob.project_id)
        .where(
            VideoProject.user_id == user_id,
            RenderJob.started_at >= since,
            RenderJob.status != RenderJobStatus.FAILED,
        )
    )
    return session.scalar(stmt) or 0


def get_quota(session: Session, clock: Clock, user: User) -> Quota:
    since = month_start_utc(clock.now())
    return Quota(user.plan, monthly_usage(session, user.id, since), QUOTA_BY_PLAN[user.plan], since)


def ensure_quota(session: Session, clock: Clock, user: User) -> Quota:
    """Render başlatmadan önce (FR-08a): kota doluysa QUOTA_EXCEEDED."""
    quota = get_quota(session, clock, user)
    if not quota.available:
        raise AppError("QUOTA_EXCEEDED")
    return quota
