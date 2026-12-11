"""İçerik serisi ve konu kuyruğu uçları (FR-16, FR-17a; SRS 6.3)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.adapters.factory import AdapterFactory, get_adapters
from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_brand_profile, require_business
from app.enums import TopicStatus
from app.models.brand_profile import BrandProfile
from app.models.series import Series, SeriesTopic
from app.models.social_account import SocialAccount
from app.models.user import User
from app.schemas.series import SeriesIn, SeriesOut, SeriesPatchIn
from app.schemas.series_runs import SeriesRunOut
from app.schemas.topics import TopicIn, TopicMoveIn, TopicOut, TopicSuggestionsOut
from app.services import series as service
from app.services import series_runs, topics
from app.services.scripts import brand_context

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


@router.post("/{series_id}/activate")
def activate_series(
    series_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> SeriesOut:
    """FR-16b: QUEUE_EMPTY → ACCOUNT_NOT_AVAILABLE → SERIES_LIMIT_EXCEEDED → SCHEDULE_CONFLICT."""
    return series_out(db, service.activate_series(db, clock, user, series_id))


@router.post("/{series_id}/pause")
def pause_series(
    series_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> SeriesOut:
    return series_out(db, service.pause_series(db, clock, user, series_id))


@router.post("/{series_id}/stop")
def stop_series(
    series_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> SeriesOut:
    """FR-16d: geri dönüşsüz; onay bekleyen ve planlı yayınlar iptal edilir."""
    return series_out(db, service.stop_series(db, clock, user, series_id))


# --- Konu kuyruğu (FR-17a, BR-15, SRS 5.6; T11.3) -----------------------------------


def _topics_out(db: Session, series_id: int) -> list[TopicOut]:
    out: list[TopicOut] = []
    rank = 0
    for topic in topics.visible_topics(db, series_id):
        if topic.status is TopicStatus.QUEUED:
            rank += 1
        out.append(_topic_out(topic, rank if topic.status is TopicStatus.QUEUED else None))
    return out


def _topic_out(topic: SeriesTopic, position: int | None) -> TopicOut:
    return TopicOut(
        id=topic.id,
        text=topic.text,
        status=topic.status.value,
        position=position,
        published_at=topic.published_at,
        created_at=topic.created_at,
    )


@router.get("/{series_id}/runs")
def list_runs(
    series_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> list[SeriesRunOut]:
    """FR-18e: çalıştırma geçmişi (slot, konu, durum, neden, proje, yayın)."""
    return series_runs.list_runs(db, service.get_series(db, user, series_id))


@router.get("/{series_id}/topics")
def list_topics(
    series_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> list[TopicOut]:
    """Üretimdeki (IN_PROGRESS) konu ve kuyruk sırasıyla QUEUED konular."""
    series = service.get_series(db, user, series_id)
    return _topics_out(db, series.id)


@router.post("/{series_id}/topics", status_code=201)
def add_topic(
    series_id: int,
    body: TopicIn,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> list[TopicOut]:
    """BR-15: kuyruğun sonuna ekler; güncel kuyruğu döner."""
    series = service.get_series(db, user, series_id)
    topics.add_topic(db, clock, series, body.text)
    return _topics_out(db, series.id)


@router.patch("/{series_id}/topics/{topic_id}")
def move_topic(
    series_id: int,
    topic_id: int,
    body: TopicMoveIn,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> list[TopicOut]:
    """AC-14.5: QUEUED konunun sırasını değiştirir; güncel kuyruğu döner."""
    series = service.get_series(db, user, series_id)
    topics.move_topic(db, series, topic_id, body.position)
    return _topics_out(db, series.id)


@router.delete("/{series_id}/topics/{topic_id}")
def remove_topic(
    series_id: int,
    topic_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> list[TopicOut]:
    """QUEUED konu REMOVED olur; güncel kuyruğu döner."""
    series = service.get_series(db, user, series_id)
    topics.remove_topic(db, series, topic_id)
    return _topics_out(db, series.id)


@router.post("/{series_id}/topics/suggest")
def suggest_topics(
    series_id: int,
    user: Annotated[User, Depends(require_business)],
    profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
    adapters: Annotated[AdapterFactory, Depends(get_adapters)],
) -> TopicSuggestionsOut:
    """FR-17b: AI ile en fazla 5 öneri; kuyruğa eklenmez (seçilenler POST /topics ile eklenir)."""
    series = service.get_series(db, user, series_id)
    suggester = adapters.topic_suggester(user)
    found = topics.suggest_topics(db, clock, series, brand_context(profile), suggester)
    return TopicSuggestionsOut(suggestions=found)
