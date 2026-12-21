"""Render işi (SRS 6.4: id, project_id, status, started_at, finished_at, error).

Her render başlatma bir kayıttır (SRS 1.4); `started_at` başlatma (kayıt) anıdır ve
BR-03 kotası bu alana göre sayılır. v2.0: tahmini ve gerçekleşen maliyet (ABD doları) ile
planın klip süresi (FR-21(d), T22.5).
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import RenderJobStatus


class RenderJob(Base):
    __tablename__ = "render_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[RenderJobStatus] = mapped_column(
        Enum(RenderJobStatus, native_enum=False, length=16), default=RenderJobStatus.QUEUED
    )
    started_at: Mapped[datetime] = mapped_column(index=True)
    finished_at: Mapped[datetime | None]
    error: Mapped[str | None] = mapped_column(String(500))
    estimated_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    actual_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    clip_seconds: Mapped[int | None]
    # FR-20(e): ilerleme yüzdesi (0–100) ve o anki adım (services/render.RenderStep)
    progress: Mapped[int | None]
    step: Mapped[str | None] = mapped_column(String(16))
