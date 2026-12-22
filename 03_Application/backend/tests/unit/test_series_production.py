"""Seri üretim hattı (FR-18c, d; NFR-06c; T12.3). Render'ın kendisi (FFmpeg) burada
çalıştırılmaz: 1. adımdan sonra render sonucu `after_render` ile verilir."""

from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import AdapterKind
from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.config import TextFault
from app.enums import (
    ApprovalMode,
    NotificationType,
    Platform,
    PostStatus,
    ProjectStatus,
    RenderJobStatus,
    SeriesRunStatus,
    SeriesStatus,
    TopicStatus,
)
from app.models.brand_profile import BrandProfile
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.render_job import RenderJob
from app.models.series import SeriesRun
from app.services.series_production import (
    INTERRUPTED,
    PRODUCTION_JOB_KIND,
    SeriesProduction,
)
from tests.conftest import make_settings
from tests.unit.test_post_scheduling import PROFILES
from tests.unit.test_series_runs import ACTIVATED, PRODUCTION, SLOT, Env

pytestmark = pytest.mark.req("FR-18")


class Prod(Env):
    def __init__(self, db: Session, tmp_path: Path) -> None:
        super().__init__(db)
        self.profile = BrandProfile(
            user_id=self.user.id,
            business_name="Moda Kahve",
            sector="FOOD_BEVERAGE",
            audience="Kadıköy kahve severler",
            tone="FRIENDLY",
            cta=None,
            banned_words=["ucuz"],
            created_at=ACTIVATED,
            updated_at=ACTIVATED,
        )
        db.add(self.profile)
        db.flush()
        self.faults = FaultInjector()
        self.factory = AdapterFactory(
            settings=make_settings(tmp_path), faults=self.faults, clock=self.clock
        )
        self.line = SeriesProduction(self.factory, PROFILES)

    def start(self) -> SeriesRun:
        """Tick (S5) + 1. adım."""
        [run_id] = self.at(PRODUCTION)
        run = self.db.get_one(SeriesRun, run_id)
        self.line.produce(self.db, run_id)
        return run

    def project(self, **kw: Any) -> VideoProject:  # type: ignore[override]
        if kw:
            return super().project(**kw)
        run = self.db.scalars(select(SeriesRun)).one()
        assert run.project_id is not None
        return self.db.get_one(VideoProject, run.project_id)

    def rendered(self, reason: str | None = None) -> None:
        project = self.project()
        if reason is None:
            project.status = ProjectStatus.RENDERED
            project.video_path = "videos/s.mp4"
            project.video_duration = 30.0
        else:
            project.status = ProjectStatus.RENDER_FAILED
        self.line.after_render(self.db, self.clock, project, reason)

    def post(self) -> ScheduledPost | None:
        return self.db.scalars(select(ScheduledPost)).first()

    def skipped_with(self, run: SeriesRun, reason: str) -> None:
        assert (run.status, run.reason) == (SeriesRunStatus.SKIPPED, reason)
        assert run.finished_at == self.clock.now()
        assert self.statuses()[0] == ("V60 ile filtre kahve", TopicStatus.QUEUED)  # başa döndü
        assert self.series.status is SeriesStatus.ACTIVE
        assert (NotificationType.SERIES_RUN_SKIPPED, self.series.id) in self.notes()


@pytest.fixture
def p(db: Session, tmp_path: Path) -> Prod:
    return Prod(db, tmp_path)


def test_step1_creates_project_script_and_render(p: Prod) -> None:
    run = p.start()
    project = p.project()
    assert run.status is SeriesRunStatus.RUNNING
    assert (project.topic, project.target_platforms) == (
        "V60 ile filtre kahve",
        [Platform.INSTAGRAM_REELS],
    )
    assert (project.language, project.voice, project.visual_style, project.target_duration) == (
        p.series.language,
        p.series.voice,
        p.series.visual_style,
        30,
    )
    assert project.status is ProjectStatus.RENDERING
    assert project.script_title  # senaryo üretildi (FR-06)
    jobs = p.db.scalars(select(RenderJob).where(RenderJob.project_id == project.id)).all()
    assert [j.status for j in jobs] == [RenderJobStatus.QUEUED]  # kota sayılır (BR-03)


@pytest.mark.req("FR-19")
@pytest.mark.parametrize(
    ("mode", "status"),
    [
        (ApprovalMode.MANUAL_APPROVAL, PostStatus.PENDING_APPROVAL),
        (ApprovalMode.AUTO_PUBLISH, PostStatus.SCHEDULED),
    ],
)
def test_step2_creates_post_for_slot(p: Prod, mode: ApprovalMode, status: PostStatus) -> None:
    p.series.approval_mode = mode
    run = p.start()
    p.rendered()
    post = p.post()
    assert post is not None
    assert (post.status, post.scheduled_at, post.social_account_id) == (status, SLOT, p.ig.id)
    project = p.project()
    caption = project.captions[0]
    assert post.caption_text.startswith(caption.text)
    assert all(tag in post.caption_text for tag in caption.hashtags)
    assert (run.status, run.post_id, run.reason) == (SeriesRunStatus.COMPLETED, post.id, None)
    assert run.finished_at == p.clock.now()
    assert p.statuses()[0] == ("V60 ile filtre kahve", TopicStatus.IN_PROGRESS)
    assert NotificationType.SERIES_RUN_SKIPPED not in [n for n, _ in p.notes()]
    approval = (NotificationType.APPROVAL_REQUIRED, post.id)
    assert (approval in p.notes()) is (mode is ApprovalMode.MANUAL_APPROVAL)


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(
    "fault",
    [TextFault.TIMEOUT, TextFault.SERVER_ERROR, TextFault.INVALID_OUTPUT, TextFault.BANNED_WORD],
)
def test_caption_failure_falls_back_to_title(p: Prod, fault: TextFault) -> None:
    """FR-18c: açıklama üretilemez/geçersizse hashtag'siz senaryo başlığı."""
    run = p.start()
    p.faults.set_text(AdapterKind.CAPTION, fault)
    p.rendered()
    post = p.post()
    assert post is not None
    assert post.caption_text == p.project().script_title
    assert "#" not in post.caption_text
    assert run.status is SeriesRunStatus.COMPLETED


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        (TextFault.TIMEOUT, "AI_SERVICE_UNAVAILABLE"),
        (TextFault.SERVER_ERROR, "AI_SERVICE_UNAVAILABLE"),
        (TextFault.INVALID_OUTPUT, "AI_INVALID_OUTPUT"),
    ],
)
def test_script_failure_skips_run(p: Prod, fault: TextFault, reason: str) -> None:
    p.faults.set_text(AdapterKind.SCRIPT, fault)
    run = p.start()
    p.skipped_with(run, reason)
    assert p.project().status is ProjectStatus.DRAFT
    assert p.db.scalars(select(RenderJob)).all() == []


@pytest.mark.req("BR-03")
def test_quota_filled_meanwhile_skips_run(p: Prod) -> None:
    [run_id] = p.at(PRODUCTION)
    other = p.project(status=ProjectStatus.RENDERED)
    p.db.add_all(
        RenderJob(project_id=other.id, status=RenderJobStatus.SUCCEEDED, started_at=ACTIVATED)
        for _ in range(10)
    )
    p.line.produce(p.db, run_id)
    p.skipped_with(p.db.get_one(SeriesRun, run_id), "QUOTA_EXCEEDED")


def test_render_failure_skips_run(p: Prod) -> None:
    run = p.start()
    p.rendered("RENDER_TIMEOUT")
    p.skipped_with(run, "RENDER_TIMEOUT")
    assert p.post() is None


@pytest.mark.req("BR-06")
def test_post_conflict_at_publish_time_skips_run(p: Prod) -> None:
    run = p.start()
    p.post_at(p.ig, SLOT + timedelta(minutes=30), PostStatus.SCHEDULED)
    p.rendered()
    p.skipped_with(run, "SCHEDULE_CONFLICT")


def test_account_expired_before_publish_skips_run(p: Prod) -> None:
    run = p.start()
    p.ig.token_expires_at = p.clock.now() - timedelta(minutes=1)
    p.rendered()
    p.skipped_with(run, "ACCOUNT_NOT_AVAILABLE")


def test_account_removed_during_run(p: Prod) -> None:
    [run_id] = p.at(PRODUCTION)
    p.series.social_account_id = None
    p.line.produce(p.db, run_id)
    p.skipped_with(p.db.get_one(SeriesRun, run_id), "ACCOUNT_NOT_AVAILABLE")


def test_account_removed_before_publish(p: Prod) -> None:
    run = p.start()
    p.series.social_account_id = None
    p.rendered()
    p.skipped_with(run, "ACCOUNT_NOT_AVAILABLE")


def test_missing_brand_profile_skips(p: Prod) -> None:
    [run_id] = p.at(PRODUCTION)
    p.db.delete(p.profile)
    p.db.flush()
    p.line.produce(p.db, run_id)
    p.skipped_with(p.db.get_one(SeriesRun, run_id), "BRAND_PROFILE_REQUIRED")


def test_missing_topic_skips(p: Prod) -> None:
    [run_id] = p.at(PRODUCTION)
    run = p.db.get_one(SeriesRun, run_id)
    first = p.db.get(type(p.topic("x" * 12)), run.topic_id)
    assert first is not None
    run.topic_id = None
    first.status = TopicStatus.QUEUED  # elle geri al (konu bağı kopmuş senaryo)
    p.line.produce(p.db, run_id)
    assert (run.status, run.reason) == (SeriesRunStatus.SKIPPED, "QUEUE_EMPTY")


@pytest.mark.req("FR-16")
def test_series_stopped_before_step1(p: Prod) -> None:
    [run_id] = p.at(PRODUCTION)
    p.series.status = SeriesStatus.STOPPED
    p.line.produce(p.db, run_id)
    run = p.db.get_one(SeriesRun, run_id)
    assert (run.status, run.reason) == (SeriesRunStatus.SKIPPED, "SERIES_STATE_INVALID")
    assert p.statuses()[0][1] is TopicStatus.QUEUED
    assert p.notes() == []  # kullanıcının kendi işlemi
    assert run.project_id is None


@pytest.mark.req("FR-16")
def test_series_stopped_before_step2(p: Prod) -> None:
    run = p.start()
    p.series.status = SeriesStatus.STOPPED
    p.rendered()
    assert (run.status, run.reason) == (SeriesRunStatus.SKIPPED, "SERIES_STATE_INVALID")
    assert p.post() is None


def test_paused_series_still_finishes_running_run(p: Prod) -> None:
    """K-53: duraklatma yeni slotları durdurur; başlamış çalıştırma tamamlanır."""
    run = p.start()
    p.series.status = SeriesStatus.PAUSED
    p.rendered()
    assert run.status is SeriesRunStatus.COMPLETED


def test_produce_ignores_closed_missing_or_advanced_runs(p: Prod) -> None:
    run = p.start()
    project_id = run.project_id
    p.line.produce(p.db, run.id)  # zaten ilerledi
    p.line.produce(p.db, 9999)  # yok
    run.status = SeriesRunStatus.SKIPPED
    p.line.produce(p.db, run.id)
    assert run.project_id == project_id
    assert len(p.db.scalars(select(VideoProject)).all()) == 1


def test_after_render_ignores_unrelated_or_closed(p: Prod) -> None:
    manual = p.project(status=ProjectStatus.RENDERED)
    p.line.after_render(p.db, p.clock, manual, None)
    run = p.start()
    run.status = SeriesRunStatus.SKIPPED
    p.rendered()
    assert p.post() is None


@pytest.mark.req("NFR-06")
def test_recovery_skips_running_runs(p: Prod) -> None:
    run = p.start()
    done = SeriesRun(
        series_id=p.series.id,
        slot_at=SLOT + timedelta(days=7),
        status=SeriesRunStatus.COMPLETED,
        created_at=ACTIVATED,
    )
    p.db.add(done)
    p.db.flush()
    assert p.line.recover(p.db) == 1
    p.skipped_with(run, INTERRUPTED)
    assert done.status is SeriesRunStatus.COMPLETED


def test_register_wires_job_and_recovery(p: Prod) -> None:
    class FakeJobs:
        def __init__(self) -> None:
            self.handlers: dict[str, Any] = {}
            self.hooks: dict[str, Any] = {}

        def register(self, kind: str, handler: Any) -> None:
            self.handlers[kind] = handler

        def add_recovery_hook(self, name: str, hook: Any) -> None:
            self.hooks[name] = hook

    jobs = FakeJobs()
    p.line.register(jobs)  # type: ignore[arg-type]
    [run_id] = p.at(PRODUCTION)
    jobs.handlers[PRODUCTION_JOB_KIND](p.db, {"run_id": run_id})
    run = p.db.get_one(SeriesRun, run_id)
    assert run.project_id is not None
    jobs.hooks["series_runs_interrupted"](p.db, p.clock.now())
    assert run.reason == INTERRUPTED


@pytest.mark.req("NFR-05")
def test_unexpected_error_in_step1_skips_run(p: Prod, monkeypatch: pytest.MonkeyPatch) -> None:
    """D-006: beklenmeyen hata çalıştırmayı RUNNING'de bırakmaz; INTERNAL_ERROR ile SKIPPED."""
    from app.services import series_production

    def boom(*_a: object, **_k: object) -> None:
        raise LookupError("bozuk kayıt")

    monkeypatch.setattr(series_production, "generate_script", boom)
    run = p.start()
    p.skipped_with(run, "INTERNAL_ERROR")


@pytest.mark.req("NFR-05")
def test_unexpected_error_in_step2_skips_run(p: Prod, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import series_production

    run = p.start()

    def boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("beklenmeyen")

    monkeypatch.setattr(series_production, "schedule_post", boom)
    p.rendered()
    p.skipped_with(run, "INTERNAL_ERROR")
    assert p.post() is None


@pytest.mark.req("FR-24")
def test_topic_from_trend_idea_carries_idea_to_project(p: Prod) -> None:
    from app.enums import TrendStatus
    from app.models.series import SeriesTopic
    from app.models.trend import TrendIdea, TrendReport

    report = TrendReport(
        user_id=p.series.user_id, status=TrendStatus.COMPLETED, started_at=p.clock.now()
    )
    p.db.add(report)
    p.db.flush()
    idea = TrendIdea(report_id=report.id, title="F", hook="K", outline=["a"], source_video_ids=[])
    p.db.add(idea)
    p.db.flush()
    head = p.db.scalars(select(SeriesTopic).order_by(SeriesTopic.position)).first()
    assert head is not None
    head.trend_idea_id = idea.id
    p.start()
    assert p.project().trend_idea_id == idea.id
