"""Seri istek/yanıt şemaları. Alanlar serviste (BR-02/14/18) denetlenir ki tüm hatalı
alanlar tek yanıtta dönsün; tür zorlaması yapılmaz."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class SeriesIn(BaseModel):
    name: Any = None
    pillar: Any = None
    social_account_id: Any = None
    days: Any = None
    time: Any = None
    language: Any = None
    voice: Any = None
    visual_style: Any = None
    target_duration: Any = None
    approval_mode: Any = "MANUAL_APPROVAL"  # FR-16a varsayılanı


class SeriesPatchIn(BaseModel):
    """Yalnızca gönderilen alanlar değişir (`exclude_unset`)."""

    name: Any = None
    pillar: Any = None
    social_account_id: Any = None
    days: Any = None
    time: Any = None
    language: Any = None
    voice: Any = None
    visual_style: Any = None
    target_duration: Any = None
    approval_mode: Any = None


class SeriesOut(BaseModel):
    id: int
    name: str
    pillar: str
    social_account_id: int | None
    platform: str | None  # hedef platform = hesabın platformu; hesap kaldırıldıysa boş
    account_handle: str | None
    days: list[str]
    time: str
    language: str
    voice: str
    visual_style: str
    target_duration: int
    approval_mode: str
    status: str
    pause_reason: str | None
    created_at: datetime
    updated_at: datetime
