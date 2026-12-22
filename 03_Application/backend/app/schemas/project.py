"""Proje istek/yanıt şemaları. Girdi alanları serviste (BR-01/02/18) denetlenir ki
tüm hatalı alanlar tek yanıtta dönsün; tür zorlaması yapılmaz (\"30\" ≠ 30)."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class ProjectIn(BaseModel):
    topic: Any = None
    target_platforms: Any = None
    language: Any = None
    voice: Any = None
    visual_style: Any = None
    target_duration: Any = None


class IdeaProjectIn(BaseModel):
    """FR-24(a): konu fikirden gelir; diğer alanlar FR-05 gibi kullanıcıdan."""

    target_platforms: Any = None
    language: Any = None
    voice: Any = None
    visual_style: Any = None
    target_duration: Any = None


class ManualScriptIn(BaseModel):
    title: Any = None
    text: Any = None


class EditScriptIn(BaseModel):
    title: Any = None
    scenes: Any = None


class SceneOut(BaseModel):
    position: int
    narration: str
    visual_description: str


class CaptionIn(BaseModel):
    text: Any = None
    hashtags: Any = None


class CaptionOut(BaseModel):
    platform: str
    text: str
    hashtags: list[str]


class ProjectOut(BaseModel):
    id: int
    topic: str
    target_platforms: list[str]
    language: str
    voice: str
    visual_style: str
    target_duration: int
    status: str
    script_title: str | None
    scenes: list[SceneOut]
    captions: list[CaptionOut]
    video_duration: float | None
    render_error: str | None
    render_progress: int | None = None  # FR-20(e), yalnızca RENDERING
    render_step: str | None = None
    render_cost_usd: Decimal | None = None  # FR-21(d), yalnızca RENDERED
    trend_idea_id: int | None = None  # FR-24(c)
    created_at: datetime
    updated_at: datetime


class ProjectSummaryOut(BaseModel):
    """Liste satırı (sahneler hariç)."""

    id: int
    topic: str
    target_platforms: list[str]
    language: str
    visual_style: str
    target_duration: int
    status: str
    script_title: str | None
    created_at: datetime
    updated_at: datetime


class ProjectPageOut(BaseModel):
    items: list[ProjectSummaryOut]
    page: int
    page_size: int
    total: int


class CostEstimateOut(BaseModel):
    """FR-21(a)(e): render planı ve maliyet tahmini (ABD doları, 2 ondalık)."""

    estimate_usd: Decimal
    limit_usd: Decimal
    within_limit: bool
    trial: bool  # DENEME modu: tahmin 0, arayüzde "Deneme modu" etiketi
    images: int
    clip_seconds: int
    speech_chars: int
