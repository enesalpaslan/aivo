"""Video projesi ve sahneleri (SRS 6.4: VideoProject, Scene).

`script_title`: senaryonun başlığı (FR-06b); senaryo yokken boştur.
`series_run_id`: seri çalıştırmasından üretilen projelerde dolar (FR-18); seri tabloları
eklendiğinde yabancı anahtar bağlanır.
"""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.enums import Language, Platform, ProjectStatus, VisualStyle, Voice

if TYPE_CHECKING:
    from app.models.caption import Caption
    from app.models.render_job import RenderJob


class VideoProject(Base):
    __tablename__ = "video_projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    series_run_id: Mapped[int | None]
    # FR-24(a): fikirden oluşturulduysa; senaryo istemine fikir bağlamı eklenir (K-117)
    trend_idea_id: Mapped[int | None] = mapped_column(
        ForeignKey("trend_ideas.id", ondelete="SET NULL"), index=True, default=None
    )
    topic: Mapped[str] = mapped_column(String(500))
    target_platforms: Mapped[list[Platform]] = mapped_column(JSON)
    language: Mapped[Language] = mapped_column(Enum(Language, native_enum=False, length=8))
    voice: Mapped[Voice] = mapped_column(Enum(Voice, native_enum=False, length=16))
    visual_style: Mapped[VisualStyle] = mapped_column(
        Enum(VisualStyle, native_enum=False, length=16)
    )
    target_duration: Mapped[int]
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, native_enum=False, length=16), index=True
    )
    script_title: Mapped[str | None] = mapped_column(String(100))
    video_path: Mapped[str | None] = mapped_column(String(500))
    video_duration: Mapped[float | None]
    created_at: Mapped[datetime] = mapped_column(index=True)
    updated_at: Mapped[datetime]

    scenes: Mapped[list["Scene"]] = relationship(
        back_populates="project",
        order_by="Scene.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    captions: Mapped[list["Caption"]] = relationship(
        order_by="Caption.platform", cascade="all, delete-orphan", passive_deletes=True
    )
    render_jobs: Mapped[list["RenderJob"]] = relationship(
        order_by="RenderJob.id", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def render_error(self) -> str | None:
        """FR-08f: RENDER_FAILED projede son render işinin hata nedeni."""
        if self.status != ProjectStatus.RENDER_FAILED or not self.render_jobs:
            return None
        return self.render_jobs[-1].error

    @property
    def render_progress(self) -> int | None:
        """FR-20(e): RENDERING projede son render işinin ilerlemesi (0–100)."""
        if self.status != ProjectStatus.RENDERING or not self.render_jobs:
            return None
        return self.render_jobs[-1].progress or 0

    @property
    def render_cost_usd(self) -> Decimal | None:
        """FR-21(d): hazır videoda son (başarılı) render işinin gerçekleşen maliyeti."""
        if self.status != ProjectStatus.RENDERED or not self.render_jobs:
            return None
        return self.render_jobs[-1].actual_cost_usd

    @property
    def render_step(self) -> str | None:
        """FR-20(e): RENDERING projede o anki adım (VISUALS, CLIP, SPEECH, COMPOSE)."""
        if self.status != ProjectStatus.RENDERING or not self.render_jobs:
            return None
        step = self.render_jobs[-1].step
        return str(step) if step else None


class Scene(Base):
    __tablename__ = "scenes"
    __table_args__ = (UniqueConstraint("project_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int]  # SRS 6.4 "order" (1'den başlar)
    narration: Mapped[str] = mapped_column(String(300))
    visual_description: Mapped[str] = mapped_column(String(200))

    project: Mapped[VideoProject] = relationship(back_populates="scenes")
