"""Seri üretim hattı (FR-18c, d; T12.3).

İki adımdır, çünkü render arka plan işidir:
1. `series_production` işi: konu → proje (seri ayarları) → senaryo (FR-06) → render başlat (FR-08,
   kota sayılır).
2. Render sonuçlanınca (render kancası): açıklama (başarısız/geçersizse hashtag'siz senaryo
   başlığı) → slot zamanı için yayın (MANUAL_APPROVAL → PENDING_APPROVAL, AUTO_PUBLISH →
   SCHEDULED; C4–C7).
Herhangi bir adım başarısız → çalıştırma SKIPPED + neden, konu kuyruğun başına,
SERIES_RUN_SKIPPED; seri ACTIVE kalır. Seri bu arada durdurulduysa çalıştırma bildirimsiz
SKIPPED olur (K-53).
"""

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.factory import AdapterFactory
from app.clock import Clock
from app.config import PlatformProfile
from app.enums import (
    ApprovalMode,
    NotificationType,
    Platform,
    PostStatus,
    SeriesRunStatus,
    SeriesStatus,
    TopicStatus,
    UserStatus,
)
from app.errors import AppError
from app.jobs.worker import JobSystem
from app.models.brand_profile import BrandProfile
from app.models.project import VideoProject
from app.models.series import Series, SeriesRun, SeriesTopic
from app.models.social_account import SocialAccount
from app.models.user import User
from app.services import topics
from app.services.captions import generate_captions
from app.services.cost import CostPolicy
from app.services.notifications import notify
from app.services.posts import CaptionInput, PostRequest, schedule_post
from app.services.projects import create_project
from app.services.render import start_render
from app.services.scripts import generate_script

log = logging.getLogger("aivo.series")

PRODUCTION_JOB_KIND = "series_production"
INTERRUPTED = "INTERRUPTED"
INTERNAL_ERROR = "INTERNAL_ERROR"
STOPPED_REASON = "SERIES_STATE_INVALID"


def skip_run(
    session: Session, clock: Clock, run: SeriesRun, reason: str, *, notify_user: bool = True
) -> None:
    """FR-18d: SKIPPED + neden; konu 5.6'ya göre kuyruğun başına; bildirim; seri ACTIVE kalır."""
    run.status = SeriesRunStatus.SKIPPED
    run.reason = reason
    run.finished_at = clock.now()
    topic = session.get(SeriesTopic, run.topic_id) if run.topic_id else None
    if topic is not None and topic.status is TopicStatus.IN_PROGRESS:
        topics.requeue_front(session, topic)
    if notify_user:
        series = session.get_one(Series, run.series_id)
        notify(
            session,
            clock,
            user_id=series.user_id,
            type=NotificationType.SERIES_RUN_SKIPPED,
            related_id=series.id,
        )
    session.flush()
    log.info("Seri çalıştırması atlandı", extra={"run_id": run.id, "reason": reason})


class SeriesProduction:
    def __init__(self, factory: AdapterFactory, profiles: dict[Platform, PlatformProfile]) -> None:
        self.factory = factory
        self.profiles = profiles
        self.clock = factory.clock

    # --- ortak ---

    def _context(
        self, session: Session, run: SeriesRun
    ) -> tuple[Series, User, BrandProfile] | None:
        """Çalıştırma hâlâ sürüyorsa bağlam; seri durdurulduysa çalıştırmayı kapatıp None."""
        series = session.get_one(Series, run.series_id)
        if series.status is SeriesStatus.STOPPED:
            skip_run(session, self.clock, run, STOPPED_REASON, notify_user=False)
            return None
        user = session.get_one(User, series.user_id)
        if user.status is UserStatus.SUSPENDED:  # FR-14b: askıdaki hesapta üretim bitmez
            raise AppError("ACCOUNT_SUSPENDED")
        profile = session.scalar(select(BrandProfile).where(BrandProfile.user_id == user.id))
        if profile is None:
            raise AppError("BRAND_PROFILE_REQUIRED")
        return series, user, profile

    # --- 1. adım: proje → senaryo → render ---

    def produce(self, session: Session, run_id: int) -> None:
        run = session.get(SeriesRun, run_id)
        if run is None or run.status is not SeriesRunStatus.RUNNING or run.project_id:
            return  # kurtarmada kapatıldı / zaten ilerledi
        try:
            context = self._context(session, run)
            if context is None:
                return
            self._start(session, run, *context)
        except AppError as err:
            skip_run(session, self.clock, run, err.code)
        except Exception:  # D-006: çalıştırma RUNNING'de takılı kalmasın
            log.exception("Seri üretiminde beklenmeyen hata", extra={"run_id": run.id})
            skip_run(session, self.clock, run, INTERNAL_ERROR)

    def _start(
        self, session: Session, run: SeriesRun, series: Series, user: User, profile: BrandProfile
    ) -> None:
        topic = session.get(SeriesTopic, run.topic_id) if run.topic_id else None
        account = (
            session.get(SocialAccount, series.social_account_id)
            if series.social_account_id
            else None
        )
        if topic is None:
            raise AppError("QUEUE_EMPTY")
        if account is None:
            raise AppError("ACCOUNT_NOT_AVAILABLE")
        data: dict[str, Any] = {
            "topic": topic.text,
            "target_platforms": [account.platform.value],
            "language": series.language.value,
            "voice": series.voice.value,
            "visual_style": series.visual_style.value,
            "target_duration": series.target_duration,
        }
        project = create_project(session, self.clock, user, data, self.profiles)
        project.trend_idea_id = topic.trend_idea_id  # FR-24(b): fikir bağlamı senaryoya
        run.project_id = project.id
        session.flush()
        generate_script(session, self.clock, project, profile, self.factory.script_generator(user))
        start_render(
            session, self.clock, user, project, CostPolicy.from_settings(self.factory.settings)
        )

    # --- 2. adım: render sonucu → açıklama → yayın ---

    def after_render(
        self, session: Session, clock: Clock, project: VideoProject, reason: str | None
    ) -> None:
        run = session.scalar(
            select(SeriesRun).where(
                SeriesRun.project_id == project.id, SeriesRun.status == SeriesRunStatus.RUNNING
            )
        )
        if run is None:
            return  # elle başlatılan render veya kapatılmış çalıştırma
        if reason is not None:
            skip_run(session, self.clock, run, reason)
            return
        try:
            context = self._context(session, run)
            if context is None:
                return
            self._publish(session, run, project, *context)
        except AppError as err:
            skip_run(session, self.clock, run, err.code)
        except Exception:  # D-006
            log.exception("Seri yayınında beklenmeyen hata", extra={"run_id": run.id})
            skip_run(session, self.clock, run, INTERNAL_ERROR)

    def _caption(
        self, session: Session, project: VideoProject, user: User, profile: BrandProfile
    ) -> CaptionInput | None:
        """FR-18c: AI açıklaması kaydedilir (None = kayıtlıyı kullan); olmazsa senaryo başlığı."""
        try:
            generate_captions(
                session, project, profile, self.factory.caption_generator(user), self.profiles
            )
        except AppError as err:
            log.info(
                "Seri açıklaması üretilemedi", extra={"project_id": project.id, "code": err.code}
            )
            return CaptionInput(text=project.script_title or "")
        return None

    def _publish(
        self,
        session: Session,
        run: SeriesRun,
        project: VideoProject,
        series: Series,
        user: User,
        profile: BrandProfile,
    ) -> None:
        if series.social_account_id is None:
            raise AppError("ACCOUNT_NOT_AVAILABLE")
        caption = self._caption(session, project, user, profile)
        status = (
            PostStatus.PENDING_APPROVAL
            if series.approval_mode is ApprovalMode.MANUAL_APPROVAL
            else PostStatus.SCHEDULED
        )
        post = schedule_post(
            session,
            self.clock,
            user,
            self.profiles,
            list(profile.banned_words),
            PostRequest(project.id, series.social_account_id, run.slot_at, caption),
            initial_status=status,
        )
        run.post_id = post.id
        if status is PostStatus.PENDING_APPROVAL:  # FR-13b, FR-19
            notify(
                session,
                self.clock,
                user_id=user.id,
                type=NotificationType.APPROVAL_REQUIRED,
                related_id=post.id,
            )
        run.status = SeriesRunStatus.COMPLETED
        run.finished_at = self.clock.now()
        session.flush()

    # --- kurtarma (NFR-06c) ---

    def recover(self, session: Session) -> int:
        """Yeniden başlatmada RUNNING çalıştırmalar SKIPPED (INTERRUPTED) olur."""
        runs = session.scalars(
            select(SeriesRun).where(SeriesRun.status == SeriesRunStatus.RUNNING)
        ).all()
        for run in runs:
            skip_run(session, self.clock, run, INTERRUPTED)
        return len(runs)

    def register(self, jobs: JobSystem) -> None:
        def handle(session: Session, payload: dict[str, Any]) -> None:
            self.produce(session, int(payload["run_id"]))

        def recover(session: Session, now: object) -> None:
            self.recover(session)

        jobs.register(PRODUCTION_JOB_KIND, handle)
        jobs.add_recovery_hook("series_runs_interrupted", recover)
