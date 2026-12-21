"""Video render (FR-08, BR-03; T6.2).

Başlatma (`start_render`, istek içinde): durum kontrolü → kota kontrolü (BR-03) →
`RenderJob` (QUEUED) + proje RENDERING → arka plan işi kuyruğa (aynı işlemde).

Yürütme (`run_render`, worker'da): her sahne için TTS (projenin sesi) ve görsel
(projenin stili) üretilir, FFmpeg ile sahne sırasıyla birleştirilir; altyazı sahne
anlatımı, son sahnede marka profilindeki kapanış çağrısı (FR-08b–d). Başarıda proje
RENDERED + gerçek süre (FR-08e); herhangi bir hatada veya 10 dakikada bitmezse
RENDER_FAILED + neden (FR-08f). Her iki sonuçta bildirim oluşturulur (FR-13b).

Neden kodları (K-31): TTS_FAILED, VISUAL_FAILED, COMPOSE_FAILED, RENDER_TIMEOUT,
INTERNAL_ERROR. Ayrıntı yalnızca loga yazılır.
"""

import logging
import shutil
import wave
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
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
    VideoComposer,
    VisualProvider,
)
from app.adapters.factory import AdapterFactory
from app.adapters.guard import run_with_timeout
from app.clock import Clock
from app.enums import NotificationType, ProjectStatus, RenderJobStatus, VisualStyle, Voice
from app.errors import AppError
from app.jobs.queue import enqueue
from app.jobs.worker import JobSystem
from app.models.brand_profile import BrandProfile
from app.models.project import VideoProject
from app.models.render_job import RenderJob
from app.models.user import User
from app.rules.project_states import ProjectEvent, next_status
from app.services.cost import TRIAL_POLICY, CostPolicy, choose_plan
from app.services.notifications import notify
from app.services.quota import ensure_quota

RENDER_JOB_KIND = "render"
INTERRUPTED = "INTERRUPTED"  # NFR-06c: yeniden başlatmada yarıda kalan render
# Render sonuçlanınca çağrılır: (session, clock, project, reason) — ör. seri üretim hattı (T12.3)
RenderHook = Callable[[Session, Clock, VideoProject, str | None], None]
FRAME_SIZE = (1080, 1920)

log = logging.getLogger("aivo.render")


class RenderFailure(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class RenderAdapters:
    speech: SpeechSynthesizer
    visual: VisualProvider
    composer: VideoComposer

    @classmethod
    def from_factory(cls, factory: AdapterFactory) -> "RenderAdapters":
        return cls(
            factory.speech_synthesizer(), factory.visual_provider(), factory.video_composer()
        )


@dataclass(frozen=True)
class RenderPlan:
    scenes: tuple[tuple[str, str], ...]  # (anlatım, görsel tanımı), sahne sırasıyla
    voice: Voice
    style: VisualStyle
    cta: str | None
    work_dir: Path
    output_path: Path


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


def _scene_assets(
    plan: RenderPlan, adapters: RenderAdapters, i: int, narration: str, description: str
) -> ComposeScene:
    try:
        speech = adapters.speech.synthesize(
            text=narration, voice=plan.voice, output_path=plan.work_dir / f"sahne_{i}.wav"
        )
    except Exception as exc:
        raise RenderFailure("TTS_FAILED") from exc
    if speech.duration_s <= 0 or not _is_wav(speech.path):
        raise RenderFailure("TTS_FAILED")
    try:
        image = adapters.visual.get_visual(
            description=description, style=plan.style, output_path=plan.work_dir / f"sahne_{i}.png"
        )
    except Exception as exc:
        raise RenderFailure("VISUAL_FAILED") from exc
    if not _is_full_frame(image):
        raise RenderFailure("VISUAL_FAILED")
    return ComposeScene(image_path=image, audio_path=speech.path, subtitle=narration)


def produce_video(plan: RenderPlan, adapters: RenderAdapters) -> ComposedVideo:
    """Veritabanına dokunmaz; zaman aşımı için ayrı iş parçacığında çalışır."""
    scenes = tuple(
        _scene_assets(plan, adapters, i, narration, description)
        for i, (narration, description) in enumerate(plan.scenes, start=1)
    )
    try:
        return adapters.composer.compose(
            ComposeRequest(scenes=scenes, output_path=plan.output_path, cta=plan.cta)
        )
    except AdapterTimeout as exc:
        raise RenderFailure("RENDER_TIMEOUT") from exc
    except Exception as exc:
        raise RenderFailure("COMPOSE_FAILED") from exc


def _plan(session: Session, project: VideoProject, job: RenderJob, media_dir: Path) -> RenderPlan:
    profile = session.scalar(select(BrandProfile).where(BrandProfile.user_id == project.user_id))
    return RenderPlan(
        scenes=tuple((s.narration, s.visual_description) for s in project.scenes),
        voice=project.voice,
        style=project.visual_style,
        cta=profile.cta if profile is not None else None,
        work_dir=media_dir / "tmp" / f"render_{job.id}",
        output_path=media_dir / "videos" / f"project_{project.id}" / f"render_{job.id}.mp4",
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
) -> None:
    """Arka plan işi (FR-08b–f). Hatayı kendisi kaydeder; işçiye istisna sızdırmaz."""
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
    session.commit()  # durum takibi için RUNNING hemen görünür olsun

    plan = _plan(session, project, job, media_dir)
    reason: str | None = None
    video: ComposedVideo | None = None
    try:
        video = run_with_timeout(produce_video, timeout_s, plan=plan, adapters=adapters)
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
    _finish(session, clock, job, project, reason=reason)
    for hook in hooks:
        hook(session, clock, project, reason)


def _finish(
    session: Session,
    clock: Clock,
    job: RenderJob,
    project: VideoProject,
    *,
    reason: str | None,
) -> None:
    now = clock.now()
    job.finished_at = now
    job.status = RenderJobStatus.FAILED if reason else RenderJobStatus.SUCCEEDED
    # FR-21(d), VARSAYIM K-100: adım bazında ölçüm T22.6'da; şimdilik gerçekleşen = tahmin
    job.actual_cost_usd = job.estimated_cost_usd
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
