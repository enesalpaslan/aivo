"""Trend raporu uçları (SRS 6.2; FR-23, BR-21; NFR-04 — yalnızca kendi raporları)."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_business
from app.enums import TrendFailReason, TrendStatus, TrendStep
from app.errors import AppError
from app.models.trend import TrendIdea, TrendReport, TrendVideo
from app.models.user import User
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


class TrendIdeaOut(BaseModel):
    id: int
    title: str
    hook: str
    outline: list[str]
    source_video_ids: list[int]
    use_count: int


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


def _idea(i: TrendIdea) -> TrendIdeaOut:
    return TrendIdeaOut.model_validate(i, from_attributes=True)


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
    return TrendReportDetail(
        **_out(r).model_dump(),
        videos=[_video(v) for v in report_videos(db, r.id)],
        ideas=[_idea(i) for i in report_ideas(db, r.id)],
    )
