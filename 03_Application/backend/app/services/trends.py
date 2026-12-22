"""Trend ajan hattı (FR-23, BR-20/21/22; T24.4, K-116).

Adımlar (her biri sonunda commit; rapor detayı o anki adımı gösterir):
RESEARCH (AI ile 3–5 arama ifadesi) → COLLECT (video arama + BR-22 + en çok 10) →
ANALYZE (her video; başarısız olan çıkarılır, < 3 ise ANALYSIS_FAILED) →
ADAPT (5–8 fikir; BR-20 denetimi, geçmeyenler 1 kez yeniden üretilir, yine geçmeyen atılır).
Servis hataları: video arama → SOURCE_UNAVAILABLE, AI → AI_UNAVAILABLE. Bitişte bildirim.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.adapters.base import (
    AdapterInvalidOutput,
    AdapterTimeout,
    AdapterUnavailable,
    BrandContext,
    FoundVideo,
    IdeaProposal,
    SourceBrief,
    TrendWriter,
    VideoAnalysis,
    VideoAnalyzer,
    VideoSearch,
)
from app.adapters.factory import AdapterFactory, AdapterNotAvailable
from app.clock import Clock, to_istanbul
from app.enums import NotificationType, TrendFailReason, TrendStatus, TrendStep
from app.errors import AppError
from app.jobs.queue import enqueue
from app.jobs.worker import JobSystem
from app.models.brand_profile import BrandProfile
from app.models.trend import TrendIdea, TrendReport, TrendVideo
from app.models.user import User
from app.rules.trends import (
    MAX_SOURCE_AGE,
    IdeaDraft,
    VideoCandidate,
    analysis_is_valid,
    ensure_can_start,
    idea_problems,
    istanbul_day_bounds,
    select_sources,
)
from app.services.notifications import notify
from app.services.scripts import brand_context

log = logging.getLogger("aivo.trends")

TREND_JOB_KIND = "trend_report"
REGION, LANGUAGE = "TR", "TR"
MIN_QUERIES, MAX_QUERIES = 3, 5
MIN_ANALYZED = 3
MAX_IDEAS = 8
RESEARCH_ATTEMPTS = 2
_SERVICE_ERRORS = (AdapterTimeout, AdapterUnavailable)
_ACTIVE = (TrendStatus.QUEUED, TrendStatus.RUNNING)


class TrendFailed(Exception):
    def __init__(self, reason: TrendFailReason) -> None:
        super().__init__(reason.value)
        self.reason = reason


class CachedVideoSearch:
    """K-113: aynı İstanbul gününde aynı arama ifadesi tekrar istenirse servise çıkılmaz."""

    def __init__(self, inner: VideoSearch, clock: Clock) -> None:
        self._inner = inner
        self._clock = clock
        self._cache: dict[tuple[date, str, str, str], list[FoundVideo]] = {}

    def search_short_videos(
        self, *, query: str, region: str, language: str, published_after: datetime
    ) -> list[FoundVideo]:
        today = to_istanbul(self._clock.now()).date()
        key = (today, query.casefold(), region, language)
        if key not in self._cache:
            self._cache = {k: v for k, v in self._cache.items() if k[0] == today}
            self._cache[key] = self._inner.search_short_videos(
                query=query, region=region, language=language, published_after=published_after
            )
        return list(self._cache[key])


@dataclass(frozen=True)
class TrendAdapters:
    writer: TrendWriter
    search: VideoSearch
    analyzer: VideoAnalyzer


def trends_available(factory: AdapterFactory) -> bool:
    """K-114: GERÇEK modda YouTube anahtarı yoksa trend özelliği kapalıdır."""
    try:
        factory.video_search()
    except AdapterNotAvailable:
        return False
    return True


# --- başlatma ve okuma ---------------------------------------------------------------


def start_report(session: Session, clock: Clock, user: User) -> TrendReport:
    """FR-23(a), BR-21; işi aynı işlem içinde kuyruğa ekler."""
    if session.scalar(select(BrandProfile.id).where(BrandProfile.user_id == user.id)) is None:
        raise AppError("BRAND_PROFILE_REQUIRED")
    now = clock.now()
    start, end = istanbul_day_bounds(now)
    mine = select(func.count()).select_from(TrendReport).where(TrendReport.user_id == user.id)
    active = session.scalar(mine.where(TrendReport.status.in_(_ACTIVE))) or 0
    today = (
        session.scalar(
            mine.where(
                TrendReport.status != TrendStatus.FAILED,
                TrendReport.started_at >= start,
                TrendReport.started_at < end,
            )
        )
        or 0
    )
    ensure_can_start(reports_today=today, has_active=active > 0)
    report = TrendReport(user_id=user.id, status=TrendStatus.QUEUED, started_at=now, queries=[])
    session.add(report)
    session.flush()
    enqueue(session, clock, TREND_JOB_KIND, {"report_id": report.id})
    return report


def list_reports(session: Session, *, user_id: int) -> list[TrendReport]:
    return list(
        session.scalars(
            select(TrendReport)
            .where(TrendReport.user_id == user_id)
            .order_by(TrendReport.started_at.desc(), TrendReport.id.desc())
        )
    )


def get_report(session: Session, *, user_id: int, report_id: int) -> TrendReport:
    report = session.get(TrendReport, report_id)
    if report is None or report.user_id != user_id:  # NFR-04: başkasının raporu yok sayılır
        raise AppError("NOT_FOUND")
    return report


def report_videos(session: Session, report_id: int) -> list[TrendVideo]:
    return list(
        session.scalars(
            select(TrendVideo).where(TrendVideo.report_id == report_id).order_by(TrendVideo.id)
        )
    )


def report_ideas(session: Session, report_id: int) -> list[TrendIdea]:
    return list(
        session.scalars(
            select(TrendIdea).where(TrendIdea.report_id == report_id).order_by(TrendIdea.id)
        )
    )


# --- adımlar -------------------------------------------------------------------------


def _ai(call: Callable[[], Any]) -> Any:
    try:
        return call()
    except _SERVICE_ERRORS:
        raise TrendFailed(TrendFailReason.AI_UNAVAILABLE) from None


def _research(writer: TrendWriter, brand: BrandContext) -> list[str]:
    for _ in range(RESEARCH_ATTEMPTS):
        try:
            raw = _ai(lambda: writer.research_queries(brand=brand))
        except AdapterInvalidOutput:
            continue
        queries: list[str] = []
        for q in raw:
            text = " ".join(str(q).split())[:100]
            if text and text.casefold() not in {x.casefold() for x in queries}:
                queries.append(text)
        if len(queries) >= MIN_QUERIES:
            return queries[:MAX_QUERIES]
    raise TrendFailed(TrendFailReason.AI_UNAVAILABLE)


def _collect(search: VideoSearch, queries: list[str], started_at: datetime) -> list[FoundVideo]:
    found: list[FoundVideo] = []
    try:
        for q in queries:
            found += search.search_short_videos(
                query=q,
                region=REGION,
                language=LANGUAGE,
                published_after=started_at - MAX_SOURCE_AGE,
            )
    except _SERVICE_ERRORS:
        raise TrendFailed(TrendFailReason.SOURCE_UNAVAILABLE) from None
    by_id = {v.platform_video_id: v for v in reversed(found)}  # ilk görülen kalır
    candidates = [
        VideoCandidate(
            platform_video_id=v.platform_video_id,
            title=v.title,
            channel=v.channel,
            duration_s=v.duration_s,
            views=v.views,
            published_at=v.published_at,
            thumbnail_url=v.thumbnail_url,
            is_public=v.is_public,
            language=v.language,
        )
        for v in found
    ]
    chosen = select_sources(candidates, started_at=started_at, language=LANGUAGE)
    if not chosen:
        raise TrendFailed(TrendFailReason.NO_SOURCES)
    return [by_id[c.platform_video_id] for c in chosen]


def _analyze(
    analyzer: VideoAnalyzer, brand: BrandContext, videos: list[FoundVideo]
) -> list[tuple[FoundVideo, VideoAnalysis]]:
    analyzed = []
    for v in videos:
        try:
            result = analyzer.analyze_video(video_url=v.url, brand=brand)
        except (*_SERVICE_ERRORS, AdapterInvalidOutput):
            log.info("Trend videosu analiz edilemedi", extra={"video": v.platform_video_id})
            continue
        if analysis_is_valid(result.as_dict()):
            analyzed.append((v, result))
    if len(analyzed) < MIN_ANALYZED:
        raise TrendFailed(TrendFailReason.ANALYSIS_FAILED)
    return analyzed


def _propose(
    writer: TrendWriter,
    brand: BrandContext,
    sources: list[SourceBrief],
    count: int,
    rejected: tuple[str, ...] = (),
) -> list[IdeaProposal]:
    try:
        return list(
            _ai(
                lambda: writer.adapt_ideas(
                    brand=brand, sources=sources, count=count, rejected=rejected
                )
            )
        )
    except AdapterInvalidOutput:
        return []


def _split(
    proposals: list[IdeaProposal], problems: Callable[[IdeaProposal], list[str]]
) -> tuple[list[IdeaProposal], list[str]]:
    """Geçerli fikirler ve reddedilenlerin "başlık (nedenler)" açıklamaları."""
    accepted: list[IdeaProposal] = []
    rejected: list[str] = []
    for p in proposals:
        found = problems(p)
        if found:
            rejected.append(f"{p.title} ({', '.join(found)})")
        else:
            accepted.append(p)
    return accepted, rejected


def _adapt(
    writer: TrendWriter,
    brand: BrandContext,
    analyzed: list[tuple[FoundVideo, VideoAnalysis]],
) -> list[IdeaProposal]:
    sources = [SourceBrief(v.platform_video_id, v.title, a) for v, a in analyzed]
    known = {v.platform_video_id: (v.title, v.channel) for v, _ in analyzed}
    banned = list(brand.banned_words)

    def problems(p: IdeaProposal) -> list[str]:
        draft = IdeaDraft(p.title, p.hook, list(p.outline), list(p.source_ids))
        return idea_problems(draft, sources=known, banned_words=banned)

    accepted, rejected = _split(_propose(writer, brand, sources, MAX_IDEAS)[:MAX_IDEAS], problems)
    missing = len(rejected) or (MAX_IDEAS if not accepted else 0)
    if missing:  # BR-20: geçmeyen fikir 1 kez yeniden üretilir
        retry = _propose(writer, brand, sources, missing, tuple(rejected))
        accepted += _split(retry[:missing], problems)[0]
    if not accepted:
        raise TrendFailed(TrendFailReason.NO_VALID_IDEAS)
    return accepted[:MAX_IDEAS]


# --- hat -----------------------------------------------------------------------------


def _set_step(session: Session, report: TrendReport, step: TrendStep) -> None:
    report.step = step
    session.commit()


def _save(
    session: Session,
    report: TrendReport,
    analyzed: list[tuple[FoundVideo, VideoAnalysis]],
    ideas: list[IdeaProposal],
) -> None:
    rows = {}
    for v, a in analyzed:
        row = TrendVideo(
            report_id=report.id,
            platform_video_id=v.platform_video_id,
            title=v.title[:300],
            channel=v.channel[:200],
            duration=v.duration_s,
            views=v.views,
            published_at=v.published_at,
            thumbnail_url=v.thumbnail_url,  # DENEME modunda boş (arayüz yer tutucu gösterir)
            url=v.url,
            analysis=a.as_dict(),
        )
        session.add(row)
        rows[v.platform_video_id] = row
    session.flush()
    for p in ideas:
        session.add(
            TrendIdea(
                report_id=report.id,
                title=p.title.strip(),
                hook=p.hook.strip(),
                outline=[o.strip() for o in p.outline],
                source_video_ids=[rows[s].id for s in dict.fromkeys(p.source_ids)],
            )
        )


def _finish(
    session: Session, clock: Clock, report: TrendReport, reason: TrendFailReason | None
) -> None:
    report.status = TrendStatus.FAILED if reason else TrendStatus.COMPLETED
    report.reason = reason
    if reason is None:
        report.step = None
    report.finished_at = clock.now()
    notify(
        session,
        clock,
        user_id=report.user_id,
        type=NotificationType.TREND_FAILED if reason else NotificationType.TREND_COMPLETED,
        related_id=report.id,
    )
    session.commit()


def _pipeline(
    session: Session, report: TrendReport, adapters: TrendAdapters, brand: BrandContext
) -> None:
    _set_step(session, report, TrendStep.RESEARCH)
    report.queries = _research(adapters.writer, brand)
    _set_step(session, report, TrendStep.COLLECT)
    videos = _collect(adapters.search, report.queries, report.started_at)
    _set_step(session, report, TrendStep.ANALYZE)
    analyzed = _analyze(adapters.analyzer, brand, videos)
    _set_step(session, report, TrendStep.ADAPT)
    _save(session, report, analyzed, _adapt(adapters.writer, brand, analyzed))


def run_report(session: Session, clock: Clock, adapters: TrendAdapters, report_id: int) -> None:
    report = session.get(TrendReport, report_id)
    if report is None or report.status is not TrendStatus.QUEUED:
        return
    profile = session.scalar(select(BrandProfile).where(BrandProfile.user_id == report.user_id))
    report.status = TrendStatus.RUNNING
    session.commit()
    try:
        if profile is None:
            raise TrendFailed(TrendFailReason.AI_UNAVAILABLE)
        _pipeline(session, report, adapters, brand_context(profile))
    except TrendFailed as failed:
        reason = failed.reason
    except Exception:  # beklenmeyen hata: rapor RUNNING'de takılı kalmasın
        log.exception("Trend raporu beklenmeyen hatayla bitti", extra={"report": report_id})
        reason = TrendFailReason.AI_UNAVAILABLE
    else:
        _finish(session, clock, report, None)
        return
    session.rollback()
    _finish(session, clock, session.get_one(TrendReport, report_id), reason)


def recover_reports(session: Session, clock: Clock, now: datetime) -> list[int]:
    """Süreç yarıda kesildiyse RUNNING rapor FAILED olur (işi zaten INTERRUPTED; K-116)."""
    running = session.scalars(
        select(TrendReport).where(TrendReport.status == TrendStatus.RUNNING)
    ).all()
    for report in running:
        _finish(session, clock, report, TrendFailReason.AI_UNAVAILABLE)
    return [r.id for r in running]


def register_trends(jobs: JobSystem, factory: AdapterFactory) -> None:
    search_cache: list[CachedVideoSearch] = []

    def adapters() -> TrendAdapters:
        if not search_cache:
            search_cache.append(CachedVideoSearch(factory.video_search(), factory.clock))
        return TrendAdapters(
            writer=factory.trend_writer(),
            search=search_cache[0],
            analyzer=factory.video_analyzer(),
        )

    def handle(session: Session, payload: dict[str, Any]) -> None:
        run_report(session, factory.clock, adapters(), int(payload["report_id"]))

    def recover(session: Session, now: datetime) -> None:
        recover_reports(session, factory.clock, now)

    jobs.register(TREND_JOB_KIND, handle)
    jobs.add_recovery_hook("trend_interrupted", recover)
