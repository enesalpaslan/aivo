"""Planlı yayın uçları (SRS 6.2; FR-10 …)."""

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_business
from app.enums import AttemptResult, Platform, PostStatus
from app.models.brand_profile import BrandProfile
from app.models.post import ScheduledPost
from app.models.user import User
from app.services.posts import (
    APPROVAL_LEAD,
    CaptionInput,
    PostFilter,
    PostRequest,
    approve_post,
    cancel_post,
    get_post,
    list_posts,
    reject_post,
    reschedule_post,
    schedule_post,
)
from app.services.series import get_series
from app.services.series_runs import series_project_ids

router = APIRouter(prefix="/posts", tags=["posts"])


class CaptionIn(BaseModel):
    text: str = Field(max_length=5000)
    hashtags: list[str] = Field(default_factory=list, max_length=100)


class PostIn(BaseModel):
    project_id: int
    social_account_id: int
    scheduled_at: datetime
    caption: CaptionIn | None = None


class PostOut(BaseModel):
    id: int
    project_id: int
    social_account_id: int | None
    platform: Platform
    account_handle: str
    scheduled_at: datetime
    caption_text: str
    status: PostStatus
    attempt_count: int
    next_attempt_at: datetime | None
    platform_post_id: str | None
    platform_url: str | None
    platform_visibility: str | None = None  # K-108/K-110: platformun uyguladığı görünürlük
    created_at: datetime
    # FR-19 (T13.3): yalnızca PENDING_APPROVAL'da dolu; kalan süre sunucu saatiyle (test modu)
    approval_deadline: datetime | None = None
    approval_seconds_left: int | None = None


def post_out(post: ScheduledPost, now: datetime | None = None) -> PostOut:
    out = PostOut.model_validate(post, from_attributes=True)
    if post.status is PostStatus.PENDING_APPROVAL:
        deadline = post.scheduled_at - APPROVAL_LEAD
        out.approval_deadline = deadline
        if now is not None:
            out.approval_seconds_left = max(0, int((deadline - now).total_seconds()))
    return out


class AttemptOut(BaseModel):
    attempt_no: int
    started_at: datetime
    result: AttemptResult | None  # None: deneme sürüyor
    error_code: str | None


class PostDetailOut(PostOut):
    attempts: list[AttemptOut]


class PostPageOut(BaseModel):
    items: list[PostOut]
    page: int
    page_size: int
    total: int


@router.get("")
def list_all(
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
    status: PostStatus | None = None,
    platform: Platform | None = None,
    scheduled_from: date | None = None,
    scheduled_to: date | None = None,
    series_id: int | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> PostPageOut:
    """FR-13a: filtreli yayın listesi; `series_id` serinin ürettiği yayınlar (K-52)."""
    project_ids = None
    if series_id is not None:
        get_series(db, user, series_id)  # başkasının/olmayan seri → 404
        project_ids = series_project_ids(series_id)
    flt = PostFilter(scheduled_from, scheduled_to, status, platform, project_ids)
    result = list_posts(db, user, flt, page)
    return PostPageOut(
        items=[post_out(p, clock.now()) for p in result.items],
        page=result.page,
        page_size=result.page_size,
        total=result.total,
    )


@router.post("", status_code=201)
def create_post(
    body: PostIn,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PostOut:
    """FR-10: SRS 5.3 karar tablosu; kabulde SCHEDULED."""
    profile = db.scalar(select(BrandProfile).where(BrandProfile.user_id == user.id))
    banned = list(profile.banned_words) if profile else []
    caption = CaptionInput(body.caption.text, list(body.caption.hashtags)) if body.caption else None
    req = PostRequest(body.project_id, body.social_account_id, body.scheduled_at, caption)
    post = schedule_post(db, clock, user, request.app.state.platform_profiles, banned, req)
    return post_out(post)


class RescheduleIn(BaseModel):
    scheduled_at: datetime


@router.patch("/{post_id}")
def reschedule(
    post_id: int,
    body: RescheduleIn,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PostOut:
    """FR-11: yeni zamana taşı (BR-08, BR-05, BR-06 — yayının kendisi hariç)."""
    return post_out(reschedule_post(db, clock, user, post_id, body.scheduled_at))


@router.post("/{post_id}/cancel")
def cancel(
    post_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PostOut:
    """FR-11: iptal (BR-08)."""
    return post_out(cancel_post(db, clock, user, post_id))


@router.post("/{post_id}/approve")
def approve(
    post_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PostOut:
    """FR-19: onayla (BR-17)."""
    return post_out(approve_post(db, clock, user, post_id))


@router.post("/{post_id}/reject")
def reject(
    post_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PostOut:
    """FR-19: reddet (BR-17); serinin konusu kuyruktan kaldırılır."""
    return post_out(reject_post(db, clock, user, post_id))


@router.get("/{post_id}")
def read_post(
    post_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PostDetailOut:
    """FR-12b: yayın ayrıntısı ve deneme geçmişi (K-44); başkasınınki 404."""
    post = get_post(db, user, post_id)
    attempts = sorted(post.attempts, key=lambda a: a.attempt_no)
    return PostDetailOut.model_validate(
        {
            **post_out(post, clock.now()).model_dump(),
            "attempts": [AttemptOut.model_validate(a, from_attributes=True) for a in attempts],
        }
    )
