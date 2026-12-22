"""Trend raporu uçları (SRS 6.2; FR-23, BR-21; NFR-04 — yalnızca kendi raporları)."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_brand_profile, require_business
from app.enums import TrendFailReason, TrendStatus, TrendStep
from app.errors import AppError
from app.models.trend import TrendIdea, TrendReport, TrendVideo
from app.models.user import User
from app.routers.series import topics_out
from app.schemas.project import IdeaProjectIn, ProjectOut
from app.schemas.topics import TopicOut
from app.services import series as series_service
from app.services.trend_production import (
    add_idea_to_series,
    create_project_from_idea,
    idea_links,
    owned_idea,
)
from app.services.trends import (
    get_report,
    list_reports,
    report_ideas,
    report_videos,
    start_report,
    trends_available,
)

router = APIRouter(prefix="/trends", tags=["trends"])


class TrendReportOut(BaseModel):
    id: int
    status: TrendStatus
    step: TrendStep | None
    reason: TrendFailReason | None
    queries: list[str]
    started_at: datetime
    finished_at: datetime | None


class TrendVideoOut(BaseModel):
    id: int
    platform_video_id: str
    title: str
    channel: str
    duration: int
    views: int
    published_at: datetime
    thumbnail_url: str | None
    url: str
    analysis: dict[str, str] | None


class TopicLink(BaseModel):
    series_id: int
    topic_id: int


class TrendIdeaOut(BaseModel):
    id: int
    title: str
    hook: str
    outline: list[str]
    source_video_ids: list[int]
    use_count: int
    project_ids: list[int] = []  # FR-24(c)
    topics: list[TopicLink] = []


class SeriesTopicIn(BaseModel):
    series_id: int


class TrendReportDetail(TrendReportOut):
    videos: list[TrendVideoOut]
    ideas: list[TrendIdeaOut]


def _out(r: TrendReport) -> TrendReportOut:
    return TrendReportOut(
        id=r.id,
        status=r.status,
        step=r.step,
        reason=r.reason,
        queries=list(r.queries or []),
        started_at=r.started_at,
        finished_at=r.finished_at,
    )


def _video(v: TrendVideo) -> TrendVideoOut:
    out = TrendVideoOut.model_validate(v, from_attributes=True)
    return out.model_copy(update={"thumbnail_url": v.thumbnail_url or None})


def _idea(i: TrendIdea, links: dict[str, list[Any]]) -> TrendIdeaOut:
    out = TrendIdeaOut.model_validate(i, from_attributes=True)
    return out.model_copy(
        update={
            "project_ids": links["projects"],
            "topics": [TopicLink(**t) for t in links["topics"]],
        }
    )


Business = Annotated[User, Depends(require_business)]
Db = Annotated[Session, Depends(get_db)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TrendReportOut)
def start(
    request: Request, user: Business, db: Db, clock: Annotated[Clock, Depends(get_clock)]
) -> TrendReportOut:
    if not trends_available(request.app.state.adapters):
        raise AppError("NOT_FOUND")  # K-114: anahtar yoksa özellik yok
    report = start_report(db, clock, user)
    db.commit()
    return _out(report)


@router.get("", response_model=list[TrendReportOut])
def index(user: Business, db: Db) -> list[TrendReportOut]:
    return [_out(r) for r in list_reports(db, user_id=user.id)]


@router.get("/{report_id}", response_model=TrendReportDetail)
def detail(report_id: int, user: Business, db: Db) -> TrendReportDetail:
    r = get_report(db, user_id=user.id, report_id=report_id)
    ideas = report_ideas(db, r.id)
    links = idea_links(db, [i.id for i in ideas])
    return TrendReportDetail(
        **_out(r).model_dump(),
        videos=[_video(v) for v in report_videos(db, r.id)],
        ideas=[_idea(i, links[i.id]) for i in ideas],
    )


@router.post("/ideas/{idea_id}/project", status_code=status.HTTP_201_CREATED)
def project_from_idea(
    idea_id: int,
    body: IdeaProjectIn,
    request: Request,
    user: Business,
    db: Db,
    clock: Annotated[Clock, Depends(get_clock)],
) -> ProjectOut:
    """FR-24(a): fikirden DRAFT proje; senaryo üretiminde fikir bağlamı kullanılır."""
    owned_idea(db, user, idea_id)  # NFR-04: önce sahiplik (başkasının fikri 404)
    require_brand_profile(user, db)
    profiles = request.app.state.platform_profiles
    project = create_project_from_idea(db, clock, user, idea_id, body.model_dump(), profiles)
    db.commit()
    return ProjectOut.model_validate(project, from_attributes=True)


@router.post("/ideas/{idea_id}/series-topic", status_code=status.HTTP_201_CREATED)
def idea_to_series(
    idea_id: int,
    body: SeriesTopicIn,
    user: Business,
    db: Db,
    clock: Annotated[Clock, Depends(get_clock)],
) -> list[TopicOut]:
    """FR-24(b): fikri serinin konu kuyruğunun sonuna ekler (BR-15); güncel kuyruğu döner."""
    owned_idea(db, user, idea_id)  # başkasının fikri: seri sorgulanmadan 404
    series = series_service.get_series(db, user, body.series_id)
    add_idea_to_series(db, clock, user, idea_id, series)
    db.commit()
    return topics_out(db, series.id)
