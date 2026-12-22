"""T22.6 — Gerçek video hattının bağlanması (FR-20(b)(e)(f), FR-21(d))."""

import time
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.adapters.base import AdapterUnavailable
from app.adapters.guard import run_with_progress
from app.clock import FakeClock
from app.enums import ProjectStatus, Role, VisualStyle
from app.models import RenderJob, User
from app.pricing import UnitPrices
from app.services.cost import CostPolicy
from app.services.render import (
    RenderAdapters,
    RenderStep,
    RenderTracker,
    run_render,
    start_render,
)
from tests.unit.test_render_service import (
    T0,
    FakeComposer,
    FakeSpeech,
    FakeVisual,
    make_project,
)

PRICES = UnitPrices(
    image=Decimal("0.04"),
    clip_second=Decimal("0.05"),
    speech_per_1k_chars=Decimal("1.00"),
    text_call=Decimal("0.01"),
)
REAL = CostPolicy(prices=PRICES, limit_usd=Decimal("1.00"), trial=False)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.fixture
def user(db: Session) -> User:
    u = User(email="elif@kahveci.test", password_hash="-", role=Role.BUSINESS, created_at=T0)
    db.add(u)
    db.commit()
    return u


class FakeClip:
    def __init__(self, exc: Exception | None = None) -> None:
        self.calls: list[dict[str, object]] = []
        self.exc = exc

    def generate_clip(
        self, *, description: str, style: VisualStyle, duration_s: int, output_path: Path
    ) -> Path:
        self.calls.append({"description": description, "duration_s": duration_s})
        if self.exc:
            raise self.exc
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"clip")
        return output_path


def _start(db: Session, clock: FakeClock, user: User) -> tuple[RenderJob, object]:
    project = make_project(db, user)
    job = start_render(db, clock, user, project, REAL)
    db.commit()
    return job, project


@pytest.mark.req("FR-20", "FR-21")
def test_clip_replaces_first_visual_and_actual_cost_counts_steps(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    job, project = _start(db, clock, user)
    assert job.clip_seconds == 6
    visual, clip, composer = FakeVisual(), FakeClip(), FakeComposer()
    fakes = RenderAdapters(FakeSpeech(), visual, composer, clip)
    run_render(db, clock, fakes, tmp_path, job.id, cost=REAL)

    assert project.status is ProjectStatus.RENDERED  # type: ignore[attr-defined]
    assert sorted(c["description"] for c in visual.calls) == ["Görsel 2", "Görsel 3"]
    assert clip.calls == [{"description": "Görsel 1", "duration_s": 6}]
    request = composer.requests[0]
    assert request.opening_clip is not None and request.opening_clip.name == "acilis.mp4"
    # 2 görsel 0,08 + 6 sn klip 0,30 + 27 ses karakteri 0,027 + metin çağrısı 0,01 = 0,42
    assert job.actual_cost_usd == Decimal("0.42")
    assert (job.progress, job.step) == (100, "COMPOSE")
    assert project.render_cost_usd == Decimal("0.42")  # type: ignore[attr-defined]


@pytest.mark.req("FR-20", "FR-21")
def test_clip_failure_fails_render_and_counts_only_finished_steps(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    job, project = _start(db, clock, user)
    fakes = RenderAdapters(
        FakeSpeech(), FakeVisual(), FakeComposer(), FakeClip(AdapterUnavailable("5xx"))
    )
    run_render(db, clock, fakes, tmp_path, job.id, cost=REAL)
    assert project.status is ProjectStatus.RENDER_FAILED  # type: ignore[attr-defined]
    assert job.error == "CLIP_FAILED"  # FR-20(f): klipsiz devam edilmez
    assert job.actual_cost_usd == Decimal("0.09")  # 2 görsel + metin çağrısı
    assert project.render_cost_usd is None  # type: ignore[attr-defined]  # yalnızca hazır videoda
    assert job.step == "CLIP"


@pytest.mark.req("FR-20")
def test_clip_planned_but_no_clip_provider_fails(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    job, _ = _start(db, clock, user)
    run_render(
        db, clock, RenderAdapters(FakeSpeech(), FakeVisual(), FakeComposer()), tmp_path, job.id
    )
    assert job.error == "CLIP_FAILED"


@pytest.mark.req("FR-20")
def test_tracker_progress_and_steps() -> None:
    tracker = RenderTracker(images=2, clip=True, scenes=3)
    assert (tracker.progress, tracker.step) == (0, RenderStep.VISUALS)
    tracker.image_done()
    tracker.image_done()
    tracker.begin(RenderStep.CLIP)
    before_clip = tracker.progress
    tracker.clip_done(6)
    assert 0 < before_clip < tracker.progress < 100
    tracker.begin(RenderStep.SPEECH)
    for _ in range(3):
        tracker.speech_done(10)
    tracker.begin(RenderStep.COMPOSE)
    assert tracker.progress < 100
    tracker.finish()
    assert tracker.progress == 100
    assert tracker.usage(text_calls=1).speech_chars == 30


@pytest.mark.req("FR-20")
def test_project_shows_progress_while_rendering(db: Session, clock: FakeClock, user: User) -> None:
    job, project = _start(db, clock, user)
    assert (project.render_progress, project.render_step) == (0, None)  # type: ignore[attr-defined]
    job.progress, job.step = 40, RenderStep.CLIP
    assert (project.render_progress, project.render_step) == (40, "CLIP")  # type: ignore[attr-defined]


@pytest.mark.req("FR-20")
def test_run_with_timeout_ticks_while_waiting() -> None:
    ticks: list[int] = []

    def slow() -> str:
        time.sleep(0.25)
        return "ok"

    assert run_with_progress(slow, 5, lambda: ticks.append(1), 0.05) == "ok"
    assert len(ticks) >= 2
