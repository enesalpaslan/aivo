"""Trend raporu, kaynak videoları ve fikirleri (SRS v2.0 6.4; FR-23, FR-24; T24.1).

`step`: çalışan raporun adımı; `reason`: FAILED nedeni (TrendFailReason). `queries`: üretilen
arama ifadeleri. `TrendVideo.analysis`: FR-23(d) analizi (analiz edilemeyen video rapordan
çıkarılır, bu yüzden kayıtlı videoların analizi doludur). `TrendIdea.source_video_ids`:
kaynak `TrendVideo` kimlikleri; `use_count`: fikirden kaç video/seri konusu oluşturulduğu.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import TrendFailReason, TrendStatus, TrendStep


class TrendReport(Base):
    __tablename__ = "trend_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[TrendStatus] = mapped_column(
        Enum(TrendStatus, native_enum=False, length=16), index=True
    )
    step: Mapped[TrendStep | None] = mapped_column(
        Enum(TrendStep, native_enum=False, length=16), default=None
    )
    reason: Mapped[TrendFailReason | None] = mapped_column(
        Enum(TrendFailReason, native_enum=False, length=24), default=None
    )
    queries: Mapped[list[str]] = mapped_column(JSON, default=list)
    started_at: Mapped[datetime] = mapped_column(index=True)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)


class TrendVideo(Base):
    __tablename__ = "trend_videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("trend_reports.id", ondelete="CASCADE"), index=True
    )
    platform_video_id: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(200))
    channel: Mapped[str] = mapped_column(String(200))
    duration: Mapped[int]  # saniye
    views: Mapped[int]
    published_at: Mapped[datetime]
    thumbnail_url: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(500))
    analysis: Mapped[dict[str, Any] | None] = mapped_column(JSON, default=None)


class TrendIdea(Base):
    __tablename__ = "trend_ideas"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("trend_reports.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(100))
    hook: Mapped[str] = mapped_column(String(200))
    outline: Mapped[list[str]] = mapped_column(JSON)
    source_video_ids: Mapped[list[int]] = mapped_column(JSON)
    use_count: Mapped[int] = mapped_column(default=0)
