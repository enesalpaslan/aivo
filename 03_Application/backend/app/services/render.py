"""Video render (FR-08, BR-03; T6.2).

Başlatma (`start_render`, istek içinde): durum kontrolü → kota kontrolü (BR-03) →
`RenderJob` (QUEUED) + proje RENDERING → arka plan işi kuyruğa (aynı işlemde).

Yürütme (`run_render`, worker'da; v2.0 FR-20): sahne görselleri (en fazla 3 paralel) →
planda varsa açılış klibi (ilk sahnenin görselinin yerine) → seslendirme → FFmpeg ile
birleştirme; altyazı sahne anlatımı, son sahnede marka profilindeki kapanış çağrısı
(FR-08b–d). İlerleme yüzdesi ve adım adı her saniye `RenderJob`'a yazılır (FR-20(e));
gerçekleşen maliyet yalnızca başarıyla üretilen adımlardan hesaplanır (FR-21(d)). Başarıda proje
RENDERED + gerçek süre (FR-08e); herhangi bir hatada veya 10 dakikada bitmezse
RENDER_FAILED + neden (FR-08f). Her iki sonuçta bildirim oluşturulur (FR-13b).

Neden kodları (K-31): TTS_FAILED, VISUAL_FAILED, CLIP_FAILED (v2.0), COMPOSE_FAILED,
RENDER_TIMEOUT, INTERNAL_ERROR. Ayrıntı yalnızca loga yazılır.
"""

import logging
import shutil
import threading
import wave
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Any

from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import (
    RENDER_TIMEOUT_S,
    AdapterTimeout,
    ComposedVideo,
    ComposeRequest,
    ComposeScene,
    SpeechSynthesizer,
    VideoClipProvider,
    VideoComposer,
    VisualProvider,
)
from app.adapters.factory import AdapterFactory, AdapterNotAvailable
from app.adapters.guard import run_with_progress
from app.clock import Clock
from app.enums import NotificationType, ProjectStatus, RenderJobStatus, VisualStyle, Voice
from app.errors import AppError
from app.jobs.queue import enqueue
from app.jobs.worker import JobSystem
from app.models.brand_profile import BrandProfile
from app.models.project import VideoProject
from app.models.render_job import RenderJob
from app.models.user import User
from app.pricing import RenderPlanUsage, estimate_usd
from app.rules.project_states import ProjectEvent, next_status
from app.services.cost import TEXT_CALLS_PER_VIDEO, TRIAL_POLICY, CostPolicy, choose_plan
from app.services.notifications import notify
from app.services.quota import ensure_quota

RENDER_JOB_KIND = "render"
INTERRUPTED = "INTERRUPTED"  # NFR-06c: yeniden başlatmada yarıda kalan render
# Render sonuçlanınca çağrılır: (session, clock, project, reason) — ör. seri üretim hattı (T12.3)
RenderHook = Callable[[Session, Clock, VideoProject, str | None], None]
FRAME_SIZE = (1080, 1920)
MAX_PARALLEL_VISUALS = 3  # FR-20 / T22.6: servis kotasını zorlamamak için
PROGRESS_TICK_S = 1.0

log = logging.getLogger("aivo.render")


class RenderFailure(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class RenderStep(StrEnum):
    """FR-20(e) adım adları: sahne görselleri, açılış klibi, seslendirme, birleştirme."""

    VISUALS = "VISUALS"
    CLIP = "CLIP"
    SPEECH = "SPEECH"
    COMPOSE = "COMPOSE"


# İlerleme ağırlıkları (birim başına): adımların yaklaşık süre payı.
_W_IMAGE, _W_CLIP, _W_SPEECH, _W_COMPOSE = 4, 10, 1, 4


class RenderTracker:
    """Render ilerlemesi ve tamamlanan işler (iş parçacıkları arasında paylaşılır)."""

    def __init__(self, *, images: int, clip: bool, scenes: int) -> None:
        self._lock = threading.Lock()
        self._total = images * _W_IMAGE + (_W_CLIP if clip else 0) + scenes * _W_SPEECH
        self._total += _W_COMPOSE
        self._done = 0
        self.step = RenderStep.VISUALS
        self.images = self.clip_seconds = self.speech_chars = 0
        self._finished = False

    @property
    def progress(self) -> int:
        if self._finished:
            return 100
        return min(99, self._done * 100 // self._total)

    def begin(self, step: RenderStep) -> None:
        self.step = step

    def image_done(self) -> None:
        with self._lock:
            self.images += 1
            self._done += _W_IMAGE

    def clip_done(self, seconds: int) -> None:
        with self._lock:
            self.clip_seconds += seconds
            self._done += _W_CLIP

    def speech_done(self, chars: int) -> None:
        with self._lock:
            self.speech_chars += chars
            self._done += _W_SPEECH

    def finish(self) -> None:
        self._finished = True

    def usage(self, *, text_calls: int = TEXT_CALLS_PER_VIDEO) -> RenderPlanUsage:
        return RenderPlanUsage(
            images=self.images,
            clip_seconds=self.clip_seconds,
            speech_chars=self.speech_chars,
            text_calls=text_calls,
        )


@dataclass(frozen=True)
class RenderAdapters:
    speech: SpeechSynthesizer
    visual: VisualProvider
    composer: VideoComposer
    clip: VideoClipProvider | None = None  # DENEME modunda yok; plan klipsizdir (K-100)

    @classmethod
    def from_factory(cls, factory: AdapterFactory) -> "RenderAdapters":
        try:
            clip: VideoClipProvider | None = factory.video_clip_provider()
        except AdapterNotAvailable:
            clip = None
        return cls(
            factory.speech_synthesizer(), factory.visual_provider(), factory.video_composer(), clip
        )


@dataclass(frozen=True)
class RenderPlan:
    scenes: tuple[tuple[str, str], ...]  # (anlatım, görsel tanımı), sahne sırasıyla
    voice: Voice
    style: VisualStyle
    cta: str | None
    work_dir: Path
    output_path: Path
    clip_seconds: int = 0  # FR-21(b): 0 = klipsiz plan


# --- başlatma ---


def start_render(
    session: Session,
    clock: Clock,
    user: User,
    project: VideoProject,
    cost: CostPolicy | None = None,
) -> RenderJob:
    """FR-08a, FR-21. Sıra: durum (PROJECT_STATE_INVALID) → maliyet sınırı
    (COST_LIMIT_EXCEEDED, kota kullanılmaz) → kota (QUOTA_EXCEEDED). `cost` verilmezse
    DENEME politikası (maliyet 0)."""
    new_status = next_status(project.status, ProjectEvent.RENDER_STARTED)
    plan = choose_plan([scene.narration for scene in project.scenes], cost or TRIAL_POLICY)
    ensure_quota(session, clock, user)
    now = clock.now()
    job = RenderJob(
        project_id=project.id,
        status=RenderJobStatus.QUEUED,
        started_at=now,
        estimated_cost_usd=plan.estimate_usd,
        clip_seconds=plan.clip_seconds,
    )
    session.add(job)
    project.status = new_status
    project.video_path = None
    project.video_duration = None
    project.updated_at = now
    session.flush()
    enqueue(session, clock, RENDER_JOB_KIND, {"render_job_id": job.id})
    return job


# --- yürütme ---


def _is_wav(path: Path) -> bool:
    try:
        with wave.open(str(path), "rb") as wav:
            return wav.getnframes() > 0
    except (OSError, EOFError, wave.Error):
        return False


def _is_full_frame(path: Path) -> bool:
    try:
        with Image.open(path) as image:
            return image.size == FRAME_SIZE
    except OSError:
        return False


def _visual(plan: RenderPlan, adapters: RenderAdapters, i: int, description: str) -> Path:
    try:
        image = adapters.visual.get_visual(
            description=description, style=plan.style, output_path=plan.work_dir / f"sahne_{i}.png"
        )
    except Exception as exc:
        raise RenderFailure("VISUAL_FAILED") from exc
    if not _is_full_frame(image):
        raise RenderFailure("VISUAL_FAILED")
    return image


def _visuals(plan: RenderPlan, adapters: RenderAdapters, tracker: RenderTracker) -> dict[int, Path]:
    """FR-20(a): sahne görselleri, en fazla 3 paralel; klip varsa ilk sahne atlanır."""
    first = 2 if plan.clip_seconds else 1
    wanted = [(i, desc) for i, (_, desc) in enumerate(plan.scenes, start=1) if i >= first]

    def one(item: tuple[int, str]) -> tuple[int, Path]:
        image = _visual(plan, adapters, *item)
        tracker.image_done()
        return item[0], image

    with ThreadPoolExecutor(MAX_PARALLEL_VISUALS, thread_name_prefix="visual") as pool:
        return dict(pool.map(one, wanted))


def _opening_clip(plan: RenderPlan, adapters: RenderAdapters, tracker: RenderTracker) -> Path:
    """FR-20(b)(f): klip üretilemezse render başarısız olur; klipsiz devam edilmez."""
    tracker.begin(RenderStep.CLIP)
    if adapters.clip is None:
        raise RenderFailure("CLIP_FAILED")
    try:
        clip = adapters.clip.generate_clip(
            description=plan.scenes[0][1],
            style=plan.style,
            duration_s=plan.clip_seconds,
            output_path=plan.work_dir / "acilis.mp4",
        )
    except Exception as exc:
        raise RenderFailure("CLIP_FAILED") from exc
    if not clip.is_file() or clip.stat().st_size == 0:
        raise RenderFailure("CLIP_FAILED")
    tracker.clip_done(plan.clip_seconds)
    return clip


def _speech(plan: RenderPlan, adapters: RenderAdapters, i: int, narration: str) -> Path:
    try:
        speech = adapters.speech.synthesize(
            text=narration, voice=plan.voice, output_path=plan.work_dir / f"sahne_{i}.wav"
        )
    except Exception as exc:
        raise RenderFailure("TTS_FAILED") from exc
    if speech.duration_s <= 0 or not _is_wav(speech.path):
        raise RenderFailure("TTS_FAILED")
    return speech.path


def produce_video(
    plan: RenderPlan, adapters: RenderAdapters, tracker: RenderTracker | None = None
) -> ComposedVideo:
    """Veritabanına dokunmaz; zaman aşımı için ayrı iş parçacığında çalışır."""
    if tracker is None:
        tracker = new_tracker(plan)
    images = _visuals(plan, adapters, tracker)
    clip = _opening_clip(plan, adapters, tracker) if plan.clip_seconds else None
    tracker.begin(RenderStep.SPEECH)
    scenes = []
    for i, (narration, _) in enumerate(plan.scenes, start=1):
        audio = _speech(plan, adapters, i, narration)
        tracker.speech_done(len(narration))
        image = clip if i == 1 and clip is not None else images[i]
        scenes.append(ComposeScene(image_path=image, audio_path=audio, subtitle=narration))
    tracker.begin(RenderStep.COMPOSE)
    try:
        video = adapters.composer.compose(
            ComposeRequest(
                scenes=tuple(scenes), output_path=plan.output_path, cta=plan.cta, opening_clip=clip
            )
        )
    except AdapterTimeout as exc:
        raise RenderFailure("RENDER_TIMEOUT") from exc
    except Exception as exc:
        raise RenderFailure("COMPOSE_FAILED") from exc
    tracker.finish()
    return video


def new_tracker(plan: RenderPlan) -> RenderTracker:
    clip = plan.clip_seconds > 0
    return RenderTracker(
        images=len(plan.scenes) - (1 if clip else 0), clip=clip, scenes=len(plan.scenes)
    )


def _plan(session: Session, project: VideoProject, job: RenderJob, media_dir: Path) -> RenderPlan:
    profile = session.scalar(select(BrandProfile).where(BrandProfile.user_id == project.user_id))
    return RenderPlan(
        scenes=tuple((s.narration, s.visual_description) for s in project.scenes),
        voice=project.voice,
        style=project.visual_style,
        cta=profile.cta if profile is not None else None,
        work_dir=media_dir / "tmp" / f"render_{job.id}",
        output_path=media_dir / "videos" / f"project_{project.id}" / f"render_{job.id}.mp4",
        clip_seconds=job.clip_seconds or 0,
    )


def run_render(
    session: Session,
    clock: Clock,
    adapters: RenderAdapters,
    media_dir: Path,
    render_job_id: int,
    *,
    timeout_s: float = RENDER_TIMEOUT_S,
    hooks: Sequence[RenderHook] = (),
    cost: CostPolicy = TRIAL_POLICY,
) -> None:
    """Arka plan işi (FR-08b–f, FR-20). Hatayı kendisi kaydeder; işçiye istisna sızdırmaz."""
    job = session.get(RenderJob, render_job_id)
    if job is None or job.status != RenderJobStatus.QUEUED:
        return
    project = session.get_one(VideoProject, job.project_id)
    if project.status != ProjectStatus.RENDERING:  # proje başka yoldan sonuçlanmış
        job.status, job.error, job.finished_at = (
            RenderJobStatus.FAILED,
            "INTERNAL_ERROR",
            clock.now(),
        )
        return
    job.status = RenderJobStatus.RUNNING
    job.progress, job.step = 0, RenderStep.VISUALS
    session.commit()  # durum takibi için RUNNING hemen görünür olsun

    plan = _plan(session, project, job, media_dir)
    tracker = new_tracker(plan)

    def save_progress() -> None:  # FR-20(e): istek iş parçacığında, ana oturumla
        if (job.progress, job.step) != (tracker.progress, tracker.step):
            job.progress, job.step = tracker.progress, tracker.step
            session.commit()

    reason: str | None = None
    video: ComposedVideo | None = None
    try:
        video = run_with_progress(
            produce_video,
            timeout_s,
            save_progress,
            PROGRESS_TICK_S,
            plan=plan,
            adapters=adapters,
            tracker=tracker,
        )
    except AdapterTimeout:
        reason = "RENDER_TIMEOUT"
    except RenderFailure as failure:
        reason = failure.reason
        log.warning("Render #%d başarısız: %s (%r)", job.id, reason, failure.__cause__)
    except Exception:
        reason = "INTERNAL_ERROR"
        log.exception("Render #%d beklenmeyen hata", job.id)
    finally:
        shutil.rmtree(plan.work_dir, ignore_errors=True)
    if video is not None:
        project.video_path = video.path.relative_to(media_dir).as_posix()
        project.video_duration = round(video.duration_s, 1)
    job.progress, job.step = tracker.progress, tracker.step
    actual = Decimal("0.00") if cost.trial else estimate_usd(tracker.usage(), cost.prices)
    _finish(session, clock, job, project, reason=reason, actual_usd=actual)
    for hook in hooks:
        hook(session, clock, project, reason)


def _finish(
    session: Session,
    clock: Clock,
    job: RenderJob,
    project: VideoProject,
    *,
    reason: str | None,
    actual_usd: Decimal | None = None,
) -> None:
    now = clock.now()
    job.finished_at = now
    job.status = RenderJobStatus.FAILED if reason else RenderJobStatus.SUCCEEDED
    # FR-21(d): gerçekleşen = başarıyla üretilen adımlar. Yarıda kesilen (INTERRUPTED) işte
    # ölçüm kaybolduğu için tahmin yazılır (üst sınır; K-103).
    job.actual_cost_usd = actual_usd if actual_usd is not None else job.estimated_cost_usd
    job.error = reason
    event = ProjectEvent.RENDER_FAILED if reason else ProjectEvent.RENDER_SUCCEEDED
    project.status = next_status(project.status, event)
    project.updated_at = now
    kind = NotificationType.RENDER_FAILED if reason else NotificationType.RENDER_SUCCEEDED
    notify(session, clock, user_id=project.user_id, type=kind, related_id=project.id)


# --- yeniden başlatma kurtarması (NFR-06c; T16.1) ---


def recover_rendering(
    session: Session, clock: Clock, now: datetime, hooks: Sequence[RenderHook] = ()
) -> list[int]:
    """RENDERING projeler RENDER_FAILED (`INTERRUPTED`) + RENDER_FAILED bildirimi; açık
    (QUEUED/RUNNING) render işi FAILED olur, böylece kotadan düşülmez (BR-03)."""
    projects = session.scalars(
        select(VideoProject)
        .where(VideoProject.status == ProjectStatus.RENDERING)
        .order_by(VideoProject.id)
    ).all()
    for project in projects:
        job = session.scalar(
            select(RenderJob)
            .where(
                RenderJob.project_id == project.id,
                RenderJob.status.in_((RenderJobStatus.QUEUED, RenderJobStatus.RUNNING)),
            )
            .order_by(RenderJob.id.desc())
        )
        if job is not None:
            _finish(session, clock, job, project, reason=INTERRUPTED)
        else:
            project.status = next_status(project.status, ProjectEvent.RENDER_FAILED)
            project.updated_at = now
            notify(
                session,
                clock,
                user_id=project.user_id,
                type=NotificationType.RENDER_FAILED,
                related_id=project.id,
            )
        for hook in hooks:
            hook(session, clock, project, INTERRUPTED)
    session.flush()
    return [p.id for p in projects]


def register_render(
    jobs: JobSystem,
    factory: AdapterFactory,
    media_dir: Path,
    hooks: Sequence[RenderHook] = (),
) -> None:
    def handle(session: Session, payload: dict[str, Any]) -> None:
        adapters = RenderAdapters.from_factory(factory)
        run_render(
            session,
            factory.clock,
            adapters,
            media_dir,
            int(payload["render_job_id"]),
            hooks=hooks,
            cost=CostPolicy.from_settings(factory.settings),
        )

    def recover(session: Session, now: datetime) -> None:
        recover_rendering(session, factory.clock, now, hooks)

    jobs.register(RENDER_JOB_KIND, handle)
    jobs.add_recovery_hook("render_interrupted", recover)


def video_file(project: VideoProject, media_dir: Path) -> Path:
    """GET /api/projects/{id}/video: RENDERED değilse VIDEO_NOT_RENDERED (409); kayıtlı
    dosya diskte yoksa veya media klasörünün dışını gösteriyorsa NOT_FOUND (404)."""
    if project.status != ProjectStatus.RENDERED or not project.video_path:
        raise AppError("VIDEO_NOT_RENDERED")
    root = media_dir.resolve()
    path = (root / project.video_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise AppError("NOT_FOUND")
    return path
