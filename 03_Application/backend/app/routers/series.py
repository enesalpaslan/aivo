"""İçerik serisi uçları (FR-16; SRS 6.3). Durum işlemleri T11.2, kuyruk T11.3'te."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_brand_profile, require_business
from app.models.brand_profile import BrandProfile
from app.models.series import Series
from app.models.social_account import SocialAccount
from app.models.user import User
from app.schemas.series import SeriesIn, SeriesOut, SeriesPatchIn
from app.services import series as service

router = APIRouter(prefix="/series", tags=["series"])


def series_out(db: Session, series: Series) -> SeriesOut:
    account = db.get(SocialAccount, series.social_account_id) if series.social_account_id else None
    return SeriesOut(
        id=series.id,
        name=series.name,
        pillar=series.pillar,
        social_account_id=series.social_account_id,
        platform=account.platform.value if account else None,
        account_handle=account.handle if account else None,
        days=series.days,
        time=series.time,
        language=series.language.value,
        voice=series.voice.value,
        visual_style=series.visual_style.value,
        target_duration=series.target_duration,
        approval_mode=series.approval_mode.value,
        status=series.status.value,
        pause_reason=series.pause_reason.value if series.pause_reason else None,
        created_at=series.created_at,
        updated_at=series.updated_at,
    )


@router.post("", status_code=201)
def create_series(
    body: SeriesIn,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    _profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> SeriesOut:
    """FR-16a: seri PAUSED olarak oluşturulur (201)."""
    profiles = request.app.state.platform_profiles
    series = service.create_series(db, clock, user, body.model_dump(), profiles)
    return series_out(db, series)


@router.get("")
def list_series(
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> list[SeriesOut]:
    return [series_out(db, s) for s in service.list_series(db, user)]


@router.get("/{series_id}")
def read_series(
    series_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> SeriesOut:
    return series_out(db, service.get_series(db, user, series_id))


@router.patch("/{series_id}")
def update_series(
    series_id: int,
    body: SeriesPatchIn,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> SeriesOut:
    """FR-16c: yalnızca PAUSED seride; aksi hâlde SERIES_STATE_INVALID."""
    profiles = request.app.state.platform_profiles
    changes = body.model_dump(exclude_unset=True)
    series = service.update_series(db, clock, user, series_id, changes, profiles)
    return series_out(db, series)
