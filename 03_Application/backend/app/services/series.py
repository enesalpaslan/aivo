"""İçerik serisi servisi — oluşturma, okuma, ayar güncelleme (FR-16a, c; K-46) ve durum
işlemleri (FR-16b, d, e; K-47). Modül yüklenince hesap kaldırma kancası kaydolur (FR-04d).
"""

from collections.abc import Callable, Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.config import PlatformProfile
from app.enums import (
    AccountStatus,
    ApprovalMode,
    Language,
    NotificationType,
    PauseReason,
    Platform,
    SeriesStatus,
    TopicStatus,
    VisualStyle,
    Voice,
)
from app.errors import AppError
from app.models.series import Series, SeriesTopic
from app.models.social_account import SocialAccount
from app.models.user import User
from app.rules.series import clean_text, normalize_days, validate_series_input
from app.rules.series_states import ACTIVE_LIMIT, SeriesEvent, next_series_status, time_conflict
from app.services.notifications import notify
from app.services.social_accounts import REMOVAL_HOOKS, account_status

FIELDS = (
    "name",
    "pillar",
    "social_account_id",
    "days",
    "time",
    "language",
    "voice",
    "visual_style",
    "target_duration",
    "approval_mode",
)


def _own_account(session: Session, user: User, account_id: object) -> SocialAccount | None:
    """Kullanıcının hesabı; yoksa/başkasınınsa None (alan hatası olarak döner)."""
    if not isinstance(account_id, int) or isinstance(account_id, bool):
        return None
    account = session.get(SocialAccount, account_id)
    return account if account is not None and account.user_id == user.id else None


def _validated(
    session: Session,
    user: User,
    data: Mapping[str, Any],
    profiles: Mapping[Platform, PlatformProfile],
) -> None:
    account = _own_account(session, user, data.get("social_account_id"))
    errors = validate_series_input(data, account.platform if account else None, profiles)
    if account is None:
        errors["social_account_id"] = "VALIDATION_ERROR"
    if errors:
        raise AppError("VALIDATION_ERROR", fields=errors)


def _apply(series: Series, data: Mapping[str, Any]) -> None:
    series.name = clean_text(data["name"]) or ""
    series.pillar = clean_text(data["pillar"]) or ""
    series.social_account_id = data["social_account_id"]
    series.days = normalize_days(data["days"]) or []
    series.time = data["time"]
    series.language = Language(data["language"])
    series.voice = Voice(data["voice"])
    series.visual_style = VisualStyle(data["visual_style"])
    series.target_duration = data["target_duration"]
    series.approval_mode = ApprovalMode(data["approval_mode"])


def create_series(
    session: Session,
    clock: Clock,
    user: User,
    data: Mapping[str, Any],
    profiles: Mapping[Platform, PlatformProfile],
) -> Series:
    """FR-16a: geçerli istekte PAUSED seri; geçersizde kayıt oluşturmadan VALIDATION_ERROR."""
    _validated(session, user, data, profiles)
    now = clock.now()
    series = Series(user_id=user.id, status=SeriesStatus.PAUSED, created_at=now, updated_at=now)
    _apply(series, data)
    session.add(series)
    session.flush()
    return series


def get_series(session: Session, user: User, series_id: int) -> Series:
    """Kullanıcının serisi; yoksa veya başkasınınsa 404 (NFR-04b)."""
    series = session.get(Series, series_id)
    if series is None or series.user_id != user.id:
        raise AppError("NOT_FOUND")
    return series


def list_series(session: Session, user: User) -> list[Series]:
    return list(
        session.scalars(
            select(Series).where(Series.user_id == user.id).order_by(Series.id.desc())
        ).all()
    )


def update_series(
    session: Session,
    clock: Clock,
    user: User,
    series_id: int,
    changes: Mapping[str, Any],
    profiles: Mapping[Platform, PlatformProfile],
) -> Series:
    """FR-16c: ayarlar yalnızca PAUSED'da değişir; gönderilmeyen alanlar korunur."""
    series = get_series(session, user, series_id)
    if series.status is not SeriesStatus.PAUSED:
        raise AppError("SERIES_STATE_INVALID")
    current = {f: getattr(series, f) for f in FIELDS}
    merged = {
        **{k: (v.value if hasattr(v, "value") else v) for k, v in current.items()},
        **changes,
    }
    _validated(session, user, merged, profiles)
    _apply(series, merged)
    series.updated_at = clock.now()
    session.flush()
    return series


# --- Durum işlemleri (FR-16b, d, e; Şekil 4; T11.2) ---------------------------------

StopHook = Callable[[Session, Clock, Series], None]
STOP_HOOKS: list[StopHook] = []  # FR-16d: serinin PENDING_APPROVAL/SCHEDULED yayınları (T12)


def _has_queued_topic(session: Session, series: Series) -> bool:
    stmt = select(SeriesTopic.id).where(
        SeriesTopic.series_id == series.id, SeriesTopic.status == TopicStatus.QUEUED
    )
    return session.scalars(stmt.limit(1)).first() is not None


def account_usable(session: Session, series: Series, clock: Clock) -> bool:
    if series.social_account_id is None:
        return False
    account = session.get_one(SocialAccount, series.social_account_id)
    return account_status(account, clock.now()) is AccountStatus.ACTIVE


def _other_active(session: Session, series: Series) -> list[Series]:
    stmt = select(Series).where(
        Series.user_id == series.user_id,
        Series.status == SeriesStatus.ACTIVE,
        Series.id != series.id,
    )
    return list(session.scalars(stmt).all())


def activate_series(session: Session, clock: Clock, user: User, series_id: int) -> Series:
    """FR-16b: kontroller sırasıyla kuyruk → hesap → plan limiti → saat çakışması."""
    series = get_series(session, user, series_id)
    new_status = next_series_status(series.status, SeriesEvent.ACTIVATE)
    if not _has_queued_topic(session, series):
        raise AppError("QUEUE_EMPTY")
    if not account_usable(session, series, clock):
        raise AppError("ACCOUNT_NOT_AVAILABLE")
    others = _other_active(session, series)
    if len(others) >= ACTIVE_LIMIT[user.plan]:
        raise AppError("SERIES_LIMIT_EXCEEDED")
    for other in others:
        if other.social_account_id == series.social_account_id and time_conflict(
            series.days, series.time, other.days, other.time
        ):
            raise AppError("SCHEDULE_CONFLICT")
    series.status = new_status
    series.pause_reason = None
    series.activated_at = series.updated_at = clock.now()  # BR-16: slotlar buradan (K-52)
    session.flush()
    return series


def pause_series(session: Session, clock: Clock, user: User, series_id: int) -> Series:
    """FR-16b: kullanıcı duraklatması (neden boş)."""
    series = get_series(session, user, series_id)
    series.status = next_series_status(series.status, SeriesEvent.USER_PAUSE)
    series.pause_reason = None
    series.updated_at = clock.now()
    session.flush()
    return series


def system_pause(session: Session, clock: Clock, series: Series, reason: PauseReason) -> None:
    """Sistem duraklatması: neden kaydedilir + SERIES_PAUSED_BY_SYSTEM; kendiliğinden dönmez."""
    series.status = next_series_status(series.status, SeriesEvent.SYSTEM_PAUSE)
    series.pause_reason = reason
    series.updated_at = clock.now()
    notify(
        session,
        clock,
        user_id=series.user_id,
        type=NotificationType.SERIES_PAUSED_BY_SYSTEM,
        related_id=series.id,
    )
    session.flush()


def stop_series(session: Session, clock: Clock, user: User, series_id: int) -> Series:
    """FR-16d: STOPPED son durumdur; serinin onay bekleyen/planlı yayınları iptal edilir."""
    series = get_series(session, user, series_id)
    series.status = next_series_status(series.status, SeriesEvent.STOP)
    series.pause_reason = None
    series.updated_at = clock.now()
    for hook in STOP_HOOKS:
        hook(session, clock, series)
    session.flush()
    return series


def pause_series_of_account(session: Session, clock: Clock, account: SocialAccount) -> None:
    """FR-04d: kaldırılan hesabı kullanan ACTIVE seriler PAUSED + bildirim (K-47)."""
    stmt = select(Series).where(
        Series.social_account_id == account.id, Series.status == SeriesStatus.ACTIVE
    )
    for series in session.scalars(stmt).all():
        system_pause(session, clock, series, PauseReason.ACCOUNT_NOT_AVAILABLE)


REMOVAL_HOOKS.append(pause_series_of_account)  # modül bir kez yüklenir
