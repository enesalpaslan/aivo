"""İçerik serisi (SRS 6.4 Series; FR-16, Şekil 4).

`days`: haftanın sırasına dizilmiş gün kodları (BR-14); `time`: İstanbul saatiyle "SS:DD".
Sosyal hesap kaldırılabildiği için (FR-04d) hesap bağlantısı boş kalabilir; o durumda seri
aktifleştirilemez (T11.2). `pause_reason` yalnızca sistem duraklatmasında dolar.
"""

from datetime import datetime

from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import (
    ApprovalMode,
    Language,
    PauseReason,
    SeriesRunStatus,
    SeriesStatus,
    TopicStatus,
    VisualStyle,
    Voice,
)


class Series(Base):
    __tablename__ = "series"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    pillar: Mapped[str] = mapped_column(String(200))
    social_account_id: Mapped[int | None] = mapped_column(
        ForeignKey("social_accounts.id", ondelete="SET NULL"), index=True
    )
    days: Mapped[list[str]] = mapped_column(JSON)
    time: Mapped[str] = mapped_column(String(5))
    language: Mapped[Language] = mapped_column(Enum(Language, native_enum=False, length=8))
    voice: Mapped[Voice] = mapped_column(Enum(Voice, native_enum=False, length=16))
    visual_style: Mapped[VisualStyle] = mapped_column(
        Enum(VisualStyle, native_enum=False, length=16)
    )
    target_duration: Mapped[int]
    approval_mode: Mapped[ApprovalMode] = mapped_column(
        Enum(ApprovalMode, native_enum=False, length=20)
    )
    status: Mapped[SeriesStatus] = mapped_column(
        Enum(SeriesStatus, native_enum=False, length=10), index=True
    )
    pause_reason: Mapped[PauseReason | None] = mapped_column(
        Enum(PauseReason, native_enum=False, length=24)
    )
    # Son aktifleştirme anı; slot üretimi buradan başlar (BR-16, K-52)
    activated_at: Mapped[datetime | None]
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]


class SeriesTopic(Base):
    """Konu kuyruğu kaydı (SRS 6.4 SeriesTopic, 5.6). `position` QUEUED konuların sırasıdır."""

    __tablename__ = "series_topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    series_id: Mapped[int] = mapped_column(ForeignKey("series.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(String(500))
    position: Mapped[int]
    status: Mapped[TopicStatus] = mapped_column(
        Enum(TopicStatus, native_enum=False, length=12), index=True
    )
    published_at: Mapped[datetime | None]
    created_at: Mapped[datetime]
    # FR-24(b): fikirden eklendiyse; üretilen projeye taşınır (K-117)
    trend_idea_id: Mapped[int | None] = mapped_column(
        ForeignKey("trend_ideas.id", ondelete="SET NULL"), index=True, default=None
    )


class SeriesRun(Base):
    """Bir slot için seri çalıştırması (SRS 6.4 SeriesRun, FR-18). (seri, slot) başına tek."""

    __tablename__ = "series_runs"
    __table_args__ = (UniqueConstraint("series_id", "slot_at", name="uq_series_runs_slot"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    series_id: Mapped[int] = mapped_column(ForeignKey("series.id", ondelete="CASCADE"), index=True)
    slot_at: Mapped[datetime]
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("series_topics.id", ondelete="SET NULL")
    )
    status: Mapped[SeriesRunStatus] = mapped_column(
        Enum(SeriesRunStatus, native_enum=False, length=10), index=True
    )
    reason: Mapped[str | None] = mapped_column(String(40))
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("video_projects.id", ondelete="SET NULL"), index=True
    )
    post_id: Mapped[int | None] = mapped_column(
        ForeignKey("scheduled_posts.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime]
    finished_at: Mapped[datetime | None]
