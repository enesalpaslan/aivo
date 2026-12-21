"""T6.2 — Render servisi (FR-08a–f, BR-03, FR-13b)."""

import time
import wave
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import (
    AdapterTimeout,
    AdapterUnavailable,
    ComposedVideo,
    ComposeError,
    ComposeRequest,
    Speech,
)
from app.clock import FakeClock
from app.enums import (
    Language,
    NotificationType,
    Platform,
    ProjectStatus,
    RenderJobStatus,
    Role,
    Sector,
    Tone,
    VisualStyle,
    Voice,
)
from app.errors import AppError
from app.models import BrandProfile, Notification, RenderJob, Scene, User, VideoProject
from app.models.job import Job
from app.pricing import UnitPrices
from app.services.cost import CostPolicy
from app.services.quota import get_quota
from app.services.render import (
    RENDER_JOB_KIND,
    RenderAdapters,
    run_render,
    start_render,
)

T0 = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)
CTA = "Profildeki linkten sipariş verin"


# --- sahte adaptörler ---


class FakeSpeech:
    def __init__(self, fail_at: int | None = None, exc: Exception | None = None) -> None:
        self.calls: list[dict[str, object]] = []
        self.fail_at, self.exc = fail_at, exc

    def synthesize(self, *, text: str, voice: Voice, output_path: Path) -> Speech:
        self.calls.append({"text": text, "voice": voice})
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if self.fail_at == len(self.calls):
            if self.exc:
                raise self.exc
            output_path.write_bytes(b"not a wav")  # geçersiz çıktı
            return Speech(output_path, 0.0)
        with wave.open(str(output_path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes(b"\0\0" * 8000)
        return Speech(output_path, 1.0)


class FakeVisual:
    def __init__(self, size: tuple[int, int] = (1080, 1920), exc: Exception | None = None) -> None:
        self.calls: list[dict[str, object]] = []
        self.size, self.exc = size, exc

    def get_visual(self, *, description: str, style: VisualStyle, output_path: Path) -> Path:
        self.calls.append({"description": description, "style": style})
        if self.exc:
            raise self.exc
        output_path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", self.size).save(output_path, "PNG")
        return output_path


class FakeComposer:
    def __init__(self, exc: Exception | None = None, delay: float = 0.0) -> None:
        self.requests: list[ComposeRequest] = []
        self.exc, self.delay = exc, delay

    def compose(self, request: ComposeRequest) -> ComposedVideo:
        self.requests.append(request)
        time.sleep(self.delay)
        if self.exc:
            raise self.exc
        request.output_path.parent.mkdir(parents=True, exist_ok=True)
        request.output_path.write_bytes(b"mp4")
        return ComposedVideo(request.output_path, 12.34)


def adapters(
    speech: FakeSpeech | None = None,
    visual: FakeVisual | None = None,
    composer: FakeComposer | None = None,
) -> RenderAdapters:
    return RenderAdapters(
        speech or FakeSpeech(), visual or FakeVisual(), composer or FakeComposer()
    )


# --- veri ---


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.fixture
def user(db: Session) -> User:
    u = User(email="elif@kahveci.test", password_hash="-", role=Role.BUSINESS, created_at=T0)
    db.add(u)
    db.flush()
    db.add(
        BrandProfile(
            user_id=u.id,
            business_name="Moda Kahve",
            sector=Sector.FOOD_BEVERAGE,
            audience="Kahve severler",
            tone=Tone.FRIENDLY,
            cta=CTA,
            banned_words=[],
            created_at=T0,
            updated_at=T0,
        )
    )
    db.commit()
    return u


def make_project(
    db: Session, user: User, status: ProjectStatus = ProjectStatus.SCRIPT_READY
) -> VideoProject:
    p = VideoProject(
        user_id=user.id,
        topic="Tarçınlı latte",
        target_platforms=[Platform.TIKTOK],
        language=Language.TR,
        voice=Voice.TR_MALE,
        visual_style=VisualStyle.ILLUSTRATION,
        target_duration=30,
        status=status,
        script_title="Tarçınlı latte zamanı",
        created_at=T0,
        updated_at=T0,
    )
    p.scenes = [
        Scene(position=i, narration=f"Anlatım {i}", visual_description=f"Görsel {i}")
        for i in (1, 2, 3)
    ]
    db.add(p)
    db.commit()
    return p


def started(db: Session, clock: FakeClock, user: User) -> tuple[VideoProject, RenderJob]:
    project = make_project(db, user)
    job = start_render(db, clock, user, project)
    db.commit()
    return project, job


def notifications(db: Session) -> list[tuple[NotificationType, int]]:
    return [(n.type, n.related_id) for n in db.scalars(select(Notification))]


# --- başlatma (FR-08a) ---


@pytest.mark.req("FR-08")
@pytest.mark.parametrize("status", [ProjectStatus.SCRIPT_READY, ProjectStatus.RENDER_FAILED])
def test_start_allowed_states(
    db: Session, clock: FakeClock, user: User, status: ProjectStatus
) -> None:
    project = make_project(db, user, status)
    job = start_render(db, clock, user, project)
    assert project.status is ProjectStatus.RENDERING
    assert (job.status, job.started_at, job.project_id) == (RenderJobStatus.QUEUED, T0, project.id)
    queued = db.scalars(select(Job)).one()
    assert (queued.kind, queued.payload) == (RENDER_JOB_KIND, {"render_job_id": job.id})


@pytest.mark.req("FR-08")
@pytest.mark.parametrize(
    "status", [ProjectStatus.DRAFT, ProjectStatus.RENDERING, ProjectStatus.RENDERED]
)
def test_start_rejected_states(
    db: Session, clock: FakeClock, user: User, status: ProjectStatus
) -> None:
    project = make_project(db, user, status)
    with pytest.raises(AppError) as err:
        start_render(db, clock, user, project)
    assert err.value.code == "PROJECT_STATE_INVALID"
    assert project.status is status
    assert db.scalars(select(RenderJob)).all() == []


def _fill_quota(db: Session, user: User) -> None:
    other = make_project(db, user, ProjectStatus.RENDERED)
    db.add_all(
        RenderJob(project_id=other.id, status=RenderJobStatus.SUCCEEDED, started_at=T0)
        for _ in range(10)
    )
    db.commit()


@pytest.mark.req("FR-08", "BR-03")
def test_start_quota_exceeded_changes_nothing(db: Session, clock: FakeClock, user: User) -> None:
    _fill_quota(db, user)
    project = make_project(db, user)
    with pytest.raises(AppError) as err:
        start_render(db, clock, user, project)
    assert err.value.code == "QUOTA_EXCEEDED"
    assert project.status is ProjectStatus.SCRIPT_READY
    assert db.scalars(select(Job)).all() == []


@pytest.mark.req("FR-08", "BR-03")
def test_state_checked_before_quota(db: Session, clock: FakeClock, user: User) -> None:
    _fill_quota(db, user)
    with pytest.raises(AppError) as err:
        start_render(db, clock, user, make_project(db, user, ProjectStatus.DRAFT))
    assert err.value.code == "PROJECT_STATE_INVALID"


@pytest.mark.req("BR-03")
def test_started_job_counts_toward_quota(db: Session, clock: FakeClock, user: User) -> None:
    started(db, clock, user)
    assert get_quota(db, clock, user).used == 1


# --- yürütme (FR-08b–f) ---


@pytest.mark.req("FR-08", "FR-13")
def test_run_success(db: Session, clock: FakeClock, user: User, tmp_path: Path) -> None:
    project, job = started(db, clock, user)
    speech, visual, composer = FakeSpeech(), FakeVisual(), FakeComposer()
    clock.advance(timedelta(seconds=40))
    run_render(db, clock, adapters(speech, visual, composer), tmp_path, job.id)
    db.commit()

    assert project.status is ProjectStatus.RENDERED
    assert project.video_duration == 12.3  # 0,1 sn hassasiyet (FR-08e)
    assert project.video_path == f"videos/project_{project.id}/render_{job.id}.mp4"
    assert (tmp_path / project.video_path).exists()
    assert (job.status, job.error, job.finished_at) == (
        RenderJobStatus.SUCCEEDED,
        None,
        clock.now(),
    )
    assert notifications(db) == [(NotificationType.RENDER_SUCCEEDED, project.id)]
    # FR-08b: projenin sesi/stili, sahne sırası, altyazı = anlatım; FR-08c: CTA
    assert [c["text"] for c in speech.calls] == ["Anlatım 1", "Anlatım 2", "Anlatım 3"]
    assert {c["voice"] for c in speech.calls} == {Voice.TR_MALE}
    assert [c["description"] for c in visual.calls] == ["Görsel 1", "Görsel 2", "Görsel 3"]
    assert {c["style"] for c in visual.calls} == {VisualStyle.ILLUSTRATION}
    request = composer.requests[0]
    assert [s.subtitle for s in request.scenes] == ["Anlatım 1", "Anlatım 2", "Anlatım 3"]
    assert request.cta == CTA
    assert not (tmp_path / "tmp" / f"render_{job.id}").exists()  # ara dosyalar silindi


@pytest.mark.req("FR-08")
def test_run_without_cta(db: Session, clock: FakeClock, user: User, tmp_path: Path) -> None:
    db.scalars(select(BrandProfile)).one().cta = None
    _, job = started(db, clock, user)
    composer = FakeComposer()
    run_render(db, clock, adapters(composer=composer), tmp_path, job.id)
    assert composer.requests[0].cta is None


FAILURES = [
    pytest.param(
        adapters(speech=FakeSpeech(2, AdapterTimeout("t"))), "TTS_FAILED", id="tts-timeout"
    ),
    pytest.param(
        adapters(speech=FakeSpeech(1, AdapterUnavailable("5xx"))), "TTS_FAILED", id="tts-5xx"
    ),
    pytest.param(adapters(speech=FakeSpeech(3)), "TTS_FAILED", id="tts-invalid-output"),
    pytest.param(
        adapters(visual=FakeVisual(exc=AdapterUnavailable("x"))), "VISUAL_FAILED", id="visual-5xx"
    ),
    pytest.param(
        adapters(visual=FakeVisual(size=(100, 100))), "VISUAL_FAILED", id="visual-invalid-output"
    ),
    pytest.param(
        adapters(composer=FakeComposer(ComposeError("ffmpeg"))), "COMPOSE_FAILED", id="compose"
    ),
    pytest.param(
        adapters(composer=FakeComposer(AdapterTimeout("10dk"))),
        "RENDER_TIMEOUT",
        id="compose-timeout",
    ),
    pytest.param(
        adapters(composer=FakeComposer(RuntimeError("?"))), "COMPOSE_FAILED", id="compose-other"
    ),
]


@pytest.mark.req("FR-08", "FR-13")
@pytest.mark.parametrize(("fakes", "reason"), FAILURES)
def test_run_failure(
    db: Session, clock: FakeClock, user: User, tmp_path: Path, fakes: RenderAdapters, reason: str
) -> None:
    project, job = started(db, clock, user)
    run_render(db, clock, fakes, tmp_path, job.id)
    db.commit()
    assert project.status is ProjectStatus.RENDER_FAILED
    assert project.render_error == reason
    assert (project.video_path, project.video_duration) == (None, None)
    assert (job.status, job.error) == (RenderJobStatus.FAILED, reason)
    assert notifications(db) == [(NotificationType.RENDER_FAILED, project.id)]
    assert get_quota(db, clock, user).used == 0  # başarısız render kotadan düşmez (BR-03)
    assert not (tmp_path / "tmp" / f"render_{job.id}").exists()


@pytest.mark.req("FR-08")
def test_run_overall_timeout(db: Session, clock: FakeClock, user: User, tmp_path: Path) -> None:
    """FR-08f: iş süresi sınırı (testte 0,2 sn; gerçekte 10 dk) aşılırsa RENDER_FAILED."""
    project, job = started(db, clock, user)
    run_render(
        db, clock, adapters(composer=FakeComposer(delay=1.0)), tmp_path, job.id, timeout_s=0.2
    )
    assert project.status is ProjectStatus.RENDER_FAILED
    assert job.error == "RENDER_TIMEOUT"


@pytest.mark.req("FR-08")
def test_run_unexpected_error_is_internal(
    db: Session, clock: FakeClock, user: User, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project, job = started(db, clock, user)

    def boom(**_: object) -> None:
        raise KeyError("x")

    monkeypatch.setattr("app.services.render.produce_video", boom)
    run_render(db, clock, adapters(), tmp_path, job.id)
    assert (project.status, job.error) == (ProjectStatus.RENDER_FAILED, "INTERNAL_ERROR")


@pytest.mark.req("FR-08")
def test_retry_after_failure_succeeds(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    project, job = started(db, clock, user)
    run_render(db, clock, adapters(speech=FakeSpeech(1)), tmp_path, job.id)
    second = start_render(db, clock, user, project)  # RENDER_FAILED → RENDERING
    db.commit()
    run_render(db, clock, adapters(), tmp_path, second.id)
    assert project.status is ProjectStatus.RENDERED
    assert project.render_error is None


@pytest.mark.req("FR-08")
def test_run_ignores_missing_or_finished_job(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    project, job = started(db, clock, user)
    run_render(db, clock, adapters(), tmp_path, 999)
    run_render(db, clock, adapters(), tmp_path, job.id)
    composer = FakeComposer()
    run_render(db, clock, adapters(composer=composer), tmp_path, job.id)  # ikinci kez: işlem yok
    assert composer.requests == []
    assert project.status is ProjectStatus.RENDERED


@pytest.mark.req("FR-08")
def test_run_when_project_no_longer_rendering(
    db: Session, clock: FakeClock, user: User, tmp_path: Path
) -> None:
    project, job = started(db, clock, user)
    project.status = ProjectStatus.RENDER_FAILED  # ör. yeniden başlatma kurtarması
    db.commit()
    composer = FakeComposer()
    run_render(db, clock, adapters(composer=composer), tmp_path, job.id)
    assert composer.requests == []
    assert (job.status, job.error) == (RenderJobStatus.FAILED, "INTERNAL_ERROR")
    assert notifications(db) == []


@pytest.mark.req("FR-08")
def test_output_checks_reject_broken_files(tmp_path: Path) -> None:
    """Süresi pozitif ama WAV olmayan ses / görüntü olmayan görsel geçersiz çıktıdır."""
    from app.services.render import _is_full_frame, _is_wav

    broken = tmp_path / "bozuk.bin"
    broken.write_bytes(b"\x00\x01garbage")
    assert _is_wav(broken) is False
    assert _is_full_frame(broken) is False
    assert _is_wav(tmp_path / "yok.wav") is False


# --- maliyet sınırı (FR-21, BR-19; T22.5) ---

_STRICT = CostPolicy(
    prices=UnitPrices(
        image=Decimal("1.00"),
        clip_second=Decimal("0"),
        speech_per_1k_chars=Decimal("0"),
        text_call=Decimal("0"),
    ),
    limit_usd=Decimal("0.50"),  # 3 sahnenin en ucuz planı bile 2,00 $
    trial=False,
)


@pytest.mark.req("FR-21", "BR-19")
def test_cost_limit_checked_before_quota_and_changes_nothing(
    db: Session, clock: FakeClock, user: User
) -> None:
    _fill_quota(db, user)
    project = make_project(db, user)
    with pytest.raises(AppError) as err:
        start_render(db, clock, user, project, _STRICT)
    assert err.value.code == "COST_LIMIT_EXCEEDED"  # FR-21(c): kota kontrolünden önce
    assert project.status is ProjectStatus.SCRIPT_READY
    assert db.scalars(select(Job)).all() == []


@pytest.mark.req("FR-21", "BR-03")
def test_cost_limit_does_not_use_quota(db: Session, clock: FakeClock, user: User) -> None:
    with pytest.raises(AppError):
        start_render(db, clock, user, make_project(db, user), _STRICT)
    assert get_quota(db, clock, user).used == 0


@pytest.mark.req("FR-21")
def test_state_checked_before_cost(db: Session, clock: FakeClock, user: User) -> None:
    with pytest.raises(AppError) as err:
        start_render(db, clock, user, make_project(db, user, ProjectStatus.DRAFT), _STRICT)
    assert err.value.code == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-21")
def test_job_records_estimate_and_clip_plan(db: Session, clock: FakeClock, user: User) -> None:
    policy = CostPolicy(
        prices=UnitPrices(
            image=Decimal("0.10"),
            clip_second=Decimal("0.05"),
            speech_per_1k_chars=Decimal("0"),
            text_call=Decimal("0"),
        ),
        limit_usd=Decimal("1.00"),
        trial=False,
    )
    job = start_render(db, clock, user, make_project(db, user), policy)
    # 3 sahne, 6 sn klip: 2 görsel 0,20 + klip 0,30 = 0,50
    assert (job.estimated_cost_usd, job.clip_seconds) == (Decimal("0.50"), 6)


@pytest.mark.req("FR-21")
def test_trial_mode_records_zero_cost(db: Session, clock: FakeClock, user: User) -> None:
    _, job = started(db, clock, user)
    assert (job.estimated_cost_usd, job.clip_seconds) == (Decimal("0.00"), 0)
