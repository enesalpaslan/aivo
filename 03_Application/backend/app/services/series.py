"""İçerik serisi servisi — oluşturma, okuma, ayar güncelleme (FR-16a, c; K-46).

Durum işlemleri (aktifleştir/duraklat/durdur) T11.2'de eklenir.
"""

from collections.abc import Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.config import PlatformProfile
from app.enums import ApprovalMode, Language, Platform, SeriesStatus, VisualStyle, Voice
from app.errors import AppError
from app.models.series import Series
from app.models.social_account import SocialAccount
from app.models.user import User
from app.rules.series import clean_text, normalize_days, validate_series_input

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
