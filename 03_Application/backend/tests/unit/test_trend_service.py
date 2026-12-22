"""Trend ajan hattı (FR-23, BR-20/21/22; T24.4): adımlar, FAILED nedenleri, bildirim, önbellek."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import (
    AdapterInvalidOutput,
    AdapterTimeout,
    AdapterUnavailable,
    BrandContext,
    FoundVideo,
    IdeaProposal,
    SourceBrief,
    VideoAnalysis,
)
from app.clock import FakeClock
from app.enums import NotificationType, Role, TrendFailReason, TrendStatus, TrendStep
from app.errors import AppError
from app.models.brand_profile import BrandProfile
from app.models.job import Job
from app.models.notification import Notification
from app.models.trend import TrendIdea, TrendReport, TrendVideo
from app.models.user import User
from app.services.trends import (
    TREND_JOB_KIND,
    CachedVideoSearch,
    TrendAdapters,
    get_report,
    list_reports,
    recover_reports,
    run_report,
    start_report,
)

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)  # İstanbul 12:00
pytestmark = pytest.mark.req("FR-23", "BR-20", "BR-21", "BR-22")


def video(i: int, **kw: object) -> FoundVideo:
    base: dict[str, object] = {
        "platform_video_id": f"v{i}",
        "title": f"Kaynak video {i}",
        "channel": f"Kanal{i}",
        "duration_s": 40,
        "views": 10_000 * (i + 1),
        "published_at": T0 - timedelta(days=5),
        "thumbnail_url": f"https://i.ytimg.com/vi/v{i}/hq.jpg",
        "url": f"https://www.youtube.com/shorts/v{i}",
    }
    return FoundVideo(**{**base, **kw})  # type: ignore[arg-type]


ANALYSIS = VideoAnalysis("Konu", "Kanca", "Anlatım", "Görsel", "Neden")


def idea(n: int, sources: tuple[str, ...] = ("v1",), **kw: object) -> IdeaProposal:
    base: dict[str, object] = {
        "title": f"Fikir {n}: kahvenin sırrı",
        "hook": "Bunu bilmeden kahve demleme",
        "outline": ("Açılış", "Gösterim", "Kapanış"),
        "source_ids": sources,
    }
    return IdeaProposal(**{**base, **kw})  # type: ignore[arg-type]


class FakeWriter:
    def __init__(self, *idea_batches: list[IdeaProposal] | Exception, queries: object = None):
        self.queries = queries if queries is not None else ["kahve", "filtre kahve", "latte"]
        self.batches = list(idea_batches)
        self.calls: list[dict[str, object]] = []

    def research_queries(self, *, brand: BrandContext) -> list[str]:
        if isinstance(self.queries, Exception):
            raise self.queries
        return list(self.queries)  # type: ignore[call-overload]

    def adapt_ideas(
        self,
        *,
        brand: BrandContext,
        sources: list[SourceBrief],
        count: int,
        rejected: tuple[str, ...] = (),
    ) -> list[IdeaProposal]:
        self.calls.append({"sources": sources, "count": count, "rejected": rejected})
        batch = self.batches.pop(0)
        if isinstance(batch, Exception):
            raise batch
        return batch


class FakeSearch:
    def __init__(self, result: list[FoundVideo] | Exception) -> None:
        self.result = result
        self.calls: list[str] = []

    def search_short_videos(
        self, *, query: str, region: str, language: str, published_after: datetime
    ) -> list[FoundVideo]:
        self.calls.append(query)
        if isinstance(self.result, Exception):
            raise self.result
        return list(self.result)


class FakeAnalyzer:
    def __init__(self, failing: set[str] = frozenset()) -> None:  # type: ignore[assignment]
        self.failing = failing

    def analyze_video(self, *, video_url: str, brand: BrandContext) -> VideoAnalysis:
        if any(video_url.endswith(f"/{f}") for f in self.failing):
            raise AdapterUnavailable("erişilemez")
        return ANALYSIS


def user_with_profile(
    db: Session, email: str = "a@x.test", banned: list[str] | None = None
) -> User:
    user = User(email=email, password_hash="x", role=Role.BUSINESS, created_at=T0)
    db.add(user)
    db.flush()
    db.add(
        BrandProfile(
            user_id=user.id,
            business_name="Moda Kahve",
            sector="FOOD_BEVERAGE",
            audience="Kadıköy kahve severler",
            tone="FRIENDLY",
            cta=None,
            banned_words=banned or ["ucuz"],
            created_at=T0,
            updated_at=T0,
        )
    )
    db.flush()
    return user


def run(
    db: Session,
    writer: FakeWriter,
    search: FakeSearch | None = None,
    analyzer: FakeAnalyzer | None = None,
) -> TrendReport:
    clock = FakeClock(T0)
    user = user_with_profile(db)
    report = start_report(db, clock, user)
    adapters = TrendAdapters(
        writer=writer,
        search=CachedVideoSearch(search or FakeSearch([video(i) for i in range(5)]), clock),
        analyzer=analyzer or FakeAnalyzer(),
    )
    run_report(db, clock, adapters, report.id)
    db.refresh(report)
    return report


def notes(db: Session) -> list[NotificationType]:
    return [n.type for n in db.scalars(select(Notification)).all()]


# --- başlatma (BR-21) ------------------------------------------------------------------


def test_start_creates_queued_report_and_job(db: Session) -> None:
    user = user_with_profile(db)
    report = start_report(db, FakeClock(T0), user)
    assert (report.status, report.step, report.started_at) == (TrendStatus.QUEUED, None, T0)
    job = db.scalars(select(Job)).one()
    assert (job.kind, job.payload) == (TREND_JOB_KIND, {"report_id": report.id})


def test_start_requires_brand_profile(db: Session) -> None:
    user = User(email="p@x.test", password_hash="x", role=Role.BUSINESS, created_at=T0)
    db.add(user)
    db.flush()
    with pytest.raises(AppError) as err:
        start_report(db, FakeClock(T0), user)
    assert err.value.code == "BRAND_PROFILE_REQUIRED"


@pytest.mark.parametrize(
    ("previous", "code"),
    [
        ([TrendStatus.RUNNING], "TREND_REPORT_RUNNING"),
        ([TrendStatus.QUEUED], "TREND_REPORT_RUNNING"),
        ([TrendStatus.COMPLETED] * 3, "TREND_LIMIT_EXCEEDED"),
        ([TrendStatus.COMPLETED] * 2 + [TrendStatus.FAILED] * 3, None),  # FAILED sayılmaz
    ],
)
def test_start_limits(db: Session, previous: list[TrendStatus], code: str | None) -> None:
    user = user_with_profile(db)
    for status in previous:
        db.add(TrendReport(user_id=user.id, status=status, started_at=T0 - timedelta(hours=1)))
    db.flush()
    if code is None:
        start_report(db, FakeClock(T0), user)
        return
    with pytest.raises(AppError) as err:
        start_report(db, FakeClock(T0), user)
    assert err.value.code == code


def test_yesterdays_reports_do_not_count(db: Session) -> None:
    user = user_with_profile(db)
    for _ in range(3):  # İstanbul'da dün 23:30
        db.add(
            TrendReport(
                user_id=user.id,
                status=TrendStatus.COMPLETED,
                started_at=datetime(2027, 1, 9, 20, 30, tzinfo=UTC),
            )
        )
    db.flush()
    start_report(db, FakeClock(T0), user)


# --- başarılı akış -----------------------------------------------------------------


def test_happy_path_stores_queries_sources_analyses_and_ideas(db: Session) -> None:
    writer = FakeWriter([idea(1, ("v4", "v3")), idea(2, ("v2",)), idea(3, ("v1",))])
    report = run(db, writer)
    assert (report.status, report.step, report.reason) == (TrendStatus.COMPLETED, None, None)
    assert report.queries == ["kahve", "filtre kahve", "latte"] and report.finished_at == T0
    videos = db.scalars(select(TrendVideo).order_by(TrendVideo.id)).all()
    assert [v.platform_video_id for v in videos] == ["v4", "v3", "v2", "v1", "v0"]  # günlük ort.
    assert videos[0].analysis == ANALYSIS.as_dict() and videos[0].url.endswith("/v4")
    ideas = db.scalars(select(TrendIdea).order_by(TrendIdea.id)).all()
    by_vid = {v.platform_video_id: v.id for v in videos}
    assert ideas[0].source_video_ids == [by_vid["v4"], by_vid["v3"]]
    assert len(ideas) == 3 and notes(db) == [NotificationType.TREND_COMPLETED]
    sent = writer.calls[0]
    assert sent["count"] == 8 and [s.video_id for s in sent["sources"]] == [
        "v4",
        "v3",
        "v2",
        "v1",
        "v0",
    ]  # type: ignore[union-attr]


def test_invalid_idea_is_regenerated_once_then_dropped(db: Session) -> None:
    bad = idea(9, title="Kaynak video 1")  # kaynak başlığı kopyası (BR-20)
    banned = idea(8, hook="Ucuz kahve sırrı")  # yasaklı kelime
    writer = FakeWriter([idea(1), bad, banned], [idea(2), idea(7, sources=("yok",))])
    report = run(db, writer)
    assert report.status is TrendStatus.COMPLETED
    titles = [i.title for i in db.scalars(select(TrendIdea).order_by(TrendIdea.id))]
    assert titles == ["Fikir 1: kahvenin sırrı", "Fikir 2: kahvenin sırrı"]
    retry = writer.calls[1]
    assert retry["count"] == 2 and len(retry["rejected"]) == 2  # type: ignore[arg-type]


def test_query_list_is_trimmed_to_five_and_deduplicated(db: Session) -> None:
    search = FakeSearch([video(i) for i in range(5)])
    writer = FakeWriter([idea(1)], queries=["a", "b", "A ", "c", "d", "e", "f"])
    report = run(db, writer, search)
    assert report.queries == ["a", "b", "c", "d", "e"] and search.calls == report.queries


# --- FAILED nedenleri (karar tablosu, FR-23 c/d/e/g) ---------------------------------


@pytest.mark.parametrize(
    ("writer", "search", "analyzer", "reason", "step"),
    [
        (
            FakeWriter(queries=AdapterTimeout("x")),
            None,
            None,
            TrendFailReason.AI_UNAVAILABLE,
            TrendStep.RESEARCH,
        ),
        (
            FakeWriter(queries=["tek"]),
            None,
            None,
            TrendFailReason.AI_UNAVAILABLE,
            TrendStep.RESEARCH,
        ),  # < 3 ifade
        (
            FakeWriter(),
            FakeSearch(AdapterUnavailable("x")),
            None,
            TrendFailReason.SOURCE_UNAVAILABLE,
            TrendStep.COLLECT,
        ),
        (
            FakeWriter(),
            FakeSearch([video(1, duration_s=90), video(2, views=10)]),
            None,
            TrendFailReason.NO_SOURCES,
            TrendStep.COLLECT,
        ),
        (
            FakeWriter(),
            None,
            FakeAnalyzer({"v0", "v1", "v2"}),
            TrendFailReason.ANALYSIS_FAILED,
            TrendStep.ANALYZE,
        ),
        (
            FakeWriter(AdapterUnavailable("x")),
            None,
            None,
            TrendFailReason.AI_UNAVAILABLE,
            TrendStep.ADAPT,
        ),
        (
            FakeWriter(AdapterInvalidOutput("x"), AdapterInvalidOutput("x")),
            None,
            None,
            TrendFailReason.NO_VALID_IDEAS,
            TrendStep.ADAPT,
        ),
        (
            FakeWriter([idea(1, title="")], [idea(2, outline=("tek",))]),
            None,
            None,
            TrendFailReason.NO_VALID_IDEAS,
            TrendStep.ADAPT,
        ),
    ],
)
def test_failures(
    db: Session,
    writer: FakeWriter,
    search: FakeSearch | None,
    analyzer: FakeAnalyzer | None,
    reason: TrendFailReason,
    step: TrendStep,
) -> None:
    report = run(db, writer, search, analyzer)
    assert (report.status, report.reason, report.step) == (TrendStatus.FAILED, reason, step)
    assert report.finished_at == T0 and notes(db) == [NotificationType.TREND_FAILED]
    assert db.scalars(select(TrendIdea)).all() == []


def test_two_analyses_failing_of_five_still_completes(db: Session) -> None:
    report = run(db, FakeWriter([idea(1, ("v4",))]), analyzer=FakeAnalyzer({"v0", "v1"}))
    assert report.status is TrendStatus.COMPLETED
    assert sorted(v.platform_video_id for v in db.scalars(select(TrendVideo))) == ["v2", "v3", "v4"]


def test_idea_citing_only_dropped_video_is_invalid(db: Session) -> None:
    writer = FakeWriter([idea(1, ("v0",)), idea(2, ("v4",))], [])
    run(db, writer, analyzer=FakeAnalyzer({"v0"}))
    assert [i.title for i in db.scalars(select(TrendIdea))] == ["Fikir 2: kahvenin sırrı"]


# --- önbellek (K-113), kurtarma, erişim ----------------------------------------------


def test_same_day_queries_are_served_from_cache() -> None:
    search = FakeSearch([video(1)])
    clock = FakeClock(T0)
    cached = CachedVideoSearch(search, clock)
    for _ in range(2):
        cached.search_short_videos(query="kahve", region="TR", language="TR", published_after=T0)
    clock.advance(timedelta(days=1))
    cached.search_short_videos(query="kahve", region="TR", language="TR", published_after=T0)
    assert search.calls == ["kahve", "kahve"]


def test_recover_fails_running_reports(db: Session) -> None:
    user = user_with_profile(db)
    running = TrendReport(
        user_id=user.id, status=TrendStatus.RUNNING, step=TrendStep.ANALYZE, started_at=T0
    )
    queued = TrendReport(user_id=user.id, status=TrendStatus.QUEUED, started_at=T0)
    db.add_all([running, queued])
    db.flush()
    recover_reports(db, FakeClock(T0), T0)
    assert (running.status, running.reason) == (TrendStatus.FAILED, TrendFailReason.AI_UNAVAILABLE)
    assert queued.status is TrendStatus.QUEUED  # işi kuyrukta duruyor


def test_users_see_only_their_reports(db: Session) -> None:
    a, b = user_with_profile(db), user_with_profile(db, "b@x.test")
    mine = start_report(db, FakeClock(T0), a)
    assert [r.id for r in list_reports(db, user_id=a.id)] == [mine.id]
    assert list_reports(db, user_id=b.id) == []
    with pytest.raises(AppError) as err:
        get_report(db, user_id=b.id, report_id=mine.id)
    assert err.value.code == "NOT_FOUND"


def test_unexpected_error_fails_report_instead_of_hanging(db: Session) -> None:
    class Broken(FakeAnalyzer):
        def analyze_video(self, *, video_url: str, brand: BrandContext) -> VideoAnalysis:
            raise RuntimeError("beklenmeyen")

    report = run(db, FakeWriter(), analyzer=Broken())
    assert (report.status, report.reason) == (TrendStatus.FAILED, TrendFailReason.AI_UNAVAILABLE)


def test_video_without_thumbnail_is_saved(db: Session) -> None:
    search = FakeSearch([video(i, thumbnail_url="") for i in range(3)])
    assert run(db, FakeWriter([idea(1)]), search).status is TrendStatus.COMPLETED
