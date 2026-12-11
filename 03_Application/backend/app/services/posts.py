"""Elle yayın planlama (FR-10, SRS 5.3 karar tablosu; T9.2).

Sıra: zaman biçimi (VALIDATION_ERROR) → sahiplik (proje, sonra hesap; 404) → C1…C7.
İlk sağlanmayan koşulun kodu döner; reddedilen istekte kayıt oluşmaz. C7 (BR-07, BR-13)
ihlali `CAPTION_INVALID` döner; yasaklı kelimede alan değeri `BRAND_WORD_VIOLATION` (K-38).
Kararlar: K-37, K-38.
"""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.config import PlatformProfile
from app.enums import AccountStatus, Platform, PostStatus, ProjectStatus
from app.errors import AppError
from app.models.caption import Caption
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.social_account import SocialAccount
from app.models.user import User
from app.rules.caption import caption_errors, normalize_caption, publish_text
from app.rules.post_states import SLOT_STATUSES, PostEvent, next_status
from app.rules.schedule import conflicts, in_window, is_whole_minute
from app.services.captions import banned_fields
from app.services.post_events import set_post_status
from app.services.projects import get_project, local_day_start
from app.services.social_accounts import account_status


@dataclass(frozen=True)
class CaptionInput:
    text: str
    hashtags: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PostRequest:
    project_id: int
    social_account_id: int
    scheduled_at: datetime
    caption: CaptionInput | None = None


def get_account(session: Session, user: User, account_id: int) -> SocialAccount:
    account = session.get(SocialAccount, account_id)
    if account is None or account.user_id != user.id:
        raise AppError("NOT_FOUND")
    return account


def ensure_whole_minute(at: datetime) -> None:
    if not is_whole_minute(at):
        raise AppError("VALIDATION_ERROR", fields={"scheduled_at": "VALIDATION_ERROR"})


def ensure_slot(
    session: Session, account_id: int, at: datetime, now: datetime, *, exclude: int | None = None
) -> None:
    """C5 (BR-05) ve C6 (BR-06); `exclude` yeniden zamanlamada yayının kendisi (FR-11b)."""
    if not in_window(now, at):
        raise AppError("SCHEDULE_OUT_OF_WINDOW")
    stmt = select(ScheduledPost.scheduled_at).where(
        ScheduledPost.social_account_id == account_id,
        ScheduledPost.status.in_(SLOT_STATUSES),
    )
    if exclude is not None:
        stmt = stmt.where(ScheduledPost.id != exclude)
    if conflicts(at, session.scalars(stmt)):
        raise AppError("SCHEDULE_CONFLICT")


def _check_project_and_account(
    project: VideoProject,
    account: SocialAccount,
    profile: PlatformProfile,
    now: datetime,
) -> None:
    """C1–C4."""
    if project.status is not ProjectStatus.RENDERED:
        raise AppError("VIDEO_NOT_RENDERED")
    if account_status(account, now) is not AccountStatus.ACTIVE:
        raise AppError("ACCOUNT_NOT_AVAILABLE")
    if account.platform not in project.target_platforms:
        raise AppError("PLATFORM_NOT_TARGETED")
    duration = project.video_duration or 0.0
    if not profile.min_duration_s <= duration <= profile.max_duration_s:
        raise AppError("DURATION_OUT_OF_RANGE")


def _saved_caption(project: VideoProject, platform: Platform) -> CaptionInput:
    saved: Caption | None = next((c for c in project.captions if c.platform is platform), None)
    if saved is None:
        return CaptionInput(text="")  # FR-10b: hiçbiri yoksa boş
    return CaptionInput(text=saved.text, hashtags=list(saved.hashtags))


def _caption_text(
    given: CaptionInput | None,
    project: VideoProject,
    platform: Platform,
    profile: PlatformProfile,
    banned_words: list[str],
) -> str:
    """C7: BR-07 her zaman; BR-13 yalnızca istekte verilen metinde (kayıtlı olan denetlenmez)."""
    source = given or _saved_caption(project, platform)
    text, tags = normalize_caption(source.text, source.hashtags)
    errors = caption_errors(text, tags, profile)
    if given is not None and not errors:
        errors = banned_fields(text, tags, banned_words)
    if errors:
        raise AppError("CAPTION_INVALID", fields={f"caption.{k}": v for k, v in errors.items()})
    return publish_text(text, tags)


def schedule_post(
    session: Session,
    clock: Clock,
    user: User,
    profiles: dict[Platform, PlatformProfile],
    banned_words: list[str],
    req: PostRequest,
    *,
    initial_status: PostStatus = PostStatus.SCHEDULED,  # seri + MANUAL_APPROVAL: PENDING_APPROVAL
) -> ScheduledPost:
    ensure_whole_minute(req.scheduled_at)
    at = req.scheduled_at.astimezone(UTC)
    project = get_project(session, user, req.project_id)
    account = get_account(session, user, req.social_account_id)
    now = clock.now()
    profile = profiles[account.platform]
    _check_project_and_account(project, account, profile, now)
    ensure_slot(session, account.id, at, now)
    caption_text = _caption_text(req.caption, project, account.platform, profile, banned_words)
    post = ScheduledPost(
        project_id=project.id,
        social_account_id=account.id,
        platform=account.platform,
        account_handle=account.handle,
        scheduled_at=at,
        caption_text=caption_text,
        status=initial_status,
        attempt_count=0,
        created_at=now,
    )
    session.add(post)
    session.flush()
    return post


# --- İptal ve yeniden zamanlama (FR-11, BR-08; T9.3) ----------------------------

CHANGE_LEAD = timedelta(minutes=5)  # BR-08: planlanan − 5 dk'ya kadar (dâhil)


def get_post(session: Session, user: User, post_id: int) -> ScheduledPost:
    """Kullanıcının yayını (proje üzerinden sahiplik); yoksa veya başkasınınsa 404."""
    post = session.scalar(
        select(ScheduledPost)
        .join(VideoProject, VideoProject.id == ScheduledPost.project_id)
        .where(ScheduledPost.id == post_id, VideoProject.user_id == user.id)
    )
    if post is None:
        raise AppError("NOT_FOUND")
    return post


def _ensure_changeable(post: ScheduledPost, event: PostEvent, now: datetime) -> PostStatus:
    """FR-11c sırası: önce durum (`POST_STATE_INVALID`), sonra süre (`CANCEL_WINDOW_CLOSED`)."""
    target = next_status(post.status, event)
    if now > post.scheduled_at - CHANGE_LEAD:
        raise AppError("CANCEL_WINDOW_CLOSED")
    return target


def cancel_post(session: Session, clock: Clock, user: User, post_id: int) -> ScheduledPost:
    post = get_post(session, user, post_id)
    now = clock.now()
    set_post_status(session, post, _ensure_changeable(post, PostEvent.USER_CANCEL, now), now)
    session.flush()
    return post


# --- Onay ve ret (FR-19a, b; BR-17; T13.1) ---------------------------------------------

APPROVAL_LEAD = timedelta(minutes=60)  # BR-17: planlanan − 60 dk'ya kadar (dâhil)


def _decide_approval(post: ScheduledPost, event: PostEvent, now: datetime) -> PostStatus:
    """FR-19b sırası: EXPIRED veya süre geçti → APPROVAL_WINDOW_CLOSED; sonra durum."""
    if post.status is PostStatus.EXPIRED or now > post.scheduled_at - APPROVAL_LEAD:
        raise AppError("APPROVAL_WINDOW_CLOSED")
    return next_status(post.status, event)


def _decide(
    session: Session, clock: Clock, user: User, post_id: int, event: PostEvent
) -> ScheduledPost:
    post = get_post(session, user, post_id)
    now = clock.now()
    set_post_status(session, post, _decide_approval(post, event, now), now)  # REJECT → konu REMOVED
    session.flush()
    return post


def approve_post(session: Session, clock: Clock, user: User, post_id: int) -> ScheduledPost:
    """FR-19a: PENDING_APPROVAL → SCHEDULED."""
    return _decide(session, clock, user, post_id, PostEvent.APPROVE)


def reject_post(session: Session, clock: Clock, user: User, post_id: int) -> ScheduledPost:
    """FR-19a: PENDING_APPROVAL → REJECTED (konu REMOVED, SRS 5.6)."""
    return _decide(session, clock, user, post_id, PostEvent.REJECT)


def reschedule_post(
    session: Session, clock: Clock, user: User, post_id: int, new_at: datetime
) -> ScheduledPost:
    """FR-11a/b: BR-08 mevcut zamana göre; yeni zaman BR-05 ve BR-06 (kendisi hariç)."""
    ensure_whole_minute(new_at)
    post = get_post(session, user, post_id)
    now = clock.now()
    set_post_status(session, post, _ensure_changeable(post, PostEvent.RESCHEDULE, now), now)
    at = new_at.astimezone(UTC)
    if post.social_account_id is None:  # hesap kaldırıldı (K-36); T9.5 bu yayını iptal eder
        raise AppError("ACCOUNT_NOT_AVAILABLE")
    ensure_slot(session, post.social_account_id, at, now, exclude=post.id)
    post.scheduled_at = at
    session.flush()
    return post


# --- Listeleme (FR-13a; T9.4) -----------------------------------------------------

PAGE_SIZE = 20  # FR-13a


@dataclass(frozen=True)
class PostFilter:
    scheduled_from: date | None = None  # Europe/Istanbul takvim günü, dâhil (K-40)
    scheduled_to: date | None = None
    status: PostStatus | None = None
    platform: Platform | None = None
    project_ids: Select[Any] | None = None  # seri filtresi (FR-13a, K-52)


@dataclass(frozen=True)
class PostPage:
    items: list[ScheduledPost]
    page: int
    page_size: int
    total: int


def list_posts(session: Session, user: User, flt: PostFilter, page: int) -> PostPage:
    """FR-13a: filtreli, planlanan zamana göre en yeniden eskiye, sayfa başına 20."""
    if flt.scheduled_from and flt.scheduled_to and flt.scheduled_from > flt.scheduled_to:
        raise AppError("VALIDATION_ERROR", fields={"scheduled_to": "VALIDATION_ERROR"})
    conditions = [VideoProject.user_id == user.id]
    if flt.status is not None:
        conditions.append(ScheduledPost.status == flt.status)
    if flt.platform is not None:
        conditions.append(ScheduledPost.platform == flt.platform)
    if flt.project_ids is not None:
        conditions.append(ScheduledPost.project_id.in_(flt.project_ids))
    if flt.scheduled_from is not None:
        conditions.append(ScheduledPost.scheduled_at >= local_day_start(flt.scheduled_from))
    if flt.scheduled_to is not None:
        end = local_day_start(flt.scheduled_to + timedelta(days=1))
        conditions.append(ScheduledPost.scheduled_at < end)
    base = select(ScheduledPost).join(VideoProject, VideoProject.id == ScheduledPost.project_id)
    total = session.scalar(select(func.count()).select_from(base.where(*conditions).subquery()))
    items = session.scalars(
        base.where(*conditions)
        .order_by(ScheduledPost.scheduled_at.desc(), ScheduledPost.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    ).all()
    return PostPage(list(items), page, PAGE_SIZE, total or 0)
