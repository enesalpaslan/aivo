"""Elle yayın planlama (FR-10, SRS 5.3 karar tablosu; T9.2).

Sıra: zaman biçimi (VALIDATION_ERROR) → sahiplik (proje, sonra hesap; 404) → C1…C7.
İlk sağlanmayan koşulun kodu döner; reddedilen istekte kayıt oluşmaz. C7 (BR-07, BR-13)
ihlali `CAPTION_INVALID` döner; yasaklı kelimede alan değeri `BRAND_WORD_VIOLATION` (K-38).
Kararlar: K-37, K-38.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy import select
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
from app.rules.post_states import SLOT_STATUSES
from app.rules.schedule import conflicts, in_window, is_whole_minute
from app.services.captions import banned_fields
from app.services.projects import get_project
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
        status=PostStatus.SCHEDULED,
        attempt_count=0,
        created_at=now,
    )
    session.add(post)
    session.flush()
    return post
